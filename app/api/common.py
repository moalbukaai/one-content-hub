# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""What more than one area of routes needs: reading a request, finding a video that may be changed, giving work to an agent."""
import asyncio
import os
import time

from fastapi import HTTPException

import db
from agents import queue
from content import library as lib
from publishing import autofill
from system import processes


SHAPE = {"vertical": False, "wide": True}


def get(vid):
    v = db.one("SELECT * FROM videos WHERE id=? AND hidden=0", vid)
    if not v:
        raise HTTPException(404, "This video is not here any more")
    return v


def free(v):
    if v["status"] == "process":
        raise HTTPException(409, "The agent is working on this video. Wait for it or stop it first")


def add_job(vid, kind, request="", agent="", grp=0):
    try:
        return queue.enqueue(vid, kind, request, agent, grp)
    except ValueError as e:
        raise HTTPException(409, str(e))


def text(d, k, size=200, need=False):
    s = str(d.get(k) or "").strip()[:size]
    if need and not s:
        raise HTTPException(422, "Write a title first")
    return s


def num(d, k):
    try:
        return float(d[k]) if d.get(k) is not None else None
    except (TypeError, ValueError):
        raise HTTPException(422, "That date is not valid")


def recording_open(vid):
    """The video, when its recording files may still be changed."""
    v = get(vid)
    free(v)
    if v["stage"] != 1:
        raise HTTPException(409, "This video is not waiting for a recording")
    return v


def posting():
    s = {**autofill.state, "steps": [dict(x) for x in autofill.state.get("steps", [])]}
    return s if s.get("video") and s.get("brand") == db.brand() else None


async def receive_picture(name, req, use):
    """Saves an uploaded picture beside the app's own files, then hands it over."""
    ext = os.path.splitext(name)[1].lower()
    if ext not in lib.IMAGE:
        raise HTTPException(415, "Use a JPG, PNG or WebP picture")
    part, got = os.path.join(db.data(), f"picture-{time.time_ns()}{ext}"), 0
    try:
        with open(part, "wb") as f:
            async for chunk in req.stream():
                got += len(chunk)
                if got > 25_000_000:
                    raise HTTPException(413, "This picture is too big. Use one under 25 MB")
                await asyncio.to_thread(f.write, chunk)
        await asyncio.to_thread(use, part)
    finally:
        if os.path.exists(part):
            processes.retry(os.remove, part)
