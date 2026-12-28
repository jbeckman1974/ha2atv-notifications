"""Draws alerts as a picture, in the manner of an Apple notification."""

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import unicodedata

from PIL import Image, ImageDraw, ImageFont

from .alert_queue import Alert
from .mdi import icon_mask

WIDTH, HEIGHT = 1280, 720
MIN_HEIGHT = 400
# The smallest size that could be read from the couch in the TV test (line C).
MIN_SIZE = 72
MAX_ROWS = 4
# Far more than fits in the picture, so a very long message costs no extra time.
MAX_CHARS = 600

_HERE = Path(__file__).parent
_SEMIBOLD = str(_HERE / "fonts" / "InterDisplay-SemiBold.otf")
_MEDIUM = str(_HERE / "fonts" / "InterDisplay-Medium.otf")

type Color = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Look:
    """The colors and largest sizes of the picture."""

    background: Color = (44, 44, 46)
    title: Color = (255, 255, 255)
    message: Color = (229, 229, 234)
    line: Color = (92, 92, 98)
    time: Color = (174, 174, 178)
    plain_size: int = 100
    title_size: int = 84
    message_size: int = 84
    row_size: int = 76
    icon_size: int = 168
    icon_color: str = "blue"
    fallback: str = "New notification"
    note: str = ""


TEXT_SIZES: dict[str, dict[str, int]] = {
    "standard": {},
    "large": {"plain_size": 128, "title_size": 104, "message_size": 104, "row_size": 88},
    "extra_large": {
        "plain_size": 152,
        "title_size": 124,
        "message_size": 124,
        "row_size": 100,
    },
}
ICON_SIZES: dict[str, dict[str, int]] = {
    "standard": {},
    "small": {"icon_size": 116},
    "none": {"icon_size": 0},
}
BACKGROUNDS: dict[str, dict[str, Color]] = {
    "dark": {},
    "black": {"background": (0, 0, 0), "line": (72, 72, 74)},
    "light": {
        "background": (242, 242, 247),
        "title": (0, 0, 0),
        "message": (44, 44, 46),
        "line": (190, 190, 196),
        "time": (99, 99, 102),
    },
}


def make_look(
    text_size: str = "standard",
    icon_size: str = "standard",
    icon_color: str = "blue",
    background: str = "dark",
    fallback: str = "New notification",
    note: str = "",
) -> Look:
    """Return the look for the chosen options."""
    return Look(
        **TEXT_SIZES[text_size],
        **ICON_SIZES[icon_size],
        **BACKGROUNDS[background],
        icon_color=icon_color,
        fallback=fallback,
        note=note,
    )


_WHITE = (255, 255, 255)
_BLUE = (27, 185, 243)
# Apart from HA2ATV's own blue, these are Apple's system colors.
TILE_COLORS: dict[str, Color] = {
    "blue": _BLUE,
    "green": (52, 199, 89),
    "orange": (255, 149, 0),
    "red": (255, 59, 48),
    "purple": (175, 82, 222),
    "gray": (142, 142, 147),
}
_MARGIN = 64
_LINE = 1.16
_CAPITALS = 0.364  # Half the height of a capital letter, for a font size of 1.
# Apple TV puts a small time badge over the bottom right corner of the picture.
_BADGE_LEFT = 1072
# The clock beside the time looks as tall as the digits at this size.
_CLOCK = "mdi:clock-outline"
_CLOCK_SIZE = 64
_CLOCK_GAP = 10
# The note about Apple's "Someone is at the door", a little smaller than Apple's words.
_NOTE = "mdi:information-outline"
_NOTE_SIZE = 48
_NOTE_ICON = 52
_NOTE_LEFT = _MARGIN + _NOTE_ICON + 16
_NOTE_LINES = 2


@lru_cache(maxsize=256)
def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


