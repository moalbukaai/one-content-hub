# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of publishing: the texts and thumbnails for each platform, marking as posted, Autofill and signing in."""
import json
import os
import re
import time

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import FileResponse

import db
from api.common import get, num, posting, text
from content import images, posts, search
from content import library as lib
from db import PLATFORMS
from publishing import autofill

router = APIRouter()


FIELDS = ("title", "text", "hash", "pin", "tags")


@router.put("/api/videos/{vid}/copy")
def save_copy(vid: str, d: dict = Body()):
    get(vid)
    with db.tx():
        r = db.one("SELECT data FROM copy WHERE video=? AND piece=? AND platform=?", vid, str(d.get("piece")), str(d.get("platform")))
        if not r or not isinstance(d.get("data"), dict):
            raise HTTPException(404, "This text is not here any more")
        c = json.loads(r["data"])
        c.update({k: str(d["data"][k])[:6000] for k in FIELDS if k in d["data"]})
        db.run("UPDATE copy SET data=? WHERE video=? AND piece=? AND platform=?", json.dumps(c, ensure_ascii=False), vid, d["piece"], d["platform"])
        db.run("UPDATE videos SET copy_edited=1 WHERE id=?", vid)
        search.index(vid)
    return {"ok": True}


@router.put("/api/videos/{vid}/posts")
def save_post(vid: str, d: dict = Body()):
    """Records what the owner posted or scheduled. It does not post anything."""
    get(vid)
    url = text(d, "url", 500)
    if d.get("platform") not in PLATFORMS or d.get("status") not in ("posted", "scheduled", "none"):
        raise HTTPException(422, "Choose a platform")
    if url and not re.match(r"https://[\w.-]+/", url):
        raise HTTPException(422, "The link must start with https://")
    piece = text(d, "piece") or "Main"
    with db.tx():
        if d["status"] == "none":
            db.run("DELETE FROM posts WHERE video=? AND piece=? AND platform=?", vid, piece, d["platform"])
        else:
            db.run("INSERT OR REPLACE INTO posts VALUES(?,?,?,?,?,?)", vid, piece, d["platform"], d["status"], num(d, "at") or time.time(), url)
            m = re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", url)
            if d["platform"] == "youtube" and m:
                db.run("UPDATE yt SET video=? WHERE id=?", vid, m.group(1))
        db.touch(vid)
    return {"ok": True}


def cover_list(raw, everything):
    """Up to three thumbnails (A, B, C); empty places stay empty."""
    known = {x for f in everything for x in f["covers"]}
    if not isinstance(raw, list) or len(raw) > 3 or any(c and c not in known for c in raw):
        raise HTTPException(422, "One of these thumbnails is not here any more. Choose it again")
    return [c or "" for c in raw]


@router.get("/api/files")
def files():
    return lib.all_files()


@router.put("/api/videos/{vid}/covers")
def save_covers(vid: str, d: dict = Body()):
    """Remembers which thumbnails go in places A, B and C for one version on one platform."""
    get(vid)
    if not db.one("SELECT 1 FROM copy WHERE video=? AND piece=? AND platform=?", vid, str(d.get("piece")), str(d.get("platform"))):
        raise HTTPException(404, "This version is not here any more")
    covers = cover_list(d.get("covers"), lib.all_files())
    with db.tx():
        cur = json.loads(db.setting("covers:" + vid, "{}"))
        cur[f"{d['piece']}|{d['platform']}"] = covers
        db.set_setting("covers:" + vid, json.dumps(cur, ensure_ascii=False))
    return {"ok": True}


@router.post("/api/videos/{vid}/fill")
def fill(vid: str, d: dict = Body()):
    """Fills in the platform's upload page on this computer and stops there. The owner checks it and presses Post."""
    v = get(vid)
    piece, platform = str(d.get("piece") or ""), str(d.get("platform") or "")
    r = db.one("SELECT data FROM copy WHERE video=? AND piece=? AND platform=?", vid, piece, platform)
    if not r or platform not in autofill.FILL:
        raise HTTPException(404, "There is no text for this platform yet")
    if v["kind"] == "post":
        p = images.public(vid)
        if v["stage"] < 5:
            raise HTTPException(409, "Approve the post first")
        if not p["image"] and platform in posts.NEEDS_IMAGE:
            raise HTTPException(409, "Instagram and TikTok need an image")
        try:
            autofill.start(vid, piece, platform, json.loads(r["data"]), p["image"], [], post=True)
        except autofill.Stop as e:
            raise HTTPException(409, str(e))
        return {"ok": True}
    everything = lib.all_files()
    if d.get("file") not in {x for f in everything for x in f["videos"]}:
        raise HTTPException(422, "Choose the video first")
    covers = cover_list(d.get("covers"), everything)
    if platform == "youtube" and any(covers) and not covers[0]:  # else B or C would become the main thumbnail
        raise HTTPException(409, "Thumbnail A is empty. Choose one for A first")
    try:
        autofill.start(vid, piece, platform, json.loads(r["data"]), d["file"], [c for c in covers if c])
    except autofill.Stop as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@router.get("/api/post")
def post_state():
    return posting() or {}


@router.get("/api/post/picture")
def post_picture():
    if not os.path.isfile(autofill.picture()):
        raise HTTPException(404, "No picture yet")
    return FileResponse(autofill.picture())


@router.post("/api/post/{what}")
def post_control(what: str):
    """Stop, pause or continue an autofill, or confirm its account; or close its Chrome window."""
    if what == "close":
        return post_close()
    if what not in ("stop", "pause", "continue", "account"):
        raise HTTPException(404, "Unknown action")
    try:
        autofill.control(what)
    except autofill.Stop as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


def post_close():
    try:
        autofill.finish()
    except autofill.Stop as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@router.post("/api/login/{platform}")
def login(platform: str):
    if platform not in autofill.LOGIN:
        raise HTTPException(404, "Choose a platform")
    try:
        autofill.login(platform)
    except autofill.Stop as e:
        raise HTTPException(409, str(e))
    return {"ok": True}
