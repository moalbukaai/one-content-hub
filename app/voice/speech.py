# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The teleprompter's own speech engine, for owners who choose to download it. Nothing here is installed with the app.

Engine: Cohere Transcribe 2 Nano (Apache 2.0) run by transcribe.cpp (MIT). Both are kept in data/speech/ and removed with one button.
The model has no live mode, so everything said since the last pause is read again with each new piece of sound.
The sound is never written to disk and never leaves this computer.
"""
import array
import hashlib
import json
import os
import platform
import secrets
import shutil
import struct
import subprocess
import sys
import threading
import time
import urllib.request

import db
from system import processes

LANGS = ("ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh")
PACKAGES = ("transcribe-cpp==0.6.0", "transcribe-cpp-native==0.6.0")
MODEL = "https://huggingface.co/handy-computer/cohere-transcribe-2.0-nano-gguf/resolve/e964315c3683c5c767418452ccce0819f455ac11/cohere-transcribe-2.0-nano-Q4_K_M.gguf"
SIZE, SHA = 334728224, "96685bb54510d43e6cd7c729d02931a232466721cc4de3cec5d5d4f3438bcf81"
RATE, FRAME = 16000, 320  # sound arrives as 16-bit samples, 16000 a second; loudness is measured every 20 ms
PAUSE, LONGEST, KEEP = .6, 12, 180  # seconds: a pause that ends a sentence, the longest piece, how long an unused engine stays in memory


def home():
    return os.path.join(db.HOME, "data", "speech")


def model():
    return os.path.join(home(), "nano.gguf")


def ready():
    return os.path.isfile(os.path.join(home(), "ready"))


# ---------- can this computer run it?
def memory():
    """Gigabytes of memory: all, and free to use now. (0, 0) when unknown."""
    if processes.WINDOWS:
        total, free = processes.memory()
        return total / 2 ** 30, free / 2 ** 30
    try:
        with open("/proc/meminfo") as f:
            m = {k: int(v.split()[0]) / 1048576 for k, v in (x.split(":") for x in f)}
        return m["MemTotal"], m["MemAvailable"]
    except (OSError, KeyError, ValueError):
        pass
    try:
        t = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30
        return t, t / 2
    except (OSError, ValueError, AttributeError):
        return 0, 0


def device():
    total, free = memory()
    os.makedirs(os.path.join(db.HOME, "data"), exist_ok=True)
    disk, cores = shutil.disk_usage(os.path.join(db.HOME, "data")).free / 1e9, os.cpu_count() or 1
    known = (platform.system(), platform.machine().lower()) in (("Linux", "x86_64"), ("Linux", "aarch64"), ("Darwin", "arm64"), ("Darwin", "x86_64"), ("Windows", "amd64"))
    can = "system" if not known else "disk" if disk < 1.5 else ""  # why it is impossible
    slow = "" if can else "memory" if total and (total < 5.5 or free < 1.2) else "cores" if cores < 4 else ""  # why it may be too slow
    return {"memory": round(total), "cores": cores, "disk": round(disk), "no": can, "slow": slow}


# ---------- getting and removing it
_job = {"busy": False, "part": 0, "error": "", "stop": False}
_lock = threading.Lock()


def public():
    s = "getting" if _job["busy"] else "ready" if ready() else "none"
    return {"state": s, "part": round(_job["part"], 3), "error": _job["error"], "choice": db.app_setting("speech", ""), "langs": LANGS,
            "size": 360, "device": device()}


def choose(k):
    if k not in ("", "browser", "nano"):
        raise ValueError("Choose one of the two")
    db.set_app_setting("speech", k)


def get():
    with _lock:
        if _job["busy"] or ready():
            return
        no = device()["no"]
        if no:
            raise ValueError("There is not enough free space on this computer" if no == "disk" else "This computer cannot run the speech engine")
        _job.update(busy=True, part=0, error="", stop=False)
    threading.Thread(target=_get, daemon=True).start()


def _get():
    try:
        shutil.rmtree(home(), ignore_errors=True)
        os.makedirs(home())
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-deps", "--only-binary=:all:",
                            "--target", os.path.join(home(), "lib"), *PACKAGES], capture_output=True, text=True, timeout=600, **processes.TEXT)
        if r.returncode:
            print("speech:", r.stderr[-800:], flush=True)
            raise OSError("The speech engine could not be installed")
        seen, got = hashlib.sha256(), 0
        with urllib.request.urlopen(MODEL, timeout=30) as src, open(model() + ".part", "wb") as f:
            while True:
                b = src.read(1 << 20)
                if not b:
                    break
                if _job["stop"]:
                    raise InterruptedError
                f.write(b)
                seen.update(b)
                got += len(b)
                _job["part"] = min(.99, got / SIZE)
        if seen.hexdigest() != SHA:
            raise OSError("The download is damaged. Try again")
        processes.retry(os.replace, model() + ".part", model())  # a virus scanner may still be reading it
        _job["part"] = 0  # shown as Preparing
        with _use:
            _start()
        with open(os.path.join(home(), "ready"), "w") as f:
            f.write(MODEL)
    except InterruptedError:
        shutil.rmtree(home(), ignore_errors=True)
    except Exception as e:
        print("speech:", repr(e), flush=True)
        shutil.rmtree(home(), ignore_errors=True)
        said = str(e) if type(e) is OSError and e.errno is None or isinstance(e, ValueError) else ""
        _job["error"] = said or "The download did not finish. Check the internet connection and try again"
    finally:
        _job["busy"] = False


def remove():
    if _job["busy"]:
        _job["stop"] = True
        return
    with _use:
        _end()
        _delete()
    if db.app_setting("speech", "") == "nano":
        choose("")


def _delete():
    """On Windows the ended engine lets go of its files a moment later."""
    for _ in range(20 if processes.WINDOWS else 1):
        shutil.rmtree(home(), ignore_errors=True)
        if not os.path.exists(home()):
            break
        time.sleep(.1)


# ---------- the engine runs in its own process, so its memory is given back and a crash does not touch the app
_use = threading.RLock()
_p = None
_used = 0
WORKER = r"""
import array, json, os, random, struct, sys
out = os.fdopen(os.dup(1), "w", encoding="utf-8"); os.dup2(2, 1)  # the engine's own messages must not mix with the answers
sys.path.insert(0, sys.argv[1])
import transcribe_cpp as t
def read(n):
    b = b""
    while len(b) < n:
        x = sys.stdin.buffer.read(n - len(b))
        if not x: os._exit(0)  # closing a graphics card the normal way can crash
        b += x
    return b
