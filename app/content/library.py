# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Reads a brand's files: finished videos, subtitles, the content plan, and YouTube's public feed."""
import datetime as dt
import difflib
import hashlib
import json
import math
import os
import re
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET

import db
from content import search
from system import processes

VIDEO, IMAGE = (".mp4", ".mov", ".webm", ".mkv", ".m4v"), (".jpg", ".jpeg", ".png", ".webp")
AUDIO = (".wav", ".mp3", ".m4a", ".aac", ".ogg")
SLUG = re.compile(r"^\d{3}-[\w.-]+$")


def read(p):
    try:
        with processes.retry(lambda: open(p, encoding="utf-8-sig")) as f:  # Windows: not while the file is being replaced
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    processes.retry(os.replace, p + ".tmp", p)


def rel(p):
    return os.path.relpath(p, db.root()).replace(os.sep, "/")


def listing(d, exts):
    if not os.path.isdir(d):
        return []
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(exts) and not f.startswith(".")]


def probe(p):
    """(seconds, width, height) or None when the file is not a playable video or audio file."""
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                            "-of", "json", p], capture_output=True, text=True, timeout=60, **processes.TEXT)
        d = json.loads(o.stdout)
        s = next((x for x in d.get("streams", []) if x.get("codec_type") == "video"), {})
        sec = float(d["format"]["duration"])
        return (sec, s.get("width") or 0, s.get("height") or 0) if sec > 0 else None
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None


def scan_subs():
    """What is said in each finished video, from its subtitles, so it can be searched."""
    for v in db.rows("SELECT id, spoken_mtime FROM videos WHERE idea=0"):
        subs = listing(os.path.join(db.root(), "output", v["id"], "captions"), (".srt",)) or listing(os.path.join(db.root(), "content", v["id"], "subs"), (".srt",))
        mt = max([os.path.getmtime(p) for p in subs] or [0])
        if mt > v["spoken_mtime"]:
            # join short caption chunks into readable lines
            parts = [x.strip() for p in subs for x in read(p).splitlines() if x.strip() and "-->" not in x and not x.strip().isdigit()]
            spoken = "\n".join(" ".join(parts[i:i + 6]) for i in range(0, len(parts), 6))
            db.run("UPDATE videos SET spoken=?, spoken_mtime=? WHERE id=?", spoken, mt, v["id"])
            db.touch(v["id"])


def scan_plan(today=None):
    """Ideas from the table | Date | Idea | Notes | in CONTENT_PLAN.md. Each idea is added once; dates changed in the app are kept."""
    today, now = today or dt.date.today(), time.time()
    for line in read(os.path.join(db.root(), "CONTENT_PLAN.md")).splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(c) < 2 or not c[1] or not re.fullmatch(r"(\d{4}-\d{2}-\d{2})?", c[0]) or re.fullmatch(r":?-+:?", c[1]):
            continue
        try:
            day = dt.date.fromisoformat(c[0]) if c[0] else None
        except ValueError:
            continue
        title = re.sub(r"[*`]", "", c[1])[:200]
        vid = "plan-" + hashlib.sha1(db.norm(title).encode()).hexdigest()[:12]
        if (day and day < today) or db.one("SELECT 1 FROM videos WHERE id=?", vid):
            continue
        due = dt.datetime.combine(day, dt.time(20)).timestamp() if day else None
        db.run("INSERT INTO videos(id,title,idea,due,note,created,updated) VALUES(?,?,1,?,?,?,?)", vid, title, due, " | ".join(x for x in c[2:] if x), now, now)
        db.touch(vid)


def scan():
    scan_subs()
    scan_plan()


def videos_in(out):
    """Finished videos: in output/<slug>/video/."""
    return listing(os.path.join(out, "video"), VIDEO)


def files_of(slug):
    out, con = os.path.join(db.root(), "output", slug), os.path.join(db.root(), "content", slug)
    vids = videos_in(out)
    covers = listing(os.path.join(out, "thumbnail"), IMAGE) or listing(out, IMAGE) or listing(os.path.join(con, "thumbnail"), IMAGE)
    subs = listing(os.path.join(out, "captions"), (".srt",)) or listing(out, (".srt",))
    return {"videos": [rel(p) for p in vids], "covers": [rel(p) for p in covers], "subs": [rel(p) for p in subs]}


LABELS = {"face": "Face camera", "screen": "Screen recording", "take": "Another take", "other": "Other"}


def recordings(v):
    """The files of the recording step, in upload order. A video from before has just the one."""
    if v["recordings"]:
        return json.loads(v["recordings"])
    p = v["recording"]
    if not p:
        return []
    full = os.path.join(db.root(), p)
    return [{"file": p, "name": os.path.basename(p), "label": "face", "sec": v["duration"] or 0,
             "size": os.path.getsize(full) if os.path.isfile(full) else 0}]


def alike(a, b):
    """0 to 1: close spelling, or most of the shorter title's words inside the longer one."""
    x, y = {w for w in a.split() if len(w) > 1}, {w for w in b.split() if len(w) > 1}
    small = min(len(x), len(y))
    return max(difflib.SequenceMatcher(None, a, b).ratio(), len(x & y) / small if small >= 4 else 0)