@lru_cache(maxsize=2048)
def _can_draw(char: str) -> bool:
    """Return whether the font has this character, rather than an empty box."""
    if char in " \n":
        return True
    if unicodedata.category(char) in ("Cc", "Cf", "Cs", "Co", "Cn"):
        return False
    font = _font(_MEDIUM, 40)
    missing = font.getmask("\U0010fffd")
    mask = font.getmask(char)
    return (mask.size, bytes(mask)) != (missing.size, bytes(missing))


def clean(text: str) -> str:
    """Tidy the spacing and leave out characters the font cannot draw, such as emoji."""
    text = unicodedata.normalize("NFC", text[: MAX_CHARS * 10])
    text = text.replace("\r\n", "\n").replace("\t", " ")
    kept = "".join(char for char in text if _can_draw(char))
    lines = [" ".join(line.split()) for line in kept.split("\n")]
    return "\n".join(line for line in lines if line)[:MAX_CHARS].rstrip()


def _letters_that_fit(word: str, font: ImageFont.FreeTypeFont, width: int) -> int:
    """Return how many letters fit on a line, at least one."""
    low, high = 1, len(word)
    while low < high:
        middle = (low + high + 1) // 2
        if font.getlength(word[:middle]) <= width:
            low = middle
        else:
            high = middle - 1
    return low


def _wrap(text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if font.getlength(candidate) <= width:
                line = candidate
                continue
            if line:
                lines.append(line)
            # A single word wider than the picture is split across lines.
            while font.getlength(word) > width:
                cut = _letters_that_fit(word, font, width)
                lines.append(word[:cut])
                word = word[cut:]
            line = word
        if line:
            lines.append(line)
    return lines


def _splits_a_word(text: str, font: ImageFont.FreeTypeFont, width: int) -> bool:
    return any(font.getlength(word) > width for word in text.split())


def _shorten(line: str, font: ImageFont.FreeTypeFont, width: int) -> str:
    while line and font.getlength(line + "…") > width:
        line = line[:-1]
    return line.rstrip(" .,;:") + "…"


def _fit(
    text: str, path: str, width: int, height: int, largest: int
) -> tuple[list[str], ImageFont.FreeTypeFont]:
    """Return the lines at the largest size that fits, shortened if none does."""
    for size in range(largest, MIN_SIZE - 1, -4):
        font = _font(path, size)
        if size > MIN_SIZE and _splits_a_word(text, font, width):
            continue
        lines = _wrap(text, font, width)
        if len(lines) * size * _LINE <= height:
            return lines, font
    font = _font(path, MIN_SIZE)
    lines = _wrap(text, font, width)
    room = max(1, int(height / (MIN_SIZE * _LINE)))
    if len(lines) > room:
        lines = [*lines[: room - 1], _shorten(lines[room - 1], font, width)]
    return lines, font


def _draw_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.FreeTypeFont,
    left: int,
    middle: float,
    fill: tuple[int, int, int],
) -> None:
    step = font.size * _LINE
    y = middle - (len(lines) - 1) * step / 2
    for line in lines:
        # Centre on the capital letters, so text looks level beside the icon.
        draw.text((left, y + font.size * _CAPITALS), line, font=font, fill=fill, anchor="ls")
        y += step


def _digits_width(alerts: list[Alert]) -> float:
    font = _font(_MEDIUM, MIN_SIZE)
    return max(font.getlength(alert.time or "") for alert in alerts)


def _time_width(alerts: list[Alert]) -> int:
    """Return the room to leave for the clock and the time, with a gap before them."""
    widest = _digits_width(alerts)
    return round(widest) + _CLOCK_SIZE + _CLOCK_GAP + 32 if widest else 0


