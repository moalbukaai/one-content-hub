# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Remotion Studio while the agent edits, so the owner can watch the timeline change live."""
import os
import signal
import socket
import subprocess

import db
from system import memory, processes

HOST = os.environ.get("HUB_HOST", "127.0.0.1")
PORT = int(os.environ.get("HUB_REMOTION_PORT", "3015"))
proc = None


def up():
    try:
        socket.create_connection((HOST, PORT), 0.3).close()
        return True
    except OSError:
        return False


def start(env):
    """Opens Studio for the brand in use. A problem here never stops the edit."""
    global proc
    stop()
    if up():
        return
    bind = os.path.join(db.HERE, "system", "studio_bind.js").replace(os.sep, "/")  # Node reads a backslash here as an escape
    env = {**env, "HUB_BIND": HOST, "HUB_BIND_PORT": str(PORT), "NODE_OPTIONS": f'--require "{bind}"'}
    try:
        with open(os.path.join(db.data(), "logs", "studio.log"), "w") as log:
            proc = processes.start(memory.inside(["npx", "--no-install", "remotion", "studio", "src/index.jsx", "--no-open", f"--port={PORT}"], env),
                                cwd=os.path.join(db.root(), "remotion"), env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT)
    except OSError as e:
        print("studio:", repr(e), flush=True)


def stop():
    global proc
    p, proc = proc, None
    if not p:
        return
    try:
        if os.name == "posix":
            os.killpg(p.pid, signal.SIGTERM)
        else:
            processes.kill(p)  # npx, Studio and the browser it opened
        p.wait(10)
    except (OSError, subprocess.SubprocessError) as e:
        print("studio:", repr(e), flush=True)
