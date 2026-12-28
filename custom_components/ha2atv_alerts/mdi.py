"""Draws the Material Design Icons that Home Assistant already carries (mdi:...)."""

from functools import lru_cache
import json
import logging
import math
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageDraw

_LOGGER = logging.getLogger(__name__)
_TOKEN = re.compile(r"[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_COUNTS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
_GRID = 24  # Every icon is drawn on a 24 by 24 grid.
_SCALE = 4
type Point = tuple[float, float]


def _icon_folder() -> Path:
    import hass_frontend  # noqa: PLC0415

    return Path(str(hass_frontend.where())) / "static" / "mdi"


@lru_cache(maxsize=64)
def _path_for(name: str) -> str | None:
    """Return the outline of an icon, or None if there is no such icon."""
    try:
        folder = _icon_folder()
        parts = json.loads((folder / "iconMetadata.json").read_text())["parts"]
        chosen = parts[0]["file"]
        for part in parts[1:]:
            if name < part["start"]:
                break
            chosen = part["file"]
        path = json.loads((folder / f"{chosen}.json").read_text()).get(name)
    except (ImportError, OSError, ValueError, LookupError, TypeError, AttributeError):
        _LOGGER.warning("Could not read Home Assistant's icons", exc_info=True)
        return None
    return path if isinstance(path, str) else None


def _arc(start: Point, values: list[float], end: Point) -> list[Point]:
    """Turn an SVG arc into short straight lines."""
    rx, ry, turn, large, sweep = abs(values[0]), abs(values[1]), *values[2:5]
    if start == end:
        return []
    if not rx or not ry:
        return [end]
    cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    dx, dy = (start[0] - end[0]) / 2, (start[1] - end[1]) / 2
    x1, y1 = cos * dx + sin * dy, cos * dy - sin * dx
    grow = math.sqrt(max(1.0, (x1 / rx) ** 2 + (y1 / ry) ** 2))
    rx, ry = rx * grow, ry * grow
    below = (rx * y1) ** 2 + (ry * x1) ** 2
    factor = math.sqrt(max(0.0, (rx * ry) ** 2 / below - 1))
    if bool(large) == bool(sweep):
        factor = -factor
    cx1, cy1 = factor * rx * y1 / ry, -factor * ry * x1 / rx
    cx = cos * cx1 - sin * cy1 + (start[0] + end[0]) / 2
    cy = sin * cx1 + cos * cy1 + (start[1] + end[1]) / 2
    first = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    span = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx) - first
    if sweep and span < 0:
        span += 2 * math.pi
    elif not sweep and span > 0:
        span -= 2 * math.pi
    steps = max(2, math.ceil(abs(span) / (math.pi / 24)))
    points = []
    for step in range(1, steps):
        angle = first + span * step / steps
        x, y = rx * math.cos(angle), ry * math.sin(angle)
        points.append((cos * x - sin * y + cx, sin * x + cos * y + cy))
    return [*points, end]


def _curve(points: list[Point], steps: int = 16) -> list[Point]:
    """Turn a Bezier curve into short straight lines."""
    out = []
    for step in range(1, steps + 1):
        t, level = step / steps, points
        while len(level) > 1:
            level = [
                (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                for a, b in zip(level, level[1:], strict=False)
            ]
        out.append(level[0])
    return out


def outlines(path: str) -> list[list[Point]]:
    """Split an SVG path into closed shapes made of points."""
    # Arc flags may be written without spaces, so numbers are read one at a time.
    position, command, previous = 0, "", ""
    here: Point = (0.0, 0.0)
    begin: Point = here
    control: Point = here
    shapes: list[list[Point]] = []

    def skip() -> None:
        nonlocal position
        while position < len(path) and path[position] in " ,\n\t":
            position += 1

    def number(flag: bool) -> float:
        nonlocal position
        skip()
        if flag:
            position += 1
            return float(path[position - 1])
        match = _TOKEN.match(path, position)
        if match is None:
            raise ValueError("Unreadable icon")
        position = match.end()
        return float(match.group())

    while True:
        skip()
        if position >= len(path):
            return [shape for shape in shapes if len(shape) > 2]
        if path[position].isalpha():
            command = path[position]
            position += 1
        kind, relative = command.upper(), command.islower()
        if kind not in _COUNTS:
            raise ValueError("Unreadable icon")
        v = [number(kind == "A" and i in (3, 4)) for i in range(_COUNTS[kind])]
        ox, oy = here if relative else (0.0, 0.0)
        if kind == "Z":
            here = begin
            command = ""
            previous = kind
            continue
        if kind == "M":
            here = begin = (v[0] + ox, v[1] + oy)
            shapes.append([here])
            command = "l" if relative else "L"
            previous = kind
            continue
        if previous == "Z":
            shapes.append([here])
        shape = shapes[-1]
        if kind == "H":
            here = (v[0] + ox, here[1])
            shape.append(here)
        elif kind == "V":
            here = (here[0], v[0] + oy)
            shape.append(here)
        elif kind == "A":
            end = (v[5] + ox, v[6] + oy)
            shape.extend(_arc(here, v[:5], end))
            here = end
        else:
            points = [(v[i] + ox, v[i + 1] + oy) for i in range(0, len(v), 2)]
            if kind in "ST":
                smooth = previous in ("CS" if kind == "S" else "QT")
                mirrored = (
                    (2 * here[0] - control[0], 2 * here[1] - control[1])
                    if smooth
                    else here
                )
                points.insert(0, mirrored)
            shape.extend(points if kind == "L" else _curve([here, *points]))
            control = points[-2] if len(points) > 1 else here
            here = points[-1]
        previous = kind


@lru_cache(maxsize=32)
def icon_mask(icon: str, size: int) -> Image.Image | None:
    """Return the shape of an icon such as mdi:washing-machine, or None."""
    prefix, _, name = icon.partition(":")
    if prefix != "mdi" or not (path := _path_for(name)):
        return None
    big = size * _SCALE
    # A spot is filled unless as many shapes go one way round it as the other.
    ways = [Image.new("L", (big, big), 0), Image.new("L", (big, big), 0)]
    try:
        shapes = outlines(path)
    except (ValueError, IndexError):
        return None
    if not shapes:
        return None
    for shape in shapes:
        area = sum(
            a[0] * b[1] - b[0] * a[1]
            for a, b in zip(shape, [*shape[1:], shape[0]], strict=True)
        )
        layer = Image.new("L", (big, big), 0)
        ImageDraw.Draw(layer).polygon(
            [(x * big / _GRID, y * big / _GRID) for x, y in shape], fill=1
        )
        way = int(area > 0)
        ways[way] = ImageChops.add(ways[way], layer)
    left = ImageChops.difference(*ways)
    return left.point(lambda value: 255 if value else 0).resize(
        (size, size), Image.Resampling.LANCZOS
    )