def _draw_time(
    image: Image.Image,
    time: str | None,
    right: int,
    middle: float,
    beside: int,
    widest: float,
    look: Look,
) -> None:
    """Draw the time on the same baseline as the words of size `beside`.

    In a list, `widest` keeps the clocks in one column.
    """
    if not time:
        return
    font = _font(_MEDIUM, MIN_SIZE)
    baseline = middle + beside * _CAPITALS
    ImageDraw.Draw(image).text((right, baseline), time, font=font, fill=look.time, anchor="rs")
    if (clock := icon_mask(_CLOCK, _CLOCK_SIZE)) is not None:
        left = round(right - widest) - _CLOCK_GAP - _CLOCK_SIZE
        top = round(baseline - MIN_SIZE * _CAPITALS - _CLOCK_SIZE / 2)
        image.paste(look.time, (left, top, left + _CLOCK_SIZE, top + _CLOCK_SIZE), clock)


@lru_cache(maxsize=8)
def _rounded(size: tuple[int, int], radius: int) -> Image.Image:
    big = Image.new("L", (size[0] * 4, size[1] * 4))
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, size[0] * 4 - 1, size[1] * 4 - 1), radius * 4, fill=255
    )
    return big.resize(size, Image.Resampling.LANCZOS)


@lru_cache(maxsize=4)
def _logo_mask(size: int) -> Image.Image:
    with Image.open(_HERE / "logo.png") as logo:
        return logo.convert("L").resize((size, size), Image.Resampling.LANCZOS)


def _note_lines(look: Look) -> list[str]:
    """Return the lines of the note, shortened if it is too long, or none."""
    font = _font(_MEDIUM, _NOTE_SIZE)
    width = _BADGE_LEFT - 12 - _NOTE_LEFT
    note = clean(look.note).replace("\n", " ")
    lines = _wrap(note, font, width)
    # A line for each sentence reads better than a break in the middle of one.
    sentences = _wrap(note.replace(". ", ".\n"), font, width)
    if len(lines) == len(sentences) == _NOTE_LINES:
        lines = sentences
    if len(lines) > _NOTE_LINES:
        last = _shorten(lines[_NOTE_LINES - 1], font, width)
        lines = [*lines[: _NOTE_LINES - 1], last]
    return lines


def _note_height(lines: list[str]) -> int:
    return round((44 + len(lines) * _NOTE_SIZE * _LINE) / 2) * 2 if lines else 0


def _add_note(image: Image.Image, lines: list[str], look: Look) -> Image.Image:
    """Return the picture with the note at the bottom, next to Apple's own words."""
    if not lines:
        return image
    top, tall = image.height, _note_height(lines)
    whole = Image.new("RGB", (WIDTH, top + tall), look.background)
    whole.paste(image, (0, 0))
    draw = ImageDraw.Draw(whole)
    draw.rectangle((_MARGIN, top - 1, WIDTH, top + 1), fill=look.line)
    font = _font(_MEDIUM, _NOTE_SIZE)
    middle = top + tall / 2
    # Apple TV darkens the bottom of the picture, so this needs the strongest color.
    _draw_lines(draw, lines, font, _NOTE_LEFT, middle, look.title)
    if (mark := icon_mask(_NOTE, _NOTE_ICON)) is not None:
        first = middle - (len(lines) - 1) * _NOTE_SIZE * _LINE / 2
        up = round(first - _NOTE_ICON / 2)
        box = (_MARGIN, up, _MARGIN + _NOTE_ICON, up + _NOTE_ICON)
        whole.paste(look.title, box, mark)
    return whole


def _background(look: Look, tall: float, note: int) -> Image.Image:
    """Return an empty picture. Apple TV makes its card as tall as the picture.

    `note` is the height the note adds afterwards.
    """
    height = min(HEIGHT - note, max(MIN_HEIGHT - note, round(tall / 2) * 2))  # Video needs even sizes.
    return Image.new("RGB", (WIDTH, height), look.background)


