# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""How each agent is started and resumed: its command line, environment and limits, whether it is ready, and reading its event lines.
answer() asks one question outside the job list."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import db
from content import library as lib
from system import memory, processes
from system.processes import kill

AGENTS = {"codex": "Codex", "claude": "Claude Code", "opencode": "OpenCode"}
PAIRS = [f"{a}+{b}" for i, a in enumerate(AGENTS) for b in list(AGENTS)[i + 1:]]  # two agents can write the same script
SHELL = ("ffmpeg", "ffprobe", "npx remotion", "node", "python", "python3", "bash .claude/skills/content-studio/scripts", "ls", "mkdir", "cp", "cat", "head", "tail", "wc")
OURS = ("BRAND.md", "CLAUDE.md", "CONTENT_PLAN.md", "PRODUCTS.md", "brand.json", ".claude/*", ".hub/*")  # files a video job never changes
LANE = {"script": "write", "package": "write", "post": "write", "preview": "edit", "full": "edit"}
LIMIT = {"script": 40 * 60, "post": 30 * 60, "package": 90 * 60, "preview": 3 * 3600, "full": 6 * 3600}
stopping = threading.Event()  # the app is closing: nothing new may go on


def command(agent, last, live=False):
    if agent == "codex":
        lib_dir = os.path.join(db.HUB, "node_modules")  # Remotion keeps its cache there
        return ["codex", "exec", "-C", db.root(), "--skip-git-repo-check", "-s", "workspace-write",
                *(["--add-dir", lib_dir] if os.path.isdir(lib_dir) else []),
                "-c", "sandbox_workspace_write.network_access=true", "-c", 'project_doc_fallback_filenames=["CLAUDE.md"]',
                *LIVE[:2 * live], "--json", "-o", last, "-"]
    if agent == "opencode":
        return opencode()
    tools = "Read,Write,Edit,Glob,Grep,Skill,WebSearch,WebFetch," + ",".join(
        f"Bash({c}:*)" for c in SHELL)
    if processes.WINDOWS:  # Claude Code without Git Bash runs the same commands in PowerShell
        tools += "," + ",".join(f"PowerShell({c}:*)" for c in SHELL)
    return ["claude", "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--allowedTools", tools]

LIVE = ["-c", 'web_search="live"']  # Codex: today's pages instead of its saved copies


def resume(cmd, agent, sid):
    """The same command, taking up a conversation again."""
    if agent == "codex":
        return [*cmd[:-1], "resume", sid, "-"]
    return [*cmd, "--session" if agent == "opencode" else "--resume", sid]


def session(line):
    """The conversation's id, from the first events of each agent."""
    try:
        e = json.loads(line)
        s = (e.get("thread_id") or e.get("session_id") or e.get("sessionID")) if isinstance(e, dict) else None
    except ValueError:
        return ""
    return s if isinstance(s, str) and re.fullmatch(r"[\w-]{6,80}", s) else ""


def opencode():
    """Its own private server, so stopping the job stops everything. What it may do is in opencode_rules()."""
    model = db.app_setting("opencode_model")
    return ["opencode", "run", "--standalone", "--auto", "--format", "json", *(["--model", model] if model else [])]


def opencode_rules(read_only):
    """OpenCode has no sandbox, so the limits are written out. The last matching rule wins, and a refused action stays refused."""
    def rule(action, resource, effect="deny"):
        return {"action": action, "resource": resource, "effect": effect}
    r = [rule("*", "*")]  # anything not named here stays off, also tools that OpenCode adds later
    r += [rule(a, "*", "allow") for a in ("read", "glob", "grep", "skill", "webfetch", "websearch", *(() if read_only else ("edit", "subagent")))]
    r += [rule("read", "*.env"), rule("read", "*.env.*")]
    if not read_only:
        r += [rule("external_directory", os.path.join(d, "*"), "allow") for d in (os.path.join(db.HUB, "node_modules"), tempfile.gettempdir())]
        r += [rule("shell", c + (" *" if "/" not in c else "/*"), "allow") for c in SHELL]
        r += [rule("edit", p) for p in OURS]
    return json.dumps({"share": "disabled", "permissions": r})


def said(out):
    """The last answer in OpenCode's list of events, or what went wrong."""
    text = ""
    for line in out.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("type") in ("text", "error"):
            text = describe(line) or text
    return text


def talk(agent, cwd, last, live=False):
    """The set-up chat: may read files, may not change any."""
    if agent == "codex":
        return ["codex", "exec", "-C", cwd, "--skip-git-repo-check", "-s", "read-only", "--ephemeral",
                "-c", 'project_doc_fallback_filenames=[]', *LIVE[:2 * live], "-o", last, "-"]
    if agent == "opencode":
        return opencode()
    return ["claude", "-p", "--output-format", "text", "--allowedTools", "Read,Glob,Grep,WebFetch,WebSearch", "--disallowedTools", "Bash,Write,Edit"]


