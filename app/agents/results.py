# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The files a job makes: their names, what is prepared before a run, checking and saving what the agent made,
choosing between two scripts, and finding the composition of an edit."""
import json
import os
import re
import shutil
import time

import db
from agents import commands
from agents.prompts import SUGGEST
from content import images, posts
from content import library as lib
from db import PLATFORMS


def path(*a):
    return os.path.join(db.root(), *a)


def out_paths(v, kind, n):
    c = f"content/{v['id']}"
    return {"script": f"{c}/dashboard/script_v{n:03d}.json", "preview": f"{c}/previews/preview_v{n:03d}.mp4",
            "full": f"{c}/previews/full_v{n:03d}.mp4", "post": f"{c}/dashboard/post_v{n:03d}.json", "package": f"{c}/dashboard/package_v{n:03d}"}[kind]


def prepare(v, job):
    out = path(out_paths(v, job["kind"], job["v"]))
    os.makedirs(out if job["kind"] == "package" else os.path.dirname(out), exist_ok=True)
    if job["kind"] == "package" and v["pack_v"]:  # start from the version on screen, the owner's edits included
        old = path(out_paths(v, "package", v["pack_v"]))
        for c in "ABC":
            if os.path.exists(os.path.join(old, f"{c}.jpg")):
                shutil.copy2(os.path.join(old, f"{c}.jpg"), out)
        cur = {r["platform"]: json.loads(r["data"]) for r in db.rows("SELECT * FROM copy WHERE video=? AND piece='Main'", v["id"])}
        lib.write(os.path.join(out, "copy.json"), json.dumps(cur, ensure_ascii=False, indent=1))


def check(v, job):
    """Read what the agent produced. Raises ValueError with a message the owner can act on."""
    out = path(out_paths(v, job["kind"], job["v"]))
    k, n, vid = job["kind"], job["v"], v["id"]
    if k == "post":
        return finish_post(v, job, out)
    if k == "script":
        try:
            d = json.loads(lib.read(out))
            lines = [str(x).strip() for x in d["lines"] if str(x).strip()]
            notes = str(d.get("notes") or "")
        except (ValueError, KeyError, TypeError, AttributeError):
            lines = []
        if not lines:
            raise ValueError("The agent finished without writing a usable script")
        title = str(d.get("title") or "").strip()[:200]
        with db.tx():
            # one of two keeps the number of its file, whichever agent finishes first
            n2 = n if job["grp"] else max(n, v["script_v"] + 1)
            db.run("INSERT OR REPLACE INTO scripts VALUES(?,?,?,?)", vid, n2, json.dumps(lines, ensure_ascii=False), time.time())
            db.run("UPDATE videos SET script_v=MAX(script_v,?), idea=0 WHERE id=?", n2, vid)
            db.set_setting(f"writer:{vid}:{n2}", job["agent"])
            if job["grp"]:
                parts = [d.get("hook"), d.get("ending")]
                if all(type(x) is int and x >= 0 for x in parts) and sum(parts) <= len(lines):
                    db.set_setting(f"parts:{vid}:{n2}", json.dumps(parts))
                db.set_setting(f"vtitle:{vid}:{n2}", title)
            if title:
                db.run("UPDATE videos SET title=? WHERE id=? AND title=?", title, vid, SUGGEST)
        return notes
    if k in ("preview", "full"):
        info = lib.probe(out)
        if not info or not info[1]:
            raise ValueError("The agent finished without a playable video")
        if k == "full" and v["duration"] and info[0] < min(35, v["duration"] * .4):
            raise ValueError("The full video came out much shorter than the recording")
        if k == "preview":
            db.run("UPDATE videos SET preview_v=?, stage=MAX(stage,2) WHERE id=?", n, vid)
        else:
            db.run("UPDATE videos SET full_v=?, stage=MAX(stage,3), duration=? WHERE id=?", n, info[0], vid)
        return ""
    try:
        d = json.loads(lib.read(os.path.join(out, "copy.json")))
        data = {p: {f: str(d[p].get(f) or "") for f in ("title", "text", "hash", "pin", "tags")} for p in PLATFORMS}
    except (ValueError, KeyError, TypeError, AttributeError):
        data = {}
    if not data or not all(c["text"] for c in data.values()):
        raise ValueError("The agent finished without texts for all platforms")
    covers = [os.path.join(out, f"{c}.jpg") for c in "ABC"]
    if not all(os.path.exists(c) and os.path.getsize(c) > 1000 for c in covers):
        raise ValueError("The agent finished without three covers")
    with db.tx():
        for p, c in data.items():
            db.run("INSERT OR REPLACE INTO copy VALUES(?,'Main',?,0,?)", vid, p, json.dumps(c, ensure_ascii=False))
        db.run("UPDATE videos SET pack_v=?, stage=MAX(stage,4) WHERE id=?", n, vid)
    return ""


def finish_post(v, job, out):
    """Reads what the agent wrote, then makes the image."""
    vid = v["id"]
    try:
        d = json.loads(lib.read(out))
        got = {k: {f: str(c.get(f) or "").strip()[:6000] for f in ("text", "hash", "pin")} for k, c in d["texts"].items() if k in posts.PLATFORMS and isinstance(c, dict)}
    except (ValueError, KeyError, TypeError, AttributeError):
        d, got = {}, {}
    p = posts.load(vid)
    before = p["picture"]
    got = {k: c for k, c in got.items() if c["text"] and (k in p["platforms"] or job["request"])}
    if not set(p["platforms"]) <= set(got):
        raise ValueError("The agent finished without texts for all platforms")
    c, pic = posts.card(d.get("card")), str(d.get("picture") or "").strip()[:2000]
    with db.tx():
        for k, x in got.items():
            db.run("INSERT OR REPLACE INTO copy VALUES(?,'Main',?,0,?)", vid, k, json.dumps({"title": "", "tags": "", **x}, ensure_ascii=False))
        title = str(d.get("title") or "").strip()[:200]
        db.run("UPDATE videos SET pack_v=?, title=? WHERE id=?", job["v"], title if title and not v["pack_v"] else v["title"], vid)
        p = posts.keep(vid, platforms=[k for k in posts.PLATFORMS if k in got], card=c if c["title"] else p["card"], picture=pic or p["picture"])
    # a picture costs money: only for a description the agent has just changed, or when there is no picture yet
    wanted = p["kind"] == "design" or p["kind"] == "ai" and images.can_picture() and (not posts.image(p) or p["picture"] != before)
    if wanted and p["made"].get(p["kind"]) != posts.recipe(p):
        images.start_image(vid)
    return ""


def compare(v):
    """The two scripts of the last request to two agents while the owner has not chosen one, else None."""
    g = db.one("SELECT MAX(grp) g FROM jobs WHERE video=? AND kind='script' AND grp>0", v["id"])["g"]
    if not g or v["stage"]:
        return None
    jobs = {j["agent"]: j for j in db.rows("SELECT * FROM jobs WHERE grp=? ORDER BY id", g)}  # the last try of each agent
    if any(j["status"] in ("queued", "running") for j in jobs.values()):
        return None
    out = []
    for a in commands.AGENTS:
        j = jobs.get(a)
        if not j:
            continue
        s = db.one("SELECT lines FROM scripts WHERE video=? AND v=?", v["id"], j["v"]) if j["status"] == "done" else None
        out.append({"job": j["id"], "v": j["v"], "agent": commands.AGENTS[a], "lines": json.loads(s["lines"]) if s else [],
                    "parts": json.loads(db.setting(f"parts:{v['id']}:{j['v']}", "null")),
                    "title": db.setting(f"vtitle:{v['id']}:{j['v']}") if db.setting("suggest:" + v["id"]) else "",
                    "note": j["note"] if s else "", "error": "" if s else j["error"] or "Stopped"})
    return out if any(x["v"] == v["script_v"] and x["lines"] for x in out) else None


def use(vid, n):
    """The chosen script becomes a new version to edit and approve. Both originals stay as they are."""
    with db.tx():
        v = db.one("SELECT * FROM videos WHERE id=?", vid)
        x = next((x for x in compare(v) or [] if x["v"] == n and x["lines"]), None)
        if not x:
            raise ValueError("There is nothing to choose here any more")
        new = max(v["script_v"], db.one("SELECT MAX(v) m FROM jobs WHERE video=? AND kind='script'", vid)["m"]) + 1
        db.run("INSERT INTO scripts VALUES(?,?,?,?)", vid, new, json.dumps(x["lines"], ensure_ascii=False), time.time())
        db.run("UPDATE videos SET script_v=? WHERE id=?", new, vid)
        db.set_setting(f"writer:{vid}:{new}", db.setting(f"writer:{vid}:{n}"))
        if x["title"]:
            db.run("UPDATE videos SET title=? WHERE id=?", x["title"], vid)
        db.touch(vid)


def composition(video, preview=False):
    """The composition of this video: what the editing agent wrote down, else one found by the video's number. Can be empty."""
    try:
        with open(path("content", video, "dashboard", "composition.txt"), encoding="utf-8-sig") as f:
            c = f.read(200).strip()
    except (OSError, ValueError):
        c = ""
    return c if re.fullmatch(r"[A-Za-z0-9-]{1,80}", c) else find_composition(video, preview)


def find_composition(video, preview):
    """An id in remotion/src holding the video's number (020: Sai020, Sai020-Preview). Covers and thumbnails do not count."""
    num, found = re.match(r"\d{3}", video), []
    if not num:
        return ""
    for folder, _, files in os.walk(path("remotion", "src")):
        for name in files:
            if not name.endswith((".js", ".jsx", ".ts", ".tsx")):
                continue
            full = os.path.join(folder, name)
            try:
                with open(full, encoding="utf-8") as f:
                    code, changed = f.read(), os.path.getmtime(full)
            except (OSError, ValueError):
                continue
            for c in re.findall(r"""<Composition\b[\s\S]{0,300}?\bid=\{?["']([A-Za-z0-9-]{1,80})["']""", code):
                if re.search(rf"(?<!\d){num[0]}(?!\d)", c) and not re.search("cover|thumb|carousel", c, re.I):
                    # the right kind first, then the newest file, then the base id (the shortest)
                    found.append((c.endswith("-Preview") == preview, changed, -len(c), c))
    return max(found)[3] if found else ""
