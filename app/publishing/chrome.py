# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Opens, finds and closes the real Chrome window that uses one of the app's own profile folders.

Every function takes the profile folder, and only the Chrome using exactly that folder is ever touched: the owner's own Chrome is not.
"""
import os
import re
import shutil
import signal
import subprocess
import time

WINDOWS = os.name == "nt"
if WINDOWS:
    import ctypes
    import winreg
    from ctypes import wintypes

    import psutil

CLOSE_WAIT = 15  # seconds Chrome gets to save the logins and leave by itself


class Failed(Exception):
    """Chrome could not be opened; the message tells the owner what to do."""


def owner_pid(folder):
    """The Chrome that is using this profile, if any."""
    if WINDOWS:
        want = os.path.normcase("--user-data-dir=" + os.path.abspath(folder))
        for p in psutil.process_iter(["name"]):
            if (p.info["name"] or "").lower() != "chrome.exe":
                continue
            try:
                args = p.cmdline()
            except (psutil.Error, OSError):
                continue
            # the browser itself; its helpers carry --type=
            if any(os.path.normcase(a) == want for a in args) and not any(a.startswith("--type=") for a in args):
                return p.pid
        return None
    try:  # Chrome keeps host-pid in this link
        pid = int(os.readlink(os.path.join(folder, "SingletonLock")).rsplit("-", 1)[1])
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return pid if folder.encode() in f.read() else None
    except (OSError, ValueError, IndexError):
        return None


def close(folder):
    pid = owner_pid(folder)
    if pid:
        try:
            if WINDOWS:
                ask_to_close(pid)
            else:
                os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        end = time.time() + CLOSE_WAIT
        while owner_pid(folder) and time.time() < end:
            time.sleep(.2)
        if WINDOWS:
            force(folder)
    try:
        os.remove(os.path.join(folder, "DevToolsActivePort"))
    except OSError:
        pass


def ask_to_close(pid):
    """Windows: what the window's close button does, for every window of this Chrome, so it saves before it leaves."""
    user = ctypes.WinDLL("user32")
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(window, _):
        owner, name = wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid and user.GetClassNameW(window, name, 64) and name.value == "Chrome_WidgetWin_1":
            user.PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
        return True
    user.EnumWindows(each, 0)


def force(folder):
    """Windows: our Chrome did not leave in time (a question on the page, or no window at all)."""
    pid = owner_pid(folder)
    if pid:
        try:
            p = psutil.Process(pid)
            p.kill()
            p.wait(5)
        except (psutil.Error, OSError):
            pass


def desktop_env():
    e = dict(os.environ)
    if not WINDOWS and not os.environ.get("HUB_CHROME_ARGS"):
        out = subprocess.run(["systemctl", "--user", "show-environment"], capture_output=True, text=True, timeout=10).stdout
        e.update(x.split("=", 1) for x in out.splitlines() if re.match(r"(DISPLAY|WAYLAND_DISPLAY|XAUTHORITY|XDG_\w+|DBUS_SESSION_BUS_ADDRESS)=", x))
        if not (e.get("DISPLAY") or e.get("WAYLAND_DISPLAY")):
            raise Failed("Nobody is logged in to this computer's desktop. Log in there (or by remote desktop), then try again")
    return e


def program():
    """Where Chrome is installed."""
    if not WINDOWS:
        return "google-chrome"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            path = winreg.QueryValue(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe").strip('"')
        except OSError:
            continue
        if os.path.isfile(path):
            return path
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        path = os.path.join(os.environ.get(var, ""), "Google", "Chrome", "Application", "chrome.exe")
        if os.environ.get(var) and os.path.isfile(path):
            return path
    raise Failed("Google Chrome was not found. Install it on this computer, then try again")


def start(cmd, env):
    quiet = dict(env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not WINDOWS:
        subprocess.Popen(cmd, start_new_session=True, **quiet)
        return
    # on its own, so closing or restarting the app leaves the window open
    alone = subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(cmd, creationflags=alone | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)
    except PermissionError:  # the app runs inside a group that nothing may leave
        subprocess.Popen(cmd, creationflags=alone, **quiet)


def launch(folder, url, debug):
    if WINDOWS:
        folder = os.path.abspath(folder)  # it is inside the user's own folder; chmod means nothing here
        os.makedirs(folder, exist_ok=True)
    else:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        os.chmod(folder, 0o700)
    cmd = [program(), f"--user-data-dir={folder}", "--no-first-run", "--no-default-browser-check", "--hide-crash-restore-bubble"]
    if WINDOWS:
        cmd.append("--disable-background-mode")  # closing the window ends it
    if debug:  # reachable from this PC only, and only while a page is being filled or reviewed
        cmd += ["--remote-debugging-port=0", "--remote-debugging-address=127.0.0.1"]
        if not os.environ.get("HUB_CHROME_ARGS"):  # draws by itself, without waiting for the (remote) desktop to ask for it
            if WINDOWS:  # a window behind other windows goes on drawing
                cmd += ["--disable-features=CalculateNativeWinOcclusion", "--disable-backgrounding-occluded-windows"]
            else:
                cmd += ["--ozone-platform=x11", "--disable-gpu"]
    cmd += os.environ.get("HUB_CHROME_ARGS", "").split() + [url]
    if not WINDOWS and shutil.which("systemd-run"):  # its own group, so an app restart does not close the window
        cmd = ["systemd-run", "--user", "--scope", "--collect", "-q", "--", *cmd]
    start(cmd, desktop_env())
    end = time.time() + 25
    while time.time() < end:
        if owner_pid(folder) and (not debug or port(folder)):
            return
        time.sleep(.2)
    raise Failed("Chrome did not open on your computer. Try again")


def port(folder):
    try:
        with open(os.path.join(folder, "DevToolsActivePort")) as f:
            return int(f.readline())
    except (OSError, ValueError):
        return None
