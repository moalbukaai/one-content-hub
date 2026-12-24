# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Storage. Every brand is one folder in brands/ with its own SQLite file, so brands never mix and a folder can be moved or backed up.

The brand in use is a context variable: `with db.use("my-brand"):` points every query and path below at that brand.
With no brand in use, queries go to the app's own small database (settings and the set-up chat).
"""
import contextvars
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager

from system import processes

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(HERE)
HOME = os.environ.get("HUB_HOME") or HUB  # where brands/ and data/ live
BRANDS = os.path.join(HOME, "brands")
PLATFORMS = ("youtube", "tiktok", "instagram", "facebook", "linkedin")
APP = """
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, target TEXT NOT NULL, role TEXT NOT NULL, text TEXT NOT NULL,
  data TEXT NOT NULL DEFAULT '', created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS m_target ON messages(target, id);
"""
SCHEMA = """
CREATE TABLE IF NOT EXISTS videos(
  id TEXT PRIMARY KEY, title TEXT NOT NULL, stage INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'pending', idea INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0,
  wide INTEGER NOT NULL DEFAULT 0, shape_set INTEGER NOT NULL DEFAULT 0, duration REAL, due REAL, note TEXT NOT NULL DEFAULT '',
  skip_script INTEGER NOT NULL DEFAULT 0, imported INTEGER NOT NULL DEFAULT 0, copy_edited INTEGER NOT NULL DEFAULT 0,
  recording TEXT, recordings TEXT NOT NULL DEFAULT '', edit_note TEXT NOT NULL DEFAULT '',
  script_v INTEGER NOT NULL DEFAULT 0, preview_v INTEGER NOT NULL DEFAULT 0,
  full_v INTEGER NOT NULL DEFAULT 0, pack_v INTEGER NOT NULL DEFAULT 0, sort_at REAL, search TEXT NOT NULL DEFAULT '',
  spoken TEXT NOT NULL DEFAULT '', spoken_mtime REAL NOT NULL DEFAULT 0,
  kind TEXT NOT NULL DEFAULT 'video', post TEXT NOT NULL DEFAULT '',
  created REAL NOT NULL, updated REAL NOT NULL);
CREATE INDEX IF NOT EXISTS v_status ON videos(hidden, status, sort_at);
CREATE INDEX IF NOT EXISTS v_sort ON videos(hidden, sort_at);
CREATE TABLE IF NOT EXISTS scripts(video TEXT NOT NULL, v INTEGER NOT NULL, lines TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(video, v));
CREATE TABLE IF NOT EXISTS copy(video TEXT NOT NULL, piece TEXT NOT NULL, platform TEXT NOT NULL, ord INTEGER NOT NULL DEFAULT 0,
  data TEXT NOT NULL, PRIMARY KEY(video, piece, platform));
CREATE TABLE IF NOT EXISTS posts(video TEXT NOT NULL, piece TEXT NOT NULL, platform TEXT NOT NULL, status TEXT NOT NULL,
  at REAL NOT NULL, url TEXT NOT NULL DEFAULT '', PRIMARY KEY(video, piece, platform));
CREATE INDEX IF NOT EXISTS p_at ON posts(at);
CREATE INDEX IF NOT EXISTS p_platform ON posts(platform, status, at);
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, video TEXT NOT NULL, kind TEXT NOT NULL, agent TEXT NOT NULL,
  status TEXT NOT NULL, request TEXT NOT NULL DEFAULT '', v INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
  created REAL NOT NULL, started REAL, finished REAL, paused INTEGER NOT NULL DEFAULT 0, grp INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS j_status ON jobs(status, id);
