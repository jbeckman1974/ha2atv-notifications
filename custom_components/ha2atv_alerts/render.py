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
# The smallest size that could be read from the couch in the TV test (line C).
MIN_SIZE = 72
MAX_ROWS = 4

_HERE = Path(__file__).parent
_SEMIBOLD = str(_HERE / "fonts" / "InterDisplay-SemiBold.otf")
_MEDIUM = str(_HERE / "fonts" / "InterDisplay-Medium.otf")

type Color = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class Look:
    """The colors and largest sizes of the picture."""

    top: Color = (58, 58, 62)
    bottom: Color = (30, 30, 33)
    title: Color = (255, 255, 255)
    message: Color = (229, 229, 234)
    line: Color = (92, 92, 98)
    time: Color = (174, 174, 178)
    pill: Color = (86, 86, 92)
    plain_size: int = 100
    title_size: int = 84
    message_size: int = 84
    row_size: int = 76
    icon_size: int = 168
    icon_color: str = "blue"
    fallback: str = "New alert"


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
    "black": {"top": (0, 0, 0), "bottom": (0, 0, 0), "line": (72, 72, 74), "pill": (58, 58, 60)},
    "light": {
        "top": (250, 250, 252),
        "bottom": (229, 229, 234),
        "title": (0, 0, 0),
        "message": (44, 44, 46),
        "line": (190, 190, 196),
        "time": (99, 99, 102),
        "pill": (209, 209, 214),
    },
}