def _paste_icon(
    image: Image.Image, alert: Alert, left: int, top: int, size: int, look: Look
) -> None:
    """Draw the chosen icon on a colored tile, or the HA2ATV logo if there is none."""
    glyph = round(size * 0.76)
    mask = icon_mask(alert.icon, glyph) if alert.icon else None
    if mask is None:
        # The logo has no empty border of its own, unlike the icons.
        glyph = round(size * 0.62)
        mask = _logo_mask(glyph)
    color = TILE_COLORS[alert.color or look.icon_color]
    tile = Image.new("RGB", (size, size), color)
    inset = (size - glyph) // 2
    tile.paste(_WHITE, (inset, inset, inset + glyph, inset + glyph), mask)
    image.paste(tile, (left, top), _rounded((size, size), round(size * 0.225)))


def _draw_one(alert: Alert, look: Look, note: int) -> tuple[Image.Image, bool]:
    """Draw one alert; also return whether its message had to be cut short."""
    title = clean(alert.title or "").replace("\n", " ")
    message = clean(alert.message) or look.fallback
    icon = look.icon_size
    # The top row holds the icon, the title and the time, whichever there are.
    head = icon or (round(look.title_size * _LINE) if title or alert.time else 0)
    gap = (36 if icon else 20) if head else 0
    # A title with a word too long to sit beside the time gets a line of its own.
    room = WIDTH - 2 * _MARGIN - (icon + 36 if icon else 0) - _time_width([alert])
    above: tuple[list[str], ImageFont.FreeTypeFont] | None = None
    under = 0
    beside_it = bool(icon or alert.time)
    if beside_it and _splits_a_word(title, _font(_SEMIBOLD, MIN_SIZE), room):
        above = _fit(title, _SEMIBOLD, WIDTH - 2 * _MARGIN, 200, look.title_size)
        under = round(len(above[0]) * above[1].size * _LINE) + 8
    path, largest = (
        (_MEDIUM, look.message_size) if title else (_SEMIBOLD, look.plain_size)
    )
    tall = HEIGHT - note - 2 * 48 - head - gap - under
    # The last line stays clear of the badge Apple may put in the bottom corner.
    narrow = _BADGE_LEFT - _MARGIN
    lines, font = _fit(message, path, WIDTH - 2 * _MARGIN, tall, largest)
    if font.getlength(lines[-1]) > narrow:
        lines, font = _fit(message, path, narrow, tall, largest)
    block = len(lines) * font.size * _LINE
    content = head + gap + under + block
    image = _background(look, content + 2 * 60, note)
    draw = ImageDraw.Draw(image)
    top = round((image.height - content) / 2)
    right = WIDTH - _MARGIN
    left = _MARGIN
    if icon:
        _paste_icon(image, alert, _MARGIN, top, icon, look)
        left += icon + 36
    beside = MIN_SIZE
    if above:
        _draw_lines(
            draw, *above, _MARGIN, top + head + gap + (under - 8) / 2, look.title
        )
    elif title:
        heading, bold = _fit(title, _SEMIBOLD, room, head, look.title_size)
        _draw_lines(draw, heading, bold, left, top + head / 2, look.title)
        if len(heading) == 1:
            beside = bold.size
    _draw_time(
        image, alert.time, right, top + head / 2, beside, _digits_width([alert]), look
    )
    middle = top + head + gap + under + block / 2
    fill = look.message if title else look.title
    _draw_lines(draw, lines, font, _MARGIN, middle, fill)
    # Wrapping only moves spaces, so any other difference means words were lost.
    whole = "".join(message.split()) == "".join("".join(lines).split())
    return image, not whole


def _any_splits(texts: list[tuple[str, str]], widths: list[int], size: int) -> bool:
    """Return whether a word in a list is too long for its line."""
    bold, medium = _font(_SEMIBOLD, size), _font(_MEDIUM, size)
    return any(
        _splits_a_word(title, bold, wide)
        or _splits_a_word(message, medium if title else bold, wide)
        for (title, message), wide in zip(texts, widths, strict=True)
    )


