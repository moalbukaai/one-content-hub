# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Starts the real app as a program, on a free port with its own empty folder, and talks to it as its pages do.

Nothing of the app is imported, so these tests keep working when the app's files are split or moved.
"""
import hashlib
import http.client
import json
import os
import shutil
import signal
import site
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import quote

TESTS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TESTS)
APP = os.path.join(ROOT, "app")
SERVER = os.path.join(APP, "server.py")
FAKE = os.path.join(TESTS, "fake_agent.py")
OTHER_NAME = "hub.example.test"  # a second address the owner allowed, with HUB_NAMES
WINDOWS = os.name == "nt"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait(check, seconds=30, what="the app"):
    """The first true answer of check(), asked again and again."""
    end = time.monotonic() + seconds
    while True:
        r = check()
        if r:
            return r
        if time.monotonic() > end:
            raise AssertionError(f"Timed out waiting for {what}")
        time.sleep(.05)


def stubs(folder):
    """Programs with the agents' names that only answer "are you ready", so a test never reaches a real one."""
    os.makedirs(folder)
    says = {"codex": "Logged in", "claude": '{"loggedIn": false}', "opencode": "fake/model-free"}
    for name, text in says.items():
        if WINDOWS:
            with open(os.path.join(folder, name + ".cmd"), "w") as f:
                f.write(f"@echo off\necho {text}\n")
        else:
            p = os.path.join(folder, name)
            with open(p, "w") as f:
                f.write(f"#!/bin/sh\necho '{text}'\n")
            os.chmod(p, 0o755)


# ---------- "discover" runs the areas side by side, each in its own process
# the two areas that open Chrome share one, so that only one browser runs at a time
TOGETHER = {"test_posts": "chrome", "test_pages": "chrome"}
_parts = {}  # group -> Part


