"""Read-only system statistics."""
from pathlib import Path

import psutil


def snapshot():
    battery = psutil.sensors_battery()
    return {
        "cpu": psutil.cpu_percent(interval=None),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage(Path.home().anchor).percent,
        "battery": None if battery is None else round(battery.percent),
        "charging": None if battery is None else bool(battery.power_plugged),
    }