CREATE INDEX IF NOT EXISTS j_video ON jobs(video, id);
CREATE TABLE IF NOT EXISTS talk(id INTEGER PRIMARY KEY AUTOINCREMENT, job INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, kind TEXT NOT NULL,
  text TEXT NOT NULL, reply TEXT NOT NULL DEFAULT '', state TEXT NOT NULL, created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS t_job ON talk(job, id);
CREATE TABLE IF NOT EXISTS yt(id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL, at REAL NOT NULL, views INTEGER NOT NULL, video TEXT);
CREATE TABLE IF NOT EXISTS terms(term TEXT NOT NULL, video TEXT NOT NULL, PRIMARY KEY(term, video)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS t_video ON terms(video);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docs(path TEXT NOT NULL, v INTEGER NOT NULL, text TEXT NOT NULL, who TEXT NOT NULL, created REAL NOT NULL, PRIMARY KEY(path, v));
"""
# columns added after the first version: put into the files of brands that already exist
ADDED = {"kind": "TEXT NOT NULL DEFAULT 'video'", "post": "TEXT NOT NULL DEFAULT ''"}  # kind: video or post (see content/posts.py)
_brand = contextvars.ContextVar("brand", default="")
_lock = threading.RLock()
_cons = {}
indexer = None  # writes a video's search words: content/search.py puts its own here


class NoBrand(LookupError):
    pass


def brand():
    return _brand.get()


@contextmanager
def use(b):
    t = _brand.set(b)
    try:
        yield
    finally:
        _brand.reset(t)


def pick(b):
    """For one request: the web server gives each its own context, so nothing needs resetting."""
    _brand.set(b)


def thread(fn, *a, name=None):
    """A background thread that stays on the brand in use now."""
    return threading.Thread(target=contextvars.copy_context().run, args=(fn, *a), daemon=True, name=name)


def exists(b):
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", b or "")) and os.path.isfile(os.path.join(BRANDS, b, "brand.json"))


def brands():
    return sorted(b for b in (os.listdir(BRANDS) if os.path.isdir(BRANDS) else []) if exists(b))


def root():
    b = _brand.get()
    if not b:
        raise NoBrand("Choose a brand first")
    return os.path.join(BRANDS, b)


def data():
    """The app's own files: inside the brand's folder, or in data/ when no brand is in use."""
    return os.path.join(root(), ".hub") if _brand.get() else os.path.join(HOME, "data")


def meta(b=None):
    try:
        with processes.retry(lambda: open(os.path.join(BRANDS, b or brand(), "brand.json"), encoding="utf-8")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def con():
    b = _brand.get()
    with _lock:
        if b not in _cons:
            if b and not exists(b):
                raise NoBrand("This brand is not here any more")
            os.makedirs(os.path.join(data(), "logs"), exist_ok=True)
            c = sqlite3.connect(os.path.join(data(), "studio.db" if b else "hub.db"), check_same_thread=False, isolation_level=None)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript(SCHEMA if b else APP)
            if b:
                have = {r["name"] for r in c.execute("PRAGMA table_info(videos)")}
                for k, what in ADDED.items():
                    if k not in have:
                        c.execute(f"ALTER TABLE videos ADD COLUMN {k} {what}")
            _cons[b] = c
        return _cons[b]


@contextmanager
def tx():
    """One writer at a time; everything inside commits together or not at all."""
    with _lock:
        c = con()
        if c.in_transaction:
            yield c
            return
        c.execute("BEGIN IMMEDIATE")
        try:
            yield c
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise


def rows(sql, *a):
    with _lock:
        return [dict(r) for r in con().execute(sql, a).fetchall()]


def one(sql, *a):
    r = rows(sql, *a)
    return r[0] if r else None


def run(sql, *a):
    with tx() as c:
        return c.execute(sql, a)


def setting(k, default=""):
    r = one("SELECT v FROM settings WHERE k=?", k)
    return r["v"] if r else default


def set_setting(k, v):
    run("INSERT INTO settings VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", k, str(v))


def app_setting(k, default=""):
    with use(""):
        return setting(k, default)


def set_app_setting(k, v):
    with use(""):
        set_setting(k, v)


def norm(s):
    """Search text: lower case; for Arabic no diacritics and one form of alef, ta marbuta and alef maqsura."""
    s = re.sub(r"[\u064B-\u0652\u0640]", "", (s or "").lower())
    return re.sub(r"\s+", " ", re.sub("[أإآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")).strip()


def touch(video):
    """Recompute the status, sort date and search words that the lists are indexed on."""
    with tx():
        v = one("SELECT * FROM videos WHERE id=?", video)
        if not v:
            return
        posts = rows("SELECT status, at FROM posts WHERE video=?", video)
        busy = one("SELECT 1 FROM jobs WHERE video=? AND status IN ('queued','running')", video)
        if busy:
            st = "process"
        elif v["idea"]:
            st = "planned"
        elif any(p["status"] == "scheduled" for p in posts):
            st = "scheduled"
        elif posts:
            st = "posted"
        else:
            st = "ready" if v["stage"] >= 5 else "pending"
        at = min((p["at"] for p in posts), default=v["due"])
        run("UPDATE videos SET status=?, sort_at=?, updated=? WHERE id=?", st, at, time.time(), video)
        indexer(video)
