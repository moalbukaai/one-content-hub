# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The life of a video or post outside any one route: starting one, what comes next, and the cards that lists show."""
import json
import os
import re
import time
import unicodedata

import db

from content import library as lib
from db import PLATFORMS


def next_step(v, j):
    if v["status"] == "process" and j:
        what = {"script": "Writing the script", "preview": "Editing the first 30 seconds", "full": "Rendering the full video",
                "package": "Making captions and covers", "post": "Writing the post"}[j["kind"]]
        if j.get("paused"):
            return "Paused: you are editing"
        return what if j["status"] == "running" else what + " (waiting its turn)"
    if j and j["status"] == "failed" and not (j.get("grp") and v["script_v"]):  # one of two is enough
        return "Stopped: needs your attention"
    if v["idea"]:
        return "Start the script"
    if v["kind"] == "post":
        return "Review and post" if v["stage"] >= 5 else "Check the post"
    if v["stage"] == 1 and lib.recordings(v):
        return "Start editing"
    return ["Check the script", "Upload your recording", "Check the first 30 seconds", "Check the full video",
            "Approve captions and covers", "Review and post"][v["stage"]]


def cards(vs):
    ids = [v["id"] for v in vs]
    if not ids:
        return []
    q = ",".join("?" * len(ids))
    jobs = {j["video"]: j for j in db.rows(f"SELECT * FROM jobs WHERE id IN (SELECT MAX(id) FROM jobs WHERE video IN ({q}) GROUP BY video)", *ids)}
    jobs.update({j["video"]: j for j in db.rows(f"SELECT * FROM jobs WHERE video IN ({q}) AND status IN ('queued','running') ORDER BY status", *ids)})
    on = {}
    late, now = set(), time.time()  # scheduled for a time that has passed
    for p in db.rows(f"SELECT video, platform, status, at FROM posts WHERE video IN ({q})", *ids):
        on.setdefault(p["video"], set()).add(p["platform"])
        if p["status"] == "scheduled" and p["at"] < now:
            late.add(p["video"])
    return [{"id": v["id"], "title": v["title"], "kind": v["kind"], "status": v["status"], "wide": v["wide"], "at": v["sort_at"], "late": v["id"] in late and v["status"] == "scheduled",
             "next": next_step(v, jobs.get(v["id"])), "platforms": sorted(on.get(v["id"], ()), key=PLATFORMS.index)} for v in vs]


def new_slug(title, plain="video"):
    nums = [int(r["id"][:3]) for r in db.rows("SELECT id FROM videos WHERE id GLOB '[0-9][0-9][0-9]-*'")]
    for base in ("content", "output"):
        d = os.path.join(db.root(), base)
        nums += [int(s[:3]) for s in (os.listdir(d) if os.path.isdir(d) else []) if lib.SLUG.match(s)]
    s = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40].strip("-")
    return f"{max(nums, default=0) + 1:03d}-{s or plain}"


def create(title, note="", idea=0, due=None, wide=None, skip=0, post=None):
    with db.tx():
        vid = f"plan-{time.time_ns()}" if idea else new_slug(title, "post" if post else "video")
        if not idea:
            os.makedirs(os.path.join(db.root(), "content", vid, "dashboard"))
        now = time.time()
        db.run("INSERT INTO videos(id,title,note,idea,due,wide,shape_set,skip_script,stage,created,updated,kind,post) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               vid, title, note, idea, due, int(bool(wide)), int(wide is not None), skip, skip, now, now,
               "post" if post else "video", json.dumps(post, ensure_ascii=False) if post else "")
        db.touch(vid)
    return vid
