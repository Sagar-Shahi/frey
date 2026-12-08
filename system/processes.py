"""Read-only list of the processes using the most memory."""
import psutil


def top_by_memory(limit=5):
    totals = {}
    for process in psutil.process_iter(["name", "memory_info"]):
        name, memory = process.info["name"], process.info["memory_info"]
        if name and memory:
            totals[name] = totals.get(name, 0) + memory.rss
    top = sorted(totals.items(), key=lambda item: item[1], reverse=True)[:limit]
    return [{"name": name[:60], "memory_mb": round(size / 1_048_576)} for name, size in top]
