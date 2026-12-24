# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Image and text posts: what a post is, its settings, its texts and the limits.

A post is a row in videos with kind='post', so it shares the calendar, search, jobs and records of the videos.
What only posts have is in its `post` column: {"platforms", "lang", "source", "kind", "images", "card", "look", "picture", "made", "error"}.
- kind: none, design (drawn by the app from the card's words), ai (a picture from Codex or an image service), own (uploaded)
- images: the latest file of each kind, so switching back and forth makes nothing twice
"""
import json
import re
import subprocess

import db

PLATFORMS = ("facebook", "linkedin", "instagram", "tiktok")
NEEDS_IMAGE = ("instagram", "tiktok")
KINDS = ("design", "ai", "own", "none")
LAYOUTS = ("quote", "tip", "list", "number")
EXAMPLE = {"layout": "tip", "title": "", "text": "", "items": []}


def load(vid):
    r = db.one("SELECT post FROM videos WHERE id=? AND kind='post'", vid)
    if not r:
        raise ValueError("This post is not here any more")
    return json.loads(r["post"])


def keep(vid, **new):
    """Changes only the given parts, so two changes at the same time do not undo each other."""
    with db.tx():
        p = {**load(vid), **new}
        db.run("UPDATE videos SET post=? WHERE id=?", json.dumps(p, ensure_ascii=False), vid)
    return p


def image(p):
    return p["images"].get(p["kind"], "") if p["kind"] != "none" else ""


def recipe(p):
    """What the image was made from. Different from post.made: the image is out of date."""
    return json.dumps([p["card"], p["look"]] if p["kind"] == "design" else [p["picture"]], ensure_ascii=False)


def stale(p):
    return p["kind"] in ("design", "ai") and bool(image(p)) and p["made"].get(p["kind"]) != recipe(p)


def new(d):
    """The checked settings of a new post."""
    ps = [k for k in PLATFORMS if k in (d.get("platforms") if isinstance(d.get("platforms"), list) else [])]
    kind = d.get("image") if d.get("image") in KINDS else "design"
    if not ps:
        raise ValueError("Choose at least one platform")
    if kind == "none" and set(ps) & set(NEEDS_IMAGE):
        raise ValueError("Instagram and TikTok need an image. Choose one, or leave these two out")
    lang = str(d.get("lang") or "")
    s = d.get("source") if isinstance(d.get("source"), dict) else {}
    return {"platforms": ps, "lang": lang if re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", lang) else db.meta().get("language", "en"),
            "source": {"name": str(s.get("name") or "")[:120], "url": s["url"]} if web(s.get("url")) else {},
            "kind": kind, "images": {}, "card": dict(EXAMPLE), "look": "brand", "picture": "", "made": {}, "error": ""}


def web(u):
    """A normal https address, safe to show as a link."""
    return isinstance(u, str) and len(u) < 1000 and bool(re.match(r"https://[\w.-]+\.\w+(/|$|\?)", u)) and not re.search(r"[\s\"<>]", u)


def card(d):
    d = d if isinstance(d, dict) else {}
    items = d.get("items") if isinstance(d.get("items"), list) else []
    return {"layout": d.get("layout") if d.get("layout") in LAYOUTS else "tip", "title": str(d.get("title") or "").strip()[:300],
            "text": str(d.get("text") or "").strip()[:500], "items": [str(x).strip()[:160] for x in items if str(x).strip()][:6]}


def texts(vid):
    return {r["platform"]: {k: x for k, x in json.loads(r["data"]).items() if k in ("text", "hash", "pin")}
            for r in db.rows("SELECT platform, data FROM copy WHERE video=? AND piece='Main'", vid)}


def size(p):
    """(width, height) of a picture, or None."""
    try:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", p], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        w, h = o.stdout.strip().splitlines()[0].split("x")[:2]
        return (int(w), int(h)) if int(w) and int(h) else None
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None
