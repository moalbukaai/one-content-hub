# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the recording step: uploading the owner's files, naming and removing them, and starting the edit."""
import asyncio
import json
import os
import re
import shutil
import time

from fastapi import APIRouter, Body, HTTPException, Request

import db

from api.common import add_job, recording_open
from content import library as lib
from system import processes

router = APIRouter()


def keep_recordings(v, items):
    main = next((r for r in items if r["label"] == "face"), items[0] if items else None)
    longest = max((r["sec"] for r in items), default=None)
    wide = v["wide"] if v["shape_set"] or not items else int(longest > 180)  # over 3 minutes: wide
    db.run("UPDATE videos SET recordings=?, recording=?, duration=?, wide=? WHERE id=?",
           json.dumps(items, ensure_ascii=False), main and main["file"], longest, wide, v["id"])
    db.touch(v["id"])


@router.put("/api/videos/{vid}/recording")
async def upload(vid: str, name: str, req: Request):
    """Adds one file to the recording step. Editing starts only when the owner says so."""
    await asyncio.to_thread(recording_open, vid)
    ext = os.path.splitext(name)[1].lower()
    if ext not in lib.VIDEO + lib.AUDIO:
        raise HTTPException(415, "Use a video (MP4, MOV, MKV, WebM) or a voice file (WAV, MP3, M4A)")
    size = int(req.headers.get("content-length") or 0)
    if size and shutil.disk_usage(db.root()).free < size + 5 * 2**30:
        raise HTTPException(507, "Not enough free space on this computer for this file")
    folder = os.path.join(db.root(), "input")
    os.makedirs(folder, exist_ok=True)
    part = os.path.join(folder, f".{vid}-{time.time_ns()}.part{ext}")
    got = 0

    def finish():
        info = lib.probe(part)
        if not info:
            raise HTTPException(415, "This file could not be read as a video or voice recording")
        with db.tx():
            cur = recording_open(vid)
            n, dst = 1, os.path.join(folder, vid + ext)
            while os.path.exists(dst):  # an earlier recording is never replaced
                n += 1
                dst = os.path.join(folder, f"{vid}_{n}{ext}")
            processes.retry(os.rename, part, dst)
            items = lib.recordings(cur)
            label = ("screen" if re.search("screen|شاشة", name, re.I) else
                     "face" if ext in lib.VIDEO and info[1] and not any(r["label"] == "face" for r in items) else "other")
            items.append({"file": lib.rel(dst), "name": os.path.basename(name)[:200], "label": label, "sec": info[0], "size": got})
            keep_recordings(cur, items)

    try:
        with open(part, "wb") as f:
            async for chunk in req.stream():
                await asyncio.to_thread(f.write, chunk)
                got += len(chunk)
        if not got or (size and got != size):
            raise HTTPException(400, "The upload was cut off. Try again")
        await asyncio.to_thread(finish)
    finally:
        if os.path.exists(part):
            processes.retry(os.remove, part)
    return {"ok": True}


@router.patch("/api/videos/{vid}/recording")
def label_recording(vid: str, d: dict = Body()):
    with db.tx():
        v = recording_open(vid)
        items = lib.recordings(v)
        r = next((r for r in items if r["file"] == d.get("file")), None)
        if not r or d.get("label") not in lib.LABELS:
            raise HTTPException(404, "This file is not in the list any more")
        r["label"] = d["label"]
        keep_recordings(v, items)
    return {"ok": True}


@router.delete("/api/videos/{vid}/recording")
def drop_recording(vid: str, file: str):
    """Takes a file off the list only. The file itself stays on the disk."""
    with db.tx():
        v = recording_open(vid)
        keep_recordings(v, [r for r in lib.recordings(v) if r["file"] != file])
    return {"ok": True}


@router.post("/api/videos/{vid}/start")
def start_edit(vid: str):
    with db.tx():
        if not lib.recordings(recording_open(vid)):
            raise HTTPException(409, "Upload a recording first")
        return {"job": add_job(vid, "preview")}