def _fit_rows(
    texts: list[tuple[str, str]],
    widths: list[int],
    tall: float,
    look: Look,
    extra: int,
) -> tuple[list[list[tuple[str, ImageFont.FreeTypeFont, Color]]], int] | None:
    """Wrap each row's words at the largest size that fits, or return None.

    `extra` is the number of lines to leave for the time.
    """
    for size in range(look.row_size, MIN_SIZE - 1, -4):
        bold, medium = _font(_SEMIBOLD, size), _font(_MEDIUM, size)
        blocks = []
        if _any_splits(texts, widths, size):
            continue
        for (title, message), wide in zip(texts, widths, strict=True):
            lines = [(line, bold, look.title) for line in _wrap(title, bold, wide)]
            body = (medium, look.message) if title else (bold, look.title)
            lines += [(line, *body) for line in _wrap(message, body[0], wide)]
            blocks.append(lines)
        if all((len(lines) + extra) * size * _LINE <= tall for lines in blocks):
            return blocks, size
    return None


def _draw_rows(alerts: list[Alert], look: Look, note: int) -> Image.Image | None:
    """Draw several alerts as a list, or return None if they do not fit."""
    count = len(alerts)
    # Four rows need the whole picture. Fewer leave enough space under the last
    # time to keep it above Apple's badge.
    edge = 24 if count == 4 else 56
    tallest = (HEIGHT - note - 2 * edge) / count
    tile = min(look.icon_size, 111 if count == 4 else 140, round(tallest) - 24)
    left = _MARGIN + (tile + 36 if tile else 0)
    room = _time_width(alerts)
    widest = _digits_width(alerts)
    texts = [
        (clean(a.title or "").replace("\n", " "), clean(a.message) or look.fallback)
        for a in alerts
    ]
    # The last of four times would sit under Apple's badge, so the column moves in.
    right = WIDTH - _MARGIN if count < 4 else _BADGE_LEFT - 12
    widths = [right - room - left] * count
    if not room:
        widths = [WIDTH - _MARGIN - left] * (count - 1) + [_BADGE_LEFT - left]
    # With a word too long to sit beside the time, every time goes under the words.
    under = bool(room) and _any_splits(texts, widths, MIN_SIZE)
    if under:
        widths = [WIDTH - _MARGIN - left] * count
        right = left + _CLOCK_SIZE + _CLOCK_GAP + round(widest)
    fitted = _fit_rows(texts, widths, tallest - 24, look, int(under))
    if fitted is None:
        return None
    blocks, size = fitted
    lines = max(len(block) for block in blocks) + under
    row = min(tallest, max(200, lines * size * _LINE + 64))
    image = _background(look, count * row + 2 * edge, note)
    draw = ImageDraw.Draw(image)
    for index, lines in enumerate(blocks):
        top = edge + index * row
        if index:
            # The line starts under the words, as it does in Apple's own lists.
            draw.rectangle((left, round(top) - 1, WIDTH, round(top) + 1), fill=look.line)
        if tile:
            icon_top = round(top + (row - tile) / 2)
            _paste_icon(image, alerts[index], _MARGIN, icon_top, tile, look)
        y = top + row / 2 - (len(lines) + under - 1) * size * _LINE / 2
        beside = y + len(lines) * size * _LINE if under else y
        _draw_time(image, alerts[index].time, right, beside, size, widest, look)
        for line, font, fill in lines:
            _draw_lines(draw, [line], font, left, y, fill)
            y += size * _LINE
    return image


def draw_alerts(alerts: list[Alert], look: Look | None = None) -> tuple[bytes, int]:
    """Draw as many alerts as fit; return the JPEG and how many are in it."""
    look = look or Look()
    note = _note_lines(look)
    tall = _note_height(note)
    for count in range(min(len(alerts), MAX_ROWS), 1, -1):
        if (image := _draw_rows(alerts[:count], look, tall)) is not None:
            break
    else:
        count = 1
        image, cut = _draw_one(alerts[0], look, tall)
        if cut and note:
            # The message matters more than the note, so it gets the room.
            note = []
            image, _ = _draw_one(alerts[0], look, 0)
    image = _add_note(image, note, look)
    out = BytesIO()
    image.save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue(), count
