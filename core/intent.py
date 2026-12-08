"""Answers simple requests locally, without calling the AI."""
import re

from core import tools

STATUS = re.compile(
    r"(frey[, ]+)?(please )?(check (my )?(laptop|pc|computer|system)|system status)[.!?]*", re.I)


def detect(text):
    """Only exact short commands match; everything else goes to the AI."""
    return "system_status" if STATUS.fullmatch(text.strip()) else "chat"


def status_report():
    stats = tools.run("get_system_status")
    lines = [f"CPU: {stats['cpu']:.0f}% used", f"RAM: {stats['ram']:.0f}% used",
             f"Disk: {stats['disk']:.0f}% used"]
    if stats["battery"] is not None:
        state = "charging" if stats["charging"] else "on battery"
        lines.append(f"Battery: {stats['battery']}%, {state}")
    lines.append("Most memory: " + ", ".join(
        f"{p['name']} ({p['memory_mb']} MB)" for p in tools.run("get_top_processes")[:3]))
    high = [name for name, key in (("RAM", "ram"), ("disk", "disk"), ("CPU", "cpu"))
            if stats[key] >= 85]
    lines.append("Needs attention: " + ", ".join(high) if high
                 else "CPU, RAM and disk are below 85%.")
    return "\n".join(lines)
