"""Tools the AI may call. All are read-only and take no arguments."""
from system.monitor import snapshot
from system.processes import top_by_memory

TOOLS = {
    "get_system_status": (snapshot, "CPU, RAM, disk percent used and battery level."),
    "get_top_processes": (top_by_memory, "Programs using the most memory."),
}


def schemas():
    return [{"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {}},
    }} for name, (_, description) in TOOLS.items()]


def run(name):
    """Only names in TOOLS can run; anything else is refused."""
    if name not in TOOLS:
        return {"error": "unknown tool"}
    return TOOLS[name][0]()
