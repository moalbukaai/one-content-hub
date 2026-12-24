# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the dashboard: counts and search, the calendar, the plan and the work that is going on now."""
import time

from fastapi import APIRouter

import db
from agents import queue
from api.common import SHAPE
from api.life import cards
from content import search
from db import PLATFORMS

router = APIRouter()


# recorded posts, plus YouTube uploads from the channel feed that are not recorded one by one (clips, re-uploads)
POSTS = """SELECT video, platform, status, at FROM posts
UNION ALL SELECT video, 'youtube', 'posted', at FROM yt WHERE url NOT IN (SELECT url FROM posts)"""


def where(q="", platform="", shape="", date="", lo=None, hi=None, plo=None, phi=None):
    w, a = ["hidden=0"], []
    if q.strip():
        s, b, _ = search.where(q)
        w += s or ["0"]
        a += b
    if shape == "post":
        w.append("kind='post'")
    if shape in SHAPE:
        w.append("kind='video' AND wide=?")
        a.append(int(SHAPE[shape]))
    if date == "none":
        w.append("sort_at IS NULL")
    elif lo is not None and hi is not None:
        w.append("sort_at>=? AND sort_at<?")
        a += [lo, hi]
    if platform in PLATFORMS or (plo is not None and phi is not None):
        c, b = ["p.video=videos.id"], []
        if platform in PLATFORMS:
            c.append("p.platform=?")
            b.append(platform)
        if plo is not None and phi is not None:
            c.append("p.at>=? AND p.at<?")
            b += [plo, phi]
        w.append(f"EXISTS(SELECT 1 FROM ({POSTS}) p WHERE {' AND '.join(c)})")
        a += b
    return " AND ".join(w), a


ORDER = """CASE status WHEN 'process' THEN 0 WHEN 'pending' THEN 1 WHEN 'ready' THEN 2 WHEN 'scheduled' THEN 3 WHEN 'planned' THEN 4 ELSE 5 END,
CASE WHEN status='posted' THEN -sort_at WHEN status='ready' THEN -created ELSE COALESCE(sort_at,9e15) END, id DESC"""


@router.get("/api/home")
def home(q: str = "", platform: str = "", shape: str = "", date: str = "", status: str = "", limit: int = 5,
         lo: float | None = None, hi: float | None = None, plo: float | None = None, phi: float | None = None,
         since: float = 0, until: float = 0):
    w, a = where(q, platform, shape, date, lo, hi, plo, phi)
    counts = {r["status"]: r["n"] for r in db.rows(f"SELECT status, COUNT(*) n FROM videos WHERE {w} GROUP BY status", *a)}
    w2, a2 = (w + " AND status=?", a + [status]) if status else (w, a)
    vs = db.rows(f"SELECT * FROM videos WHERE {w2} ORDER BY {ORDER} LIMIT ?", *a2, max(1, min(limit, 200)))
    rows = cards(vs)
    if q.strip():
        used, terms = search.where(q)[2], search.known()
        for r in rows:
            r["found"] = search.found(r["id"], used, terms)
    return {"counts": counts, "total": counts.get(status, 0) if status else sum(counts.values()), "rows": rows,
            "bars": db.rows(f"SELECT at, status, platform FROM ({POSTS}) WHERE at>=? AND at<?", since, until),
            "yt": db.rows("SELECT title, url, at, views, video FROM yt ORDER BY at DESC LIMIT 6"),
            "yt_synced": float(db.setting("youtube_synced", "0"))}


@router.get("/api/calendar")
def calendar(since: float, until: float, q: str = "", platform: str = "", shape: str = "", status: str = ""):
    w, a = where(q, platform, shape)
    if status:  # the video's status, as in the list
        w, a = w + " AND videos.status=?", a + [status]
    out = [{**e, "s": "planned", "platforms": []} for e in db.rows(
        f"SELECT id, title, due at FROM videos WHERE {w} AND due>=? AND due<? AND NOT EXISTS(SELECT 1 FROM posts WHERE video=videos.id)", *a, since, until)]
    extra, b = (" AND x.platform=?", [platform]) if platform in PLATFORMS else ("", [])
    group = {}
    for p in db.rows(f"SELECT x.video, x.platform, x.status, x.at, videos.title FROM ({POSTS}) x JOIN videos ON videos.id=x.video "
                     f"WHERE {w} AND x.at>=? AND x.at<?{extra} ORDER BY x.at", *a, since, until, *b):
        g = group.setdefault((p["video"], p["status"], int(p["at"] // 3600)),
                             {"id": p["video"], "title": p["title"], "at": p["at"], "s": p["status"], "platforms": []})
        if p["platform"] not in g["platforms"]:
            g["platforms"].append(p["platform"])
    return out + list(group.values())


@router.get("/api/plan")
def plan(limit: int = 10):
    n = db.one("SELECT COUNT(*) n FROM videos WHERE hidden=0 AND status='planned'")["n"]
    return {"total": n, "agent": db.app_setting("agent", "codex"), "rows": db.rows("SELECT id,title,due,note,wide FROM videos WHERE hidden=0 AND status='planned' ORDER BY sort_at IS NULL, sort_at LIMIT ?",
                                        max(1, min(limit, 200)))}


@router.get("/api/now")
def now():
    """Everything that is working, in all brands, and what finished in the last half hour: for the strip that follows the owner."""
    out = []
    for b in db.brands():
        with db.use(b):
            for j in db.rows("""SELECT j.id, j.video, j.kind, j.status, j.request, j.created, j.started, j.finished, j.paused, v.title, v.stage, v.duration FROM jobs j JOIN videos v ON v.id=j.video
                    WHERE v.hidden=0 AND (j.status IN ('queued','running') OR (j.status IN ('done','failed') AND j.finished>?
                      AND j.id=(SELECT MAX(id) FROM jobs WHERE video=j.video))) ORDER BY j.id""", time.time() - 1800):
                j.update(brand=b, usual=queue.usual(j["kind"], j.pop("duration")) if j["status"] in ("queued", "running") else None)
                out.append(j)
    return {"now": time.time(), "jobs": out}