def by_words(title):
    """The video whose own script and captions hold most of this title's rarer words; None when it is not clear."""
    total = db.one("SELECT COUNT(*) n FROM videos WHERE idea=0 AND hidden=0 AND kind='video'")["n"] or 1
    score, full, terms = {}, 0, search.known()
    for w in set(search.words(re.sub(r"#\w+", "", title))):
        if len(w) < 2:
            continue
        fs = search.forms(w) | search.across(w, terms)
        vs = {r["video"] for r in db.rows(f"SELECT DISTINCT t.video FROM terms t JOIN videos v ON v.id=t.video WHERE v.idea=0 AND v.kind='video' AND t.term IN ({','.join('?' * len(fs))})", *fs)}
        weight = math.log(1 + total / (len(vs) or .5))
        full += weight
        for v in vs:
            score[v] = score.get(v, 0) + weight
    top = sorted(score.items(), key=lambda x: -x[1])[:2]
    if not top or top[0][1] / full < .55 or (len(top) > 1 and top[0][1] - top[1][1] < .12 * full):
        return None
    return top[0][0]


def all_files():
    """Every finished video and thumbnail in output/, by video, newest first."""
    out = []
    for v in db.rows("SELECT id, title FROM videos WHERE hidden=0 AND idea=0 ORDER BY id DESC"):
        f = files_of(v["id"])
        if f["videos"] or f["covers"]:
            out.append({"id": v["id"], "title": v["title"], "videos": f["videos"], "covers": f["covers"]})
    return out


# ---------- YouTube: the channel's public feed, no API key and no login
def sync_youtube():
    cid = db.setting("youtube_channel")
    if not re.fullmatch(r"UC[\w-]{22}", cid):
        return 0
    req = urllib.request.Request(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        tree = ET.fromstring(r.read())
    with db.tx():
        if db.setting("youtube_channel") != cid:  # the channel was changed while this was loading
            return 0
        return store_youtube(tree)


def set_channel(cid):
    """Another channel starts empty, so the numbers of two channels never mix. Recorded posts stay."""
    with db.tx():
        if db.setting("youtube_channel") == cid:
            return
        db.set_setting("youtube_channel", cid)
        db.run("DELETE FROM yt")
        db.set_setting("youtube_synced", "0")

    def load():
        try:
            sync_youtube()
        except Exception as e:  # tried again later in the background
            print("youtube:", repr(e)[:200], flush=True)
    if cid:
        db.thread(load, name="youtube").start()


def store_youtube(tree):
    ns = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}
    key = lambda s: re.sub(r"[^\w ]", "", db.norm(re.sub(r"#\w+", "", s)))
    titles = []
    for c in db.rows("SELECT video, piece, data FROM copy WHERE platform='youtube'"):
        titles.append((key(json.loads(c["data"]).get("title", "")), c["video"], c["piece"]))
    titles += [(key(v["title"]), v["id"], None) for v in db.rows("SELECT id, title FROM videos WHERE idea=0 AND kind='video'")]
    n = 0
    for e in tree.findall("a:entry", ns):
        vid, title = e.findtext("y:videoId", "", ns), e.findtext("a:title", "", ns)
        if not re.fullmatch(r"[\w-]{11}", vid):
            continue
        at = dt.datetime.fromisoformat(e.findtext("a:published", "", ns)).timestamp()
        st = e.find(".//m:statistics", ns)
        views = int(st.get("views", 0)) if st is not None else 0
        url = f"https://www.youtube.com/watch?v={vid}"
        k = key(title)
        best = max(((alike(k, t), v, p) for t, v, p in titles if t), default=(0, None, None), key=lambda x: x[0])
        # recorded as scheduled with its link: the feed shows it, so it is out now
        due = db.one("SELECT video FROM posts WHERE platform='youtube' AND status='scheduled' AND instr(url,?)>0", vid)
        if due:
            db.run("UPDATE posts SET status='posted', at=?, url=? WHERE platform='youtube' AND status='scheduled' AND instr(url,?)>0", at, url, vid)
            db.touch(due["video"])
        known = db.one("SELECT video FROM posts WHERE platform='youtube' AND url=?", url)  # recorded when it was posted
        video = known["video"] if known else best[1] if best[0] >= 0.74 else by_words(title)
        db.run("INSERT INTO yt VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET title=excluded.title, views=excluded.views, video=COALESCE(excluded.video, yt.video)",
               vid, title, url, at, views, video)
        if video:
            first = db.one("SELECT piece FROM copy WHERE video=? AND platform='youtube' ORDER BY ord", video)
            piece = (best[2] if best[1] == video else None) or (first["piece"] if first else "Main")
            if first:  # repair a post saved under a version this video does not have
                db.run("UPDATE OR IGNORE posts SET piece=? WHERE video=? AND platform='youtube' AND url=? AND piece NOT IN (SELECT piece FROM copy WHERE video=?)",
                       piece, video, url, video)
            if not known:
                # scheduled without a link: an upload from before that time is another one, so it does not count
                out = db.run("UPDATE posts SET status='posted', at=?, url=? WHERE video=? AND piece=? AND platform='youtube' AND status='scheduled' AND url='' AND ?>=at-86400",
                             at, url, video, piece, at).rowcount
                # a post recorded without its link gets it now; otherwise this is a new one
                done = db.run("UPDATE posts SET url=? WHERE video=? AND platform='youtube' AND status='posted' AND url='' AND ABS(at-?)<86400", url, video, at).rowcount
                if not done and not out:
                    db.run("INSERT OR IGNORE INTO posts VALUES(?,?,'youtube','posted',?,?)", video, piece, at, url)
            db.touch(video)
        n += 1
    db.set_setting("youtube_synced", time.time())
    return n