def make_look(
    text_size: str = "standard",
    icon_size: str = "standard",
    icon_color: str = "blue",
    background: str = "dark",
    fallback: str = "New alert",
) -> Look:
    """Return the look for the chosen options."""
    return Look(
        **TEXT_SIZES[text_size],
        **ICON_SIZES[icon_size],
        **BACKGROUNDS[background],
        icon_color=icon_color,
        fallback=fallback,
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
_PILL_WIDTH, _PILL_HEIGHT, _PILL_TOP = 144, 96, 32
# A first line whose middle is above this would crowd the pill, so they share a row.
_CLEAR_OF_PILL = 182
_CAPITALS = 0.364  # Half the height of a capital letter, for a font size of 1.
# Apple TV puts a small time badge over the bottom right corner of the picture.
_BADGE_LEFT, _BADGE_TOP = 1072, 590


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
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\t", " ")
    kept = "".join(char for char in text if _can_draw(char))
    lines = [" ".join(line.split()) for line in kept.split("\n")]
    return "\n".join(line for line in lines if line)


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
                cut = len(word) - 1
                while cut > 1 and font.getlength(word[:cut]) > width:
                    cut -= 1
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


def _time_width(alerts: list[Alert]) -> int:
    """Return the room to leave for the time, with a gap before it."""
    font = _font(_MEDIUM, MIN_SIZE)
    widest = max(font.getlength(alert.time or "") for alert in alerts)
    return round(widest) + 32 if widest else 0


def _draw_time(
    draw: ImageDraw.ImageDraw,
    time: str | None,
    right: int,
    middle: float,
    beside: int,
    look: Look,
) -> None:
    """Draw the time on the same baseline as the words of size `beside`."""
    if time:
        font = _font(_MEDIUM, MIN_SIZE)
        spot = (right, middle + beside * _CAPITALS)
        draw.text(spot, time, font=font, fill=look.time, anchor="rs")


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


@lru_cache(maxsize=1)
def _outline_mask() -> Image.Image:
    with Image.open(_HERE / "logo_outline.png") as logo:
        return logo.convert("L").resize((80, 72), Image.Resampling.LANCZOS)


def _background(look: Look) -> Image.Image:
    column = Image.new("RGB", (1, HEIGHT))
    for y in range(HEIGHT):
        part = y / (HEIGHT - 1)
        column.putpixel(
            (0, y),
            tuple(round(a + (b - a) * part) for a, b in zip(look.top, look.bottom, strict=True)),
        )
    return column.resize((WIDTH, HEIGHT))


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


def _draw_pill(image: Image.Image, look: Look, middle: float | None) -> int:
    """Draw the outline HA2ATV logo in a pill at the top right.

    `middle` is the middle of the first line. The pill joins that line if it is
    close. Return how far right the words and times may go.
    """
    left, top = WIDTH - _MARGIN - _PILL_WIDTH, _PILL_TOP
    joined = _crowds_pill(middle)
    if joined:
        top = round(middle - _PILL_HEIGHT / 2)
    size = (_PILL_WIDTH, _PILL_HEIGHT)
    image.paste(look.pill, (left, top), _rounded(size, _PILL_HEIGHT // 2))
    logo = _outline_mask()
    spot = (left + (size[0] - logo.width) // 2, top + (size[1] - logo.height) // 2 - 1)
    image.paste(look.title, spot, logo)
    return _right_edge(joined)


def _crowds_pill(middle: float | None) -> bool:
    return middle is not None and middle < _CLEAR_OF_PILL


def _right_edge(joined: bool) -> int:
    return WIDTH - _MARGIN - (_PILL_WIDTH + 28 if joined else 0)


def _draw_one(alert: Alert, look: Look) -> Image.Image:
    image = _background(look)
    draw = ImageDraw.Draw(image)
    title = clean(alert.title or "").replace("\n", " ")
    message = clean(alert.message) or look.fallback
    icon = look.icon_size
    # The top row holds the icon, the title and the time, whichever there are.
    head = icon or (round(look.title_size * _LINE) if title or alert.time else 0)
    gap = (36 if icon else 20) if head else 0
    wide = WIDTH - 2 * _MARGIN
    path, largest = (
        (_MEDIUM, look.message_size) if title else (_SEMIBOLD, look.plain_size)
    )
    # With no top row to share, the words start below the pill.
    start = 40 if head else _PILL_TOP + _PILL_HEIGHT + 16
    tall = HEIGHT - 40 - start - head - gap
    lines, font = _fit(message, path, wide, tall, largest)
    block = len(lines) * font.size * _LINE
    if max(start + head + gap + block, (HEIGHT + head + gap + block) / 2) > _BADGE_TOP:
        lines, font = _fit(message, path, _BADGE_LEFT - _MARGIN, tall, largest)
        block = len(lines) * font.size * _LINE
    # Keep the top row and the words together, in the middle of the picture.
    top = max(start, round((HEIGHT - head - gap - block) / 2))
    right = _draw_pill(image, look, top + head / 2 if head else None)
    left = _MARGIN
    if icon:
        _paste_icon(image, alert, _MARGIN, top, icon, look)
        left += icon + 36
    beside = MIN_SIZE
    if title:
        room = right - left - _time_width([alert])
        heading, bold = _fit(title, _SEMIBOLD, room, head, look.title_size)
        _draw_lines(draw, heading, bold, left, top + head / 2, look.title)
        if len(heading) == 1:
            beside = bold.size
    _draw_time(draw, alert.time, right, top + head / 2, beside, look)
    middle = top + head + gap + block / 2
    fill = look.message if title else look.title
    _draw_lines(draw, lines, font, _MARGIN, middle, fill)
    return image


def _fit_rows(
    texts: list[tuple[str, str]], widths: list[int], tall: float, look: Look
) -> tuple[list[list[tuple[str, ImageFont.FreeTypeFont, Color]]], int] | None:
    """Wrap each row's words at the largest size that fits, or return None."""
    for size in range(look.row_size, MIN_SIZE - 1, -4):
        bold, medium = _font(_SEMIBOLD, size), _font(_MEDIUM, size)
        blocks = []
        for (title, message), wide in zip(texts, widths, strict=True):
            lines = [(line, bold, look.title) for line in _wrap(title, bold, wide)]
            body = (medium, look.message) if title else (bold, look.title)
            lines += [(line, *body) for line in _wrap(message, body[0], wide)]
            blocks.append(lines)
        if all(len(lines) * size * _LINE <= tall for lines in blocks):
            return blocks, size
    return None


def _draw_rows(alerts: list[Alert], look: Look) -> Image.Image | None:
    """Draw several alerts as a list, or return None if they do not fit."""
    count = len(alerts)
    # Where the list starts and how tall each row is. Three rows end high enough
    # for the last time to stay above Apple's badge.
    first, row = {2: (76, 304), 3: (104, 184), 4: (40, 164)}[count]
    tile = min(look.icon_size, round(row * 0.66))
    left = _MARGIN + (tile + 36 if tile else 0)
    room = _time_width(alerts)
    texts = [
        (clean(a.title or "").replace("\n", " "), clean(a.message) or look.fallback)
        for a in alerts
    ]
    # The times keep right unless the first line needs to share its row with the
    # pill. The last of four times would sit under Apple's badge, so they do too.
    for joined in (False, True) if count < 4 else (True,):
        right = _right_edge(joined)
        widths = [right - room - left] * count
        if not room:
            widths[-1] = min(widths[-1], _BADGE_LEFT - left)
        fitted = _fit_rows(texts, widths, row - 16, look)
        if fitted is None:
            return None
        blocks, size = fitted
        middle = first + row / 2 - (len(blocks[0]) - 1) * size * _LINE / 2
        if joined or not _crowds_pill(middle):
            break
    image = _background(look)
    draw = ImageDraw.Draw(image)
    _draw_pill(image, look, middle if joined else None)
    for index, lines in enumerate(blocks):
        top = first + index * row
        if index:
            # The line starts under the words, as it does in Apple's own lists.
            draw.rectangle((left, round(top) - 1, WIDTH, round(top) + 1), fill=look.line)
        if tile:
            icon_top = round(top + (row - tile) / 2)
            _paste_icon(image, alerts[index], _MARGIN, icon_top, tile, look)
        y = top + row / 2 - (len(lines) - 1) * size * _LINE / 2
        _draw_time(draw, alerts[index].time, right, y, size, look)
        for line, font, fill in lines:
            _draw_lines(draw, [line], font, left, y, fill)
            y += size * _LINE
    return image


def draw_alerts(alerts: list[Alert], look: Look | None = None) -> tuple[bytes, int]:
    """Draw as many alerts as fit; return the JPEG and how many are in it."""
    look = look or Look()
    for count in range(min(len(alerts), MAX_ROWS), 1, -1):
        if (image := _draw_rows(alerts[:count], look)) is not None:
            break
    else:
        count, image = 1, _draw_one(alerts[0], look)
    out = BytesIO()
    image.save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue(), count
