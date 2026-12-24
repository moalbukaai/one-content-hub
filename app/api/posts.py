# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of image and text posts: a new post, the talk about it, trends and its image. The rest is shared with the videos."""
import asyncio
import json
import re

from fastapi import APIRouter, Body, HTTPException, Request

import db
from agents import chat, commands
from api.common import add_job, free, get, receive_picture, text
from api.life import cards, create
from content import images, posts, trends

router = APIRouter()


@router.get("/api/posts")
def all_posts(limit: int = 10):
    n = db.one("SELECT COUNT(*) n FROM videos WHERE hidden=0 AND kind='post'")["n"]
    vs = db.rows("SELECT * FROM videos WHERE hidden=0 AND kind='post' ORDER BY created DESC LIMIT ?", max(1, min(limit, 200)))
    return {"total": n, "rows": [{**c, "image": posts.image(json.loads(v["post"]))} for c, v in zip(cards(vs), vs)],
            "trends": trends.trends(), "agent": db.app_setting("agent", "codex"), "can": images.can_picture(),
            "talk": {"messages": chat.messages(here()), "busy": here() in chat.busy, "last": db.setting("talked", "")}}


def here():
    return db.brand() + "#post"


@router.post("/api/posts")
def new_post(d: dict = Body()):
    return {"id": make_post(d)}


def make_post(d):
    brief = text(d, "text", 6000)
    if not brief:
        raise HTTPException(422, "Write an idea or topic first")
    p = posts.new(d)
    vid = create(re.sub(r"\s+", " ", brief)[:80], brief, post=p)
    add_job(vid, "post", agent=str(d.get("agent") or ""))
    return vid


chat.make = make_post


@router.post("/api/posts/talk")
def post_talk(d: dict = Body()):
    """One message in the conversation about a new post. The settings of the form travel with it."""
    s = {k: d[k] for k in ("platforms", "lang", "image", "source", "agent") if d.get(k)}
    posts.new(s)  # checks them now, not after a long talk
    agent = d.get("agent") if d.get("agent") in commands.AGENTS else db.app_setting("agent", "codex")
    chat.ask(here(), text(d, "text", 6000), agent, {"set": s})
    return {"ok": True}


@router.post("/api/posts/talk/{what}")
def post_talk_action(what: str):
    if what == "write":
        return {"id": chat.write(here())}
    if what not in ("stop", "clear"):
        raise HTTPException(404, "Unknown action")
    (chat.stop if what == "stop" else chat.clear)(here())
    return {"ok": True}


@router.post("/api/posts/trends")
def look_for_trends(d: dict = Body()):
    agent = d.get("agent") if d.get("agent") in commands.AGENTS else db.app_setting("agent", "codex")
    trends.find_trends(text(d, "text", 500), agent)
    return {"ok": True}


@router.post("/api/posts/trends/stop")
def stop_trends():
    trends.stop_trends()
    return {"ok": True}


def open_post(vid):
    v = get(vid)
    if v["kind"] != "post":
        raise HTTPException(404, "This post is not here any more")
    free(v)
    if v["stage"]:
        raise HTTPException(409, "Go back to editing first")
    return v


@router.put("/api/posts/{vid}/image")
def save_image(vid: str, d: dict = Body()):
    """The kind of image and what it is made from. Makes nothing yet."""
    with db.tx():
        p = posts.load(open_post(vid)["id"])
        new = {}
        if d.get("kind") in posts.KINDS:
            if d["kind"] == "none" and set(p["platforms"]) & set(posts.NEEDS_IMAGE):
                raise HTTPException(409, "Instagram and TikTok need an image")
            new.update(kind=d["kind"], error="")
        if "card" in d:
            new["card"] = posts.card(d["card"])
        if d.get("look") in ("brand", "reversed"):
            new["look"] = d["look"]
        if "picture" in d:
            new["picture"] = text(d, "picture", 2000)
        posts.keep(vid, **new)
    return {"ok": True}


@router.post("/api/posts/{vid}/image")
def make_image(vid: str):
    open_post(vid)
    images.start_image(vid)
    return {"ok": True}


@router.post("/api/posts/{vid}/image/stop")
def stop_image(vid: str):
    images.stop_image(get(vid)["id"])
    return {"ok": True}


@router.put("/api/posts/{vid}/picture")
async def upload_picture(vid: str, name: str, req: Request):
    await asyncio.to_thread(open_post, vid)
    await receive_picture(name, req, lambda part: images.own(vid, part))
    return {"ok": True}
