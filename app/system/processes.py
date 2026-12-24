# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The one place that knows how running programs differs between systems: finding, starting, pausing and stopping them.

On Linux each agent gets its own session, and /proc tells what it started. Windows has Job Objects for that: one shared by everything
the agents start, which carries the memory limit and ends it all if the app dies, and inside it one for each start, so stopping finds
also what lost its parent. psutil is needed on Windows only.
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time

WINDOWS = os.name == "nt"
TEXT = {}  # extra arguments for subprocess.run that reads text
before_start = None  # system/memory.py puts its ready() here; it imports this module, so this one cannot import it
BUSY = "This file is open in another program. Close it and try again"


class Busy(PermissionError, ValueError):
    """A file Windows will not let go of. The server shows a ValueError to the owner; other code may catch it as an OSError."""


def program(cmd, path):
    """The command with its program's whole address. FileNotFoundError when it is not there.
    On Windows npm installs programs as .cmd files. cmd.exe cannot be given text safely, so we start what the file would start."""
    exe = shutil.which(cmd[0], path=path)
    if not exe:
        raise FileNotFoundError(cmd[0])
    if WINDOWS and exe.lower().endswith((".cmd", ".bat")):
        return [*_shim(exe, path), *cmd[1:]]
    return [exe, *cmd[1:]]


def _shim(file, path):
    """What a .cmd file of npm starts: [node, script] or [program]. The file itself when it is written another way."""
    try:
        with open(file, encoding="utf-8", errors="replace") as f:
            code = f.read(20000)
    except OSError:
        return [file]
    here = os.path.dirname(os.path.abspath(file))
    m = re.search(r'(?:"%(?:_prog|NODE_EXE)%"((?:[ \t]+[^"%&|<>\s]+)*)[ \t]+)?"([^"\r\n]+)"[ \t]+%\*', code)
    if not m:
        return [file]
    flags, target = (m[1] or "").split(), m[2]
    name = re.fullmatch(r"%(\w+)%", target)
    if name:  # npm.cmd and npx.cmd keep the script in a variable; its first value is the one beside them
        value = re.search(rf'SET "{name[1]}=(%~?dp0%?[^"\r\n]+)"', code, re.I)
        target = value[1] if value else ""
    start = re.match(r"%~?dp0%?\\?", target, re.I)
    if not start:
        return [file]
    target = os.path.join(here, target[start.end():])
    if not os.path.isfile(target):
        return [file]
    if target.lower().endswith(".exe"):
        return [target]
    if not re.search(r"%_prog%|%NODE_EXE%", code):
        return [file]
    node = os.path.join(here, "node.exe")
    node = node if os.path.isfile(node) else shutil.which("node", path=path)
    if not node:
        raise FileNotFoundError("node")
    return [node, *flags, target]


def start(cmd, env, **kw):
    """Popen for a program that may be paused or stopped later, with everything it starts."""
    if not WINDOWS:
        return subprocess.Popen(cmd, env=env, start_new_session=True, **kw)
    before_start()  # makes the shared job
    # suspended until it is in the jobs, so nothing it starts can be outside them
    p = subprocess.Popen(program(cmd, env.get("PATH")), env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
                         | subprocess.BELOW_NORMAL_PRIORITY_CLASS | 0x4, **kw)  # 0x4: CREATE_SUSPENDED
    try:
        p.job, p.held = _job(), {}
        if p.job:
            weakref.finalize(p, _k32.CloseHandle, p.job)
        if _shared and not _k32.AssignProcessToJobObject(_shared, int(p._handle)):
            _warn("a program could not be put under the memory limit", ctypes.get_last_error())
        if p.job and not _k32.AssignProcessToJobObject(p.job, int(p._handle)):
            _warn("a program could not be grouped with what it starts", ctypes.get_last_error())
    finally:
        try:
            psutil.Process(p.pid).resume()
        except psutil.Error:
            p.kill()
    return p


def tree(pid):
    """Every process started under pid, including those that made their own group."""
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                with open(f"/proc/{d}/stat", "rb") as f:
                    kids.setdefault(int(f.read().rsplit(b")", 1)[1].split()[1]), []).append(int(d))
            except (OSError, ValueError, IndexError):
                pass
    out, todo = [], [pid]
    while todo:
        more = kids.get(todo.pop(), [])
        out += more
        todo += more
    return out


def send(p, sig):
    if p.poll() is not None:
        return
    try:
        os.killpg(p.pid, sig)
    except OSError:
        pass
    for pid in tree(p.pid):
        try:
            os.kill(pid, sig)
        except OSError:
            pass


def pause(p, on):
    """Freeze or continue a program and everything it started."""
    if not WINDOWS:
        if on:
            for _ in range(2):  # twice, to catch anything started during the first pass
                send(p, signal.SIGSTOP)
        else:
            send(p, signal.SIGCONT)
        return
    if not on:
        for x in p.held.values():
            try:
                x.resume()
            except psutil.Error:
                pass
        p.held.clear()
        return
    for _ in range(2):
        for x in _members(p):
            if x.pid not in p.held:  # Windows counts: suspended twice needs two resumes
                try:
                    x.suspend()
                    p.held[x.pid] = x
                except psutil.Error:
                    pass


