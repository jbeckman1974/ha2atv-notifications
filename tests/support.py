"""Loads the parts that need no running Home Assistant."""

import importlib
from pathlib import Path
import sys
import types

_PACKAGE = Path(__file__).parents[1] / "custom_components" / "ha2atv_alerts"
_package = types.ModuleType("alerts_under_test")
_package.__path__ = [str(_PACKAGE)]
sys.modules["alerts_under_test"] = _package

alert_queue = importlib.import_module("alerts_under_test.alert_queue")
render = importlib.import_module("alerts_under_test.render")
Alert = alert_queue.Alert
AlertQueue = alert_queue.AlertQueue