class Part(unittest.TestCase):
    """One process of tests. The first one to run starts them all; each then waits for its own and shows what it said."""

    def __init__(self, group):
        super().__init__()
        self.group, self.modules, self.proc, self.out = group, [], None, None

    def __str__(self):
        return " and ".join(self.modules)

    def start(self):
        self.out = tempfile.TemporaryFile()
        self.proc = subprocess.Popen([sys.executable, "-m", "unittest", "-v", *self.modules], cwd=TESTS, stdin=subprocess.DEVNULL,
                                     stdout=self.out, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def runTest(self):
        for p in _parts.values():
            if not p.proc:
                p.start()
        self.proc.wait(600)
        self.out.seek(0)
        said = self.out.read().decode("utf-8", "replace").replace("\r\n", "\n")
        self.out.close()
        sys.stderr.write("\n" + said.encode(sys.stderr.encoding or "utf-8", "replace").decode(sys.stderr.encoding or "utf-8"))
        self.assertEqual(self.proc.returncode, 0, "see the output above")


def in_parallel(module):
    """The load_tests of a test module: with "discover" it becomes part of a process; asked for by name it runs as usual."""
    def load_tests(loader, tests, pattern):
        if not pattern or loader.testNamePatterns:
            return tests
        group = TOGETHER.get(module, module)
        new = group not in _parts
        part = _parts.setdefault(group, Part(group))
        part.modules.append(module)
        return unittest.TestSuite([part] if new else [])
    return load_tests


class Hub:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="hub-test-")
        self.home, user = os.path.join(self.tmp, "hub"), os.path.join(self.tmp, "user")
        os.makedirs(self.home)
        os.makedirs(os.path.join(user, "AppData", "Roaming"))  # Chrome wants these to exist
        os.makedirs(os.path.join(user, "AppData", "Local"))
        stubs(os.path.join(self.tmp, "bin"))
        self.port = free_port()
        role = lambda r: json.dumps([sys.executable, FAKE, r])
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("HUB_")}
        self.env.update(HUB_HOME=self.home, HUB_HOST="127.0.0.1", HUB_PORT=str(self.port), HUB_NAMES=OTHER_NAME,
                        HUB_REMOTION_PORT=str(free_port()), HUB_FAKE_AGENT=role("job"), HUB_FAKE_CHAT=role("chat"),
                        HUB_FAKE_TRENDS=role("trends"), HUB_FAKE_PICTURE=role("picture"),
                        HOME=user, USERPROFILE=user, APPDATA=os.path.join(user, "AppData", "Roaming"),
                        PATH=os.path.join(self.tmp, "bin") + os.pathsep + os.environ.get("PATH", ""), PYTHONDONTWRITEBYTECODE="1",
                        PYTHONUSERBASE=site.getuserbase())  # packages installed for this user are still found with the other HOME
        self.log = os.path.join(self.tmp, "server.log")
        self.proc = None

    # ---------- the program
    def start(self):
        flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {"start_new_session": True}
        with open(self.log, "ab") as out:
            self.proc = subprocess.Popen([sys.executable, SERVER], cwd=self.tmp, env=self.env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **flags)

        def up():
            if self.proc.poll() is not None:
                raise AssertionError("The app did not start:\n" + self.output())
            try:
                return self.request("GET", "/api/hub")[0] == 200
            except OSError:
                return False
        wait(up, 40, "the app to start:\n" + self.output())

    def stop(self):
        p, self.proc = self.proc, None
        if not p or p.poll() is not None:
            return
        if WINDOWS:  # there is no polite signal for a program without a window. The app goes first, or it could still note that its agent died;
            p.kill()  # Windows then ends the agents it started (the Job Object in app/system/processes.py)
        else:
            p.send_signal(signal.SIGTERM)
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(10)

    def close(self):
        self.stop()
        if sys.platform == "linux" and shutil.which("systemctl"):  # the memory limit the app set for this folder (app/system/memory.py)
            group = f"onecontenthub{hashlib.sha1(self.home.encode()).hexdigest()[:8]}.slice"
            subprocess.run(["systemctl", "--user", "revert", group], capture_output=True, timeout=30)
        for _ in range(100):  # Windows lets go of files a moment after their program ends
            shutil.rmtree(self.tmp, ignore_errors=True)
            if not os.path.exists(self.tmp):
                return
            time.sleep(.1)
        print("tests: could not remove", self.tmp, file=sys.stderr)

    def output(self):
        try:
            with open(self.log, encoding="utf-8", errors="replace") as f:
                return f.read()[-4000:]
        except OSError:
            return ""

    # ---------- requests
    def request(self, method, url, body=None, brand="", headers=None, hub=True):
        """(status, headers, bytes). body: a dict is sent as JSON, bytes as they are."""
        h = {"X-Hub": "1"} if hub else {}
        if brand:
            h["X-Brand"] = brand
        if isinstance(body, (dict, list)):
            body, h["Content-Type"] = json.dumps(body).encode(), "application/json"
        h.update(headers or {})
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            c.request(method, url, body, h)
            r = c.getresponse()
            return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read()
        finally:
            c.close()


