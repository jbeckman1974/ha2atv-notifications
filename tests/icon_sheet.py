"""Draws common icons in a grid, and checks that every icon can be read."""

import json
import sys

from support import Alert, render
from PIL import Image

mdi = sys.modules["alerts_under_test.mdi"]
names = """washing-machine tumble-dryer dishwasher door-open garage-open trash-can doorbell bell
water-alert fire battery-low thermometer lightbulb-on motion-sensor lock-open-variant car
mailbox cctv smoke-detector-alert pool robot-vacuum coffee stove weather-lightning-rainy
home-assistant cog printer-3d dog baby-carriage sprinkler solar-power snowflake-alert""".split()
sheet = Image.new("RGB", (8 * 150, 4 * 150), (40, 40, 44))
for index, name in enumerate(names):
    left, top = 11 + index % 8 * 150, 11 + index // 8 * 150
    render._paste_icon(sheet, Alert("", icon=f"mdi:{name}"), left, top, 128, render.Look())
sheet.save(sys.argv[1])
total = bad = 0
folder = mdi._icon_folder()
for part in json.loads((folder / "iconMetadata.json").read_text())["parts"]:
    for name, path in json.loads((folder / f"{part['file']}.json").read_text()).items():
        total += 1
        try:
            ok = bool(mdi.outlines(path)) and mdi._path_for(name) == path
        except (ValueError, IndexError):
            ok = False
        if not ok:
            bad += 1
            print("cannot read", name)
print(total, "icons checked,", bad, "failed")
