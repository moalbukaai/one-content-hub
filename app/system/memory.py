# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Keeps the computer usable while agents work. Rendering video can fill the whole memory, and then the screen freezes.

On Linux with systemd, everything the agents start shares one group with a limit: together they get at most 60% of the memory, and the
screen and other programs go first for the processor. Too much: only the program that asked for it is stopped, and the agent can try again
with less. No MemoryHigh and no swap: with them a render that needs too much crawls for hours instead of stopping. Without systemd nothing changes.
On Windows a Job Object does the same (see processes.py).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time

import db
from system import processes

SLICE = f"onecontenthub{hashlib.sha1(db.HOME.encode()).hexdigest()[:8]}.slice"  # one for each hub on this computer
SHARE = .6
_on = None


def memory():
    """All the memory of this computer in bytes, or 0."""
    if processes.WINDOWS:
        return processes.memory()[0]
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (OSError, ValueError, AttributeError):
        return 0


def limit():
    return max(3 * 2 ** 30, int(memory() * SHARE))


def ready():
    """Sets the limit once, and says whether it can be used here."""
    global _on
    if _on is None:
        _on = False
        if processes.WINDOWS:
            _on = processes.limit_memory(limit())
        elif sys.platform == "linux" and memory() and shutil.which("systemd-run") and shutil.which("systemctl"):
            try:
                if subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--slice={SLICE}", "true"], capture_output=True, timeout=15).returncode == 0:
                    _on = subprocess.run(["systemctl", "--user", "set-property", "--runtime", SLICE, f"MemoryMax={limit()}",
                                          "MemorySwapMax=0", "CPUWeight=30", "IOWeight=30"], capture_output=True, timeout=15).returncode == 0
            except (OSError, subprocess.SubprocessError):
                pass
        print("fence:", f"agents get at most {limit() / 2 ** 30:.1f} GB of memory" if _on else "no memory limit on this system", flush=True)
    return _on


def inside(cmd, env):
    """The command, started inside the group. It keeps its process id, so stopping and pausing work as before."""
    if not ready() or processes.WINDOWS:  # on Windows processes.start() puts it under the limit
        return cmd
    if not shutil.which(cmd[0], path=env.get("PATH")):
        raise FileNotFoundError(cmd[0])  # as without the fence
    return ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--slice={SLICE}", "-p", "OOMPolicy=continue", "--", *cmd]


def room(old=86400):
    """The folder for the agents' temporary files, on the disk. /tmp is often kept in memory, and every render leaves files there; a
    stopped one never removes them. What is older than a day goes."""
    folder = os.path.join(db.HOME, "data", "tmp")
    os.makedirs(folder, exist_ok=True)
    for f in os.scandir(folder):
        try:
            if time.time() - f.stat(follow_symlinks=False).st_mtime >= old:
                shutil.rmtree(f.path) if f.is_dir(follow_symlinks=False) else os.remove(f.path)
        except OSError:
            pass  # still in use
    return folder


def clear():
    """Ends what is still in the group: the group outlives the app, so a crash could leave a render running."""
    if ready() and processes.WINDOWS:
        processes.empty()
    elif ready():
        try:
            subprocess.run(["systemctl", "--user", "stop", SLICE], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as e:
            print("fence:", repr(e), flush=True)
    room(0)


def rule():
    """For the agent's instructions."""
    return f"""Memory: this computer has {memory() / 2 ** 30:.0f} GB, and all your programs together get {limit() / 2 ** 30:.0f} GB. Run only one render at a time. If a render is killed, run it again with a lower --concurrency (3, then 1).""" if ready() else "Run only one render at a time."


processes.before_start = ready  # on Windows the shared job is made before the first program starts