class HubCase(unittest.TestCase):
    """One app for each test class."""
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.hub = Hub()
        cls.addClassCleanup(cls.hub.close)
        cls.hub.start()

    def api(self, method, url, body=None, brand=None, status=200, **more):
        """The JSON answer; fails when the status is not the expected one."""
        got, _, raw = self.hub.request(method, url, body, self.brand if brand is None else brand, **more)
        self.assertEqual(got, status, f"{method} {url}: {raw[:600]!r}\n{self.hub.output()[-1500:]}")
        return json.loads(raw)

    def get(self, url, **more):
        return self.api("GET", url, **more)

    def post(self, url, body=None, **more):
        return self.api("POST", url, {} if body is None else body, **more)

    def put(self, url, body, **more):
        return self.api("PUT", url, body, **more)

    brand = ""

    @classmethod
    def new_brand(cls, name="Test Kitchen", **more):
        got, _, raw = cls.hub.request("POST", "/api/brands", {"name": name, **more})
        assert got == 200, raw
        return json.loads(raw)["id"]

    # ---------- files of a brand
    def path(self, *parts, brand=None):
        return os.path.join(self.hub.home, "brands", brand or self.brand, *parts)

    def read(self, *parts, **more):
        with open(self.path(*parts, **more), encoding="utf-8") as f:
            return f.read()

    def release(self, tag):
        os.makedirs(os.path.join(self.hub.home, "fake"), exist_ok=True)
        open(os.path.join(self.hub.home, "fake", "release-" + tag), "w").close()

    def beat(self, tag):
        """The heartbeat of the agent's child process, "" before it starts."""
        try:
            with open(os.path.join(self.hub.home, "fake", "beat-" + tag)) as f:
                return f.read()
        except OSError:
            return ""

    def beating(self, tag, seconds=.6):
        """Does the child process still run?"""
        a = self.beat(tag)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            time.sleep(.05)
            b = self.beat(tag)
            if b and b != a:
                return True
        return False

    def calls(self, role="job"):
        folder, out = os.path.join(self.hub.home, "fake", "calls"), []
        for name in sorted(os.listdir(folder) if os.path.isdir(folder) else []):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                c = json.load(f)
            if c["role"] == role:
                out.append(c)
        return out

    # ---------- the videos and posts
    def video(self, vid):
        return self.get("/api/videos/" + quote(vid))

    def done(self, vid, status="done"):
        """Waits until no job of this video waits or runs, and checks how the last one ended."""
        def idle():
            d = self.video(vid)
            busy = d["status"] == "process" or any(j["status"] in ("queued", "running") for j in d["jobs"]) or d["post"] and d["post"]["making"]
            return None if busy else d
        d = wait(idle, 40, "the agent's work on " + vid)
        if status:
            self.assertEqual(d["jobs"][0]["status"], status, d["jobs"][0]["error"])
        return d

    def new_video(self, title, **more):
        return self.post("/api/videos", {"title": title, **more})["id"]

    def upload(self, vid, name, data, status=200):
        return self.api("PUT", f"/api/videos/{vid}/recording?name={quote(name)}", data, status=status)

    def approve(self, vid, status=200):
        d = self.video(vid)
        v = [d["script_v"], 0, d["preview_v"], d["full_v"], d["pack_v"], 0][d["stage"]]
        return self.post(f"/api/videos/{vid}/approve", {"stage": d["stage"], "v": v}, status=status)

    def to_stage(self, vid, stage, clip):
        """Takes a video that is writing its script to the given step (0 to 5), as the owner would."""
        self.done(vid)
        if stage >= 1:
            self.approve(vid)
        if stage >= 2:
            self.upload(vid, "me.mp4", clip)
            self.post(f"/api/videos/{vid}/start")
            self.done(vid)
        for _ in range(3, stage + 1):
            self.approve(vid)
            d = self.video(vid)
            if d["jobs"][0]["status"] in ("queued", "running"):
                self.done(vid)
        self.assertEqual(self.video(vid)["stage"], stage)


def made(name, *how):
    """The bytes of a tiny real file that ffmpeg makes."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, name)
        subprocess.run(["ffmpeg", "-v", "error", "-y", *how, p], check=True, timeout=60, stdin=subprocess.DEVNULL)
        with open(p, "rb") as f:
            return f.read()


def clip(seconds=1):
    """A recording: picture and sound."""
    return made("clip.mp4", "-f", "lavfi", "-i", f"color=c=teal:s=180x320:d={seconds}:r=10", "-f", "lavfi", "-i", f"sine=d={seconds}",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest")


def tiny_png():
    return made("a.png", "-f", "lavfi", "-i", "color=c=red:s=64x64:d=1", "-frames:v", "1", "-update", "1")