def answer(agent, cwd, ask, hold, limit, fake=None, live=False, write=False, extra=""):
    """One question outside the job list; returns the agent's last words. It only reads files, unless write (Codex making a picture).
    hold(process) keeps it so it can be stopped, and says False when the owner already stopped it. fake: tests only."""
    folder = os.path.join(db.HOME, "data", "chat")
    os.makedirs(folder, exist_ok=True)
    last, timed = os.path.join(folder, f"answer-{time.time_ns()}.txt"), threading.Event()
    cmd = [*json.loads(fake), *([extra] if extra else [])] if fake else command(agent, last) if write else talk(agent, cwd, last, live)
    try:
        e = env(read_only=not write)
        p = processes.start(cmd if fake else memory.inside(cmd, e), cwd=cwd, env=e, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
        if not hold(p):
            kill(p)
        clock = threading.Timer(limit, lambda: (timed.set(), kill(p)))
        clock.daemon = True
        clock.start()
        out, _ = p.communicate(ask)
        clock.cancel()
        text = lib.read(last) or (said(out) if agent == "opencode" and not fake else out)
    except FileNotFoundError:
        raise ValueError(f"{AGENTS[agent]} is not installed on this computer")
    finally:
        try:
            os.remove(last)
        except OSError:
            pass
    if timed.is_set():
        raise ValueError("This took too long. Try again")
    if p.returncode:
        raise ValueError(f"{AGENTS[agent]} stopped with an error. {(said(out) or out.strip())[-300:]}")
    return text


def env(read_only=False):
    e = dict(os.environ)
    e["OPENCODE_CONFIG_CONTENT"] = opencode_rules(read_only)
    e["OPENCODE_DISABLE_AUTOUPDATE"] = "1"
    e["TMPDIR"] = memory.room()
    home = os.path.expanduser("~")
    e["PATH"] = os.pathsep.join([os.path.dirname(sys.executable), f"{home}/.local/bin", f"{home}/.npm-global/bin", f"{home}/.opencode/bin", e.get("PATH", "")])
    if processes.WINDOWS:
        e["TEMP"] = e["TMP"] = e["TMPDIR"]
        e["PYTHONUTF8"], e["PYTHONIOENCODING"] = "1", "utf-8"
        first = [os.path.dirname(sys.executable), npm_home()]
        git = shutil.which("git", path=e["PATH"])
        if git:  # Git's bash for .sh scripts, ahead of the one in System32, which is another Linux
            up = os.path.dirname(os.path.dirname(git))  # git.exe lies in cmd/, bin/ or mingw64/bin/
            first += [d for d in (os.path.join(u, "bin") for u in (up, os.path.dirname(up))) if os.path.isfile(os.path.join(d, "bash.exe"))][:1]
        e["PATH"] = os.pathsep.join([*first, e["PATH"], os.path.join(e.get("PROGRAMFILES", ""), "nodejs")])
    return e


def npm_home():
    """Where npm puts programs on Windows when no one asked for another place."""
    return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~/AppData/Roaming"), "npm")


def tell_status(k):
    try:
        cmd = processes.program([k], env()["PATH"])
    except FileNotFoundError:
        return {"name": AGENTS[k], "ok": False, "msg": "Not installed on this computer"}

    def ask(*args):
        try:
            r = subprocess.run([*cmd, *args], capture_output=True, text=True, timeout=20, env=env(), stdin=subprocess.DEVNULL, **processes.TEXT)
            return r.stdout + r.stderr if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    if k == "opencode":
        models = [x.strip() for x in ask("models", "--standalone").splitlines() if re.fullmatch(r"[\w.@-]+/\S+", x.strip())]
        return {"name": AGENTS[k], "ok": bool(models), "models": models, "model": db.app_setting("opencode_model"),
                "msg": "Installed, ready" if models else "Installed, but it needs version 2 and a model"}
    out = ask(*{"codex": ["login", "status"], "claude": ["auth", "status"]}[k])
    ok = bool(out) and '"loggedIn": false' not in out
    return {"name": AGENTS[k], "ok": ok, "msg": "Signed in, ready" if ok else "Installed, but not signed in"}


def agent_status():
    """Is each agent installed and ready? Uses their own status commands; costs nothing."""
    with ThreadPoolExecutor() as pool:
        return dict(zip(AGENTS, pool.map(tell_status, AGENTS)))


def describe(line):
    """One short human line from the agents' JSON event streams."""
    try:
        e = json.loads(line)
    except ValueError:
        return ""
    if not isinstance(e, dict):
        return ""
    item = e.get("item") or {}
    if item.get("type") == "agent_message":
        return item.get("text", "")
    if item.get("type") == "command_execution" and e.get("type") == "item.started":
        return "Running a command"
    if item.get("type") == "file_change":
        return "Writing files"
    if e.get("type") in ("text", "tool_use") and isinstance(e.get("part"), dict):  # OpenCode
        return str(e["part"].get("text") or {"shell": "Running a command", "read": "Reading project files", "write": "Writing files",
                                             "edit": "Writing files", "patch": "Writing files"}.get(e["part"].get("tool"), "Working"))
    if e.get("type") in ("error", "turn.failed"):
        x = e.get("error")
        return str(e.get("message") or (x.get("message") if isinstance(x, dict) else x) or "")
    if e.get("type") == "assistant":
        for c in (e.get("message") or {}).get("content", []):
            if c.get("type") == "text":
                return c["text"]
            if c.get("type") == "tool_use":
                return {"Bash": "Running a command", "Read": "Reading project files", "Write": "Writing files",
                        "Edit": "Writing files"}.get(c.get("name"), "Working")
    if e.get("type") == "result":
        return str(e.get("result") or "")
    return ""