with t.Model(sys.argv[2]) as m, m.session(n_threads=int(sys.argv[3])) as s:
    s.run(array.array("f", bytes(4 * 16000)), language="en")
    if "cpu" not in str(m.backend).lower():  # a graphics card prepares itself for each length of sound, once: do it now, not while someone reads
        for sec in (3, 6, 12): s.run(array.array("f", (random.uniform(-.1, .1) for _ in range(sec * 16000))), language="en")
    print(json.dumps("ready"), file=out, flush=True)
    while True:
        lang, n = struct.unpack("<2sI", read(6))
        a = array.array("f"); a.frombytes(read(n))
        try: r = s.run(a, language=None if lang == b"--" else lang.decode()).text
        except t.TranscribeError if hasattr(t, "TranscribeError") else Exception: r = ""
        print(json.dumps(r), file=out, flush=True)
"""


def _start():
    global _p, _used
    _used = time.time()
    if _p and _p.poll() is None:
        return
    _p = subprocess.Popen([sys.executable, "-I", "-c", WORKER, os.path.join(home(), "lib"), model(), str(max(2, min(4, (os.cpu_count() or 4) // 2)))],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          **({"creationflags": subprocess.CREATE_NO_WINDOW} if processes.WINDOWS else {}))
    if _answer(180) != "ready":
        _end()
        raise ValueError("The speech engine did not start on this computer")
    threading.Thread(target=_rest, args=(_p,), daemon=True).start()


def _answer(sec):
    t = threading.Timer(sec, _p.kill)
    t.start()
    try:
        return json.loads(_p.stdout.readline() or b"null")
    finally:
        t.cancel()


def _rest(p):
    while p.poll() is None:
        time.sleep(5)
        if time.time() - _used > KEEP:
            with _use:
                if _p is p and time.time() - _used > KEEP:
                    _end()


def _end():
    global _p
    if _p:
        _p.kill()
        _p.wait()
        _p = None


def stop_all():
    _job["stop"] = True
    _end()


def _read(lang, sound):
    global _used
    _start()
    b = sound.tobytes()
    try:
        _p.stdin.write(struct.pack("<2sI", lang.encode(), len(b)) + b)
        _p.stdin.flush()
    except OSError:
        pass
    r = _answer(50)
    _used = time.time()
    if r is None:
        _end()
        raise ValueError("The speech engine stopped. Try again")
    return r.strip()


# ---------- listening
SCRIPTS = (("ar", "\u0600", "\u06ff"), ("el", "\u0370", "\u03ff"), ("ko", "\uac00", "\ud7af"), ("ja", "\u3040", "\u30ff"), ("zh", "\u4e00", "\u9fff"))
OWN = [s[0] for s in SCRIPTS]  # languages with letters of their own; all others here use Latin letters


def written(text):
    """The language of a text by its letters: one of OWN, "latin", or "" when there are none."""
    n = {}
    for c in text:
        if c.isalpha():
            k = next((s for s, a, b in SCRIPTS if a <= c <= b), "latin")
            n[k] = n.get(k, 0) + 1
    if n.get("ja"):
        return "ja"  # Japanese mixes its letters with Chinese ones
    return max(n, key=n.get) if n else ""


def fits(text, may):
    """Could this be one of the expected languages? The model tells no language, and takes a short unclear piece for any of the 14."""
    w, latin = written(text), [x for x in may if x not in OWN]
    if w == "latin":
        return bool(latin) and (latin != ["en"] or all(ord(c) < 128 or not c.isalpha() or written(c) != "latin" for c in text))
    return not w or w in may


class Ear:
    """lang: one language, or several with commas; then the engine finds out which one it is, piece by piece."""

    def __init__(self, lang):
        self.id, self.last = secrets.token_urlsafe(12), ""
        self.may = []
        self.use(lang)
        self.reset()

    def use(self, lang):
        self.may = known(lang) or self.may

    def read(self, sound, done=False):
        if len(self.may) == 1:
            return _read(self.may[0], sound)
        # a second or so is too little to tell a language: go on with the one spoken before
        t = _read(self.last if self.last and len(sound) < 1.6 * RATE else "--", sound)
        if t and not fits(t, self.may):
            t = _read(self.last or self.may[0], sound)
        if done and t:
            w, latin = written(t), [x for x in self.may if x not in OWN]
            self.last = w if w in self.may else latin[0] if w == "latin" and len(latin) == 1 else ""
        return t

    def reset(self):
        self.sound, self.level, self.recent = array.array("f"), [], []

    def hear(self, raw):
        """New sound in, words out: (finished pieces, the piece still being said)."""
        new = array.array("h")
        new.frombytes(raw[:len(raw) // 2 * 2])
        if sys.byteorder == "big":
            new.byteswap()
        self.sound.extend(x / 32768 for x in new)
        while (len(self.level) + 1) * FRAME <= len(self.sound):
            i = len(self.level) * FRAME
            self.level.append((sum(x * x for x in self.sound[i:i + FRAME]) / FRAME) ** .5)
            self.recent = (self.recent + self.level[-1:])[-600:]
        low = sorted(self.recent)[len(self.recent) // 5] if self.recent else 0
        quiet = min(.02, max(.004, low * 2.5))
        talk = [i for i, x in enumerate(self.level) if x >= quiet]
        if not talk:
            self.cut(max(0, len(self.level) - 12))  # silence: only the last quarter second may be the start of a word
            return [], ""
        if talk[0] > 25:
            self.cut(talk[0] - 12)
            talk = [i - talk[0] + 12 for i in talk]
        if len(self.sound) < .4 * RATE:
            return [], ""
        n = len(self.level)
        if (n - talk[-1]) * FRAME / RATE > PAUSE:
            t = self.read(self.sound, True)
            self.cut(n)
            return ([t] if t else []), ""
        if n * FRAME / RATE > LONGEST:  # no pause for long: cut at the quietest moment of the last seconds
            k = min(range(n - 150, n - 10), key=self.level.__getitem__)
            t = self.read(self.sound[:k * FRAME], True)
            self.cut(k)
            return ([t] if t else []), ""
        return [], self.read(self.sound)

    def cut(self, k):
        self.sound, self.level = self.sound[k * FRAME:], self.level[k:]


_ear = None  # one teleprompter listens at a time; opening another one takes over


def known(lang):
    return list(dict.fromkeys(x for x in (x.strip()[:2].lower() for x in str(lang or "").split(",")[:5]) if x in LANGS))


def listen(lang):
    global _ear
    if not ready():
        raise ValueError("The speech engine is not on this computer yet")
    if not known(lang):
        raise ValueError("The speech engine does not know this language")
    with _use:
        _start()
        _ear = Ear(lang)
        return {"id": _ear.id}


def hear(i, raw, lang=""):
    with _use:
        if not _ear or _ear.id != i:
            raise ValueError("Another teleprompter is listening now")
        if lang:
            _ear.use(lang)  # the owner chose another language while speaking
        done, live = _ear.hear(raw)
        return {"done": done, "live": live}


def end(i):
    global _ear
    with _use:
        if _ear and _ear.id == i:
            _ear = None
