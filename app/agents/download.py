# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Downloads an agent that is not on this computer yet, only after the owner said yes.

They are the makers' own npm packages. They go in ~/.local (on Windows in npm's own folder for the user), so no administrator password
is needed, and `codex` or `claude` also works in a terminal. The owner signs in there; this app never sees a password. The voice
model has its own download in voice/speech.py.
"""
import os
import shutil
import subprocess
import threading

from agents import commands
from system import memory, processes

PACKAGE = {"codex": "@openai/codex", "claude": "@anthropic-ai/claude-code", "opencode": "@opencode/cli"}
SIGN_IN = {"codex": "codex login", "claude": "claude", "opencode": "opencode auth login"}
SIZE = {"codex": 420, "claude": 620, "opencode": 1100}  # megabytes on the disk, measured in December 2026
_state = {k: {"getting": False, "error": ""} for k in PACKAGE}
_lock, _turn = threading.Lock(), threading.Lock()


def home():
    if processes.WINDOWS:  # here npm puts the programs straight into the folder
        return commands.npm_home()
    return os.path.join(os.path.expanduser("~"), ".local")


def here(k):
    return shutil.which(k, path=commands.env()["PATH"]) or ""


def command(k):
    """How to sign in from a terminal: the short command when a terminal knows it, or else with its whole address."""
    exe = here(k)
    if processes.WINDOWS and exe:  # for PowerShell, where a bare name picks npm's .ps1 file and that is often not allowed to run
        known = shutil.which(k)
        first = k + ".cmd" if known and known.lower().endswith(".cmd") else k if known else f'& "{exe}"'
        return first + SIGN_IN[k][len(k):]
    return SIGN_IN[k] if not exe or shutil.which(k) else exe + SIGN_IN[k][len(k):]


def public():
    return {k: {**s, "here": bool(here(k)), "package": PACKAGE[k], "size": SIZE[k], "command": command(k)} for k, s in _state.items()}


def get(k):
    if k not in PACKAGE:
        raise ValueError("Choose one of the agents")
    with _lock:
        if _state[k]["getting"] or here(k):
            return
        if not shutil.which("npm", path=commands.env()["PATH"]):
            raise ValueError("npm was not found. Install Node first")
        if shutil.disk_usage(os.path.expanduser("~")).free < (SIZE[k] + 1000) * 1e6:
            raise ValueError("There is not enough free space on this computer")
        _state[k].update(getting=True, error="")
    threading.Thread(target=_get, args=(k,), daemon=True).start()


def _get(k):
    said = ""
    try:
        with _turn:  # one download at a time
            e = commands.env()
            cmd = memory.inside(["npm", "install", "--global", "--prefix", home(), "--no-fund", "--no-audit", PACKAGE[k] + "@latest"], e)
            if processes.WINDOWS:
                cmd = processes.program(cmd, e["PATH"])
            r = subprocess.run(cmd, env=e, cwd=os.path.expanduser("~"), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1200,
                               **{"encoding": "utf-8", "errors": "replace", **processes.TEXT})
            if r.returncode or not here(k):
                said = (r.stderr or r.stdout)[-1500:]
    except (OSError, subprocess.SubprocessError) as x:
        said = repr(x)
    if said:
        print("tools:", k, said, flush=True)
    _state[k].update(getting=False, error="The download did not finish. Check the internet connection and try again" if said else "")
