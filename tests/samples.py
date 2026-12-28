"""Draws one of each style so a person can look at them: python tests/samples.py OUT_DIR."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
import sys

from support import Alert, render
from PIL import Image

SAMPLES = {
    "plain": [Alert("Washing is done", icon="mdi:washing-machine")],
    "title": [Alert("The washing is done and ready for the dryer", "Laundry", "mdi:tumble-dryer")],
    "two": [Alert("Dryer finished", icon="mdi:tumble-dryer"), Alert("Back door is open", "Security", "mdi:door-open")],
    "three": [Alert("Dryer finished", icon="mdi:tumble-dryer"), Alert("Back door is open", icon="mdi:door-open"), Alert("Bins go out tonight", icon="mdi:trash-can")],
    "long": [Alert("The garage door has been open for more than twenty minutes and nobody "
                   "appears to be home, so it will close by itself at ten past nine unless "
                   "you stop it from the app", "Garage", "mdi:garage-open")],
    "accents": [Alert("Wäsche fertig. Il a gelé cette nuit à −3 °C 🧺", "Énergie")],
}
COLORS = {"plain": ["green"], "title": ["purple"], "two": ["green", "red"],
          "three": ["green", "red", "gray"], "long": ["orange"]}
for name, colors in COLORS.items():
    SAMPLES[name] = [replace(a, color=c) for a, c in zip(SAMPLES[name], colors, strict=True)]
TIMES = {"plain": ["4:20"], "title": ["4:20"], "two": ["4:18", "4:20"],
         "three": ["10:42", "11:05", "11:06"], "long": ["9:05"], "accents": ["16:20"]}
for name, times in TIMES.items():
    SAMPLES[name] = [replace(a, time=t) for a, t in zip(SAMPLES[name], times, strict=True)]
out = Path(sys.argv[1])
# Options are given as key=value, such as text_size=large background=light.
chosen = dict(word.split("=") for word in sys.argv[2:])
look = render.make_look(**chosen)
name_end = "".join("-" + value for value in chosen.values())
sheet = Image.new("RGB", (3 * 660 + 20, 2 * 380 + 20), "#777")
for index, (name, alerts) in enumerate(SAMPLES.items()):
    data, count = render.draw_alerts(alerts, look)
    assert count == len(alerts) or "text_size" in chosen, name
    (out / f"{name}{name_end}.jpg").write_bytes(data)
    full = Image.open(BytesIO(data))
    small = full.resize((640, full.height // 2), Image.Resampling.LANCZOS)
    sheet.paste(small, (20 + index % 3 * 660, 20 + index // 3 * 380))
sheet.save(out / f"all{name_end}.png")
