# M.O.N.I.C.A. local system usage commands
"""Local resource usage and database size."""

import shutil

from . import get_string, humanbytes, udB, monica_cmd


@monica_cmd(pattern="usage")
async def usage_finder(event):
    try:
        opt = event.text.split(" ", maxsplit=1)[1].strip().lower()
    except IndexError:
        opt = ""
    if opt == "db":
        return await event.eor(db_usage())
    if opt:
        return await event.eor("Usage: `.usage` or `.usage db`. Hosted-platform usage commands were removed.")
    await event.eor(simple_usage())


def simple_usage():
    try:
        import psutil
    except ImportError:
        return "Install psutil with `python -m pip install psutil` to view system usage."
    total, used, free = shutil.disk_usage(".")
    root = shutil.disk_usage("/")
    return (
        "**Local system usage**\n"
        f"• Disk total: `{humanbytes(total)}`\n"
        f"• Disk used: `{humanbytes(used)}`\n"
        f"• Disk free: `{humanbytes(free)}`\n"
        f"• CPU: `{psutil.cpu_percent()}%`\n"
        f"• RAM: `{psutil.virtual_memory().percent}%`\n"
        f"• Root disk: `{root.used / root.total * 100:.1f}%`\n"
        f"• Network sent: `{humanbytes(psutil.net_io_counters().bytes_sent)}`\n"
        f"• Network received: `{humanbytes(psutil.net_io_counters().bytes_recv)}`"
    )


def db_usage():
    used = getattr(udB, "usage", 0)
    return f"**Local database usage:** `{humanbytes(used)}`\nBackend: `{getattr(udB, 'name', 'unknown')}`"