def kill(p):
    """Stop a program and everything it started (renders included)."""
    if WINDOWS:
        return _kill(p)
    send(p, signal.SIGCONT)  # a frozen process cannot react to being stopped
    rest = tree(p.pid)  # some agents start their worker in a group of its own
    try:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass
    for pid in rest:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def retry(fn, *a):
    """fn(*a). Windows refuses to delete or replace a file while someone has it open, mostly for a moment: try again for 2 seconds."""
    for left in range(20 if WINDOWS else 0, -1, -1):
        try:
            return fn(*a)
        except PermissionError as e:
            if not WINDOWS:
                raise
            if not left:
                raise Busy(BUSY) from e
            time.sleep(.1)


def reserved(name):
    """A name Windows keeps for itself, so no file or folder can have it."""
    return WINDOWS and bool(re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)([ .].*)?", name))


if WINDOWS:
    import ctypes
    import weakref
    from ctypes import wintypes as w

    import psutil

    # never run a program just because it lies in the current folder (agents write into the brand's folder)
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    TEXT = {"encoding": "utf-8", "errors": "replace", "creationflags": subprocess.CREATE_NO_WINDOW}
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    for _name, _res, _args in (
            ("CreateJobObjectW", w.HANDLE, (w.LPVOID, w.LPCWSTR)),
            ("SetInformationJobObject", w.BOOL, (w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD)),
            ("QueryInformationJobObject", w.BOOL, (w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, w.LPDWORD)),
            ("AssignProcessToJobObject", w.BOOL, (w.HANDLE, w.HANDLE)),
            ("TerminateJobObject", w.BOOL, (w.HANDLE, w.UINT)),
            ("CloseHandle", w.BOOL, (w.HANDLE,))):
        getattr(_k32, _name).restype, getattr(_k32, _name).argtypes = _res, _args
    _shared, _warned, _lock = None, False, threading.Lock()

    class _Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", w.LARGE_INTEGER), ("PerJobUserTimeLimit", w.LARGE_INTEGER), ("LimitFlags", w.DWORD),
                    ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", w.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", w.DWORD), ("SchedulingClass", w.DWORD)]

    class _Limits(ctypes.Structure):
        _fields_ = [("Basic", _Basic), ("IoInfo", ctypes.c_ulonglong * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    class _Pids(ctypes.Structure):
        _fields_ = [("Assigned", w.DWORD), ("Count", w.DWORD), ("Ids", ctypes.c_size_t * 4096)]

    def _warn(what, code):
        global _warned
        if not _warned:
            print("system:", what, f"(Windows error {code})", flush=True)
            _warned = True

    def _job():
        return _k32.CreateJobObjectW(None, None)

    def limit_memory(size):
        """Makes the shared job: at most size bytes for all of it, and all of it ends when the app does. False when Windows refuses."""
        global _shared
        with _lock:
            if _shared:
                return True
            job, limits = _job(), _Limits()
            limits.Basic.LimitFlags = 0x200 | 0x2000  # JOB_MEMORY, KILL_ON_JOB_CLOSE
            limits.JobMemoryLimit = size
            if not job or not _k32.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                _warn("the memory limit could not be set", ctypes.get_last_error())
                return False
            _shared = job  # never closed: Windows does it when the app ends, and that ends the programs
            return True

    def empty():
        """Ends what is still in the shared job."""
        if _shared:
            _k32.TerminateJobObject(_shared, 1)

    def memory():
        """(all, free to use now) in bytes."""
        m = psutil.virtual_memory()
        return m.total, m.available

    def _members(p):
        """The living processes of one start."""
        ids, found = set(), _Pids()
        if p.job and _k32.QueryInformationJobObject(p.job, 3, ctypes.byref(found), ctypes.sizeof(found), None):
            ids.update(found.Ids[:found.Count])
        if p.poll() is None:
            try:
                ids.update([p.pid, *(x.pid for x in psutil.Process(p.pid).children(recursive=True))])
            except psutil.Error:
                pass
        out = []
        for i in ids:
            try:
                x = psutil.Process(i)
                if x.name().lower() != "conhost.exe":  # the hidden console; it goes when its programs do
                    out.append(x)
            except psutil.Error:
                pass
        return out

    def _kill(p):
        pause(p, False)  # a frozen process cannot react to being stopped
        rest = _members(p)
        if rest and p.poll() is None:
            # Ctrl+Break reaches only a shared console, and each agent has its own hidden one: a small helper joins it to ask politely.
            try:
                subprocess.run([sys.executable, "-I", "-c", "import ctypes,sys\nk=ctypes.windll.kernel32\nk.FreeConsole()\n"
                                "n=int(sys.argv[1])\nsys.exit(not(k.AttachConsole(n) and k.GenerateConsoleCtrlEvent(1,n)))", str(p.pid)],
                               creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True, timeout=10)
                end = time.monotonic() + 5
                while time.monotonic() < end and _members(p):
                    time.sleep(.1)
            except (OSError, subprocess.SubprocessError):
                pass
        rest += _members(p)
        if p.job:
            _k32.TerminateJobObject(p.job, 1)
        for x in rest:
            try:
                x.kill()
            except psutil.Error:
                pass
        try:
            p.wait(10)
        except (OSError, subprocess.SubprocessError):
            pass
