# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the life of a video: a new one, its page, its script, approving and reopening steps, and the agent's jobs on it."""
import json
import os
import re
import shutil
import time

from fastapi import APIRouter, Body, HTTPException

import db
from agents import chat, commands, notes, prompts, queue, results
from api.approval import approve_post, build_output, link, publish_md, write_script_file
from api.common import SHAPE, add_job, free, get, num, posting, recording_open, text
from api.life import create, next_step
from content import brands, images, search
from content import library as lib
from system import studio

router = APIRouter()


@router.post("/api/videos")
def new_video(d: dict = Body()):
    suggest = d.get("mode") == "suggest"
    title, note = prompts.SUGGEST if suggest else text(d, "title", need=True), text(d, "note", 4000)
    if d.get("mode") == "idea":
        return {"id": create(title, note, 1, num(d, "due"), SHAPE.get(d.get("shape")))}
    vid = create(title, note, wide=SHAPE.get(d.get("shape")), skip=int(d.get("mode") == "upload"))
    if d.get("mode") != "upload":
        add_job(vid, "script", agent=str(d.get("agent") or ""))
    return {"id": vid}


@router.post("/api/videos/{vid}/begin")
def begin(vid: str, d: dict = Body(default={})):
    """A planned idea becomes a real video: it gets a folder, then a script from the agent or the owner's recording."""
    extra, upload = text(d, "note", 4000), d.get("mode") == "upload"
    with db.tx():
        v = get(vid)
        if not v["idea"]:
            raise HTTPException(409, "This video has already started")
        wide = SHAPE[d["shape"]] if d.get("shape") in SHAPE else bool(v["wide"]) if v["shape_set"] else None
        new = create(v["title"], "\n".join(x for x in (v["note"], extra) if x), due=v["due"], wide=wide, skip=int(upload))
        db.run("UPDATE videos SET hidden=1 WHERE id=?", vid)
    if not upload:
        add_job(new, "script", agent=str(d.get("agent") or ""))
    return {"id": new}


@router.get("/api/videos/{vid}")
def detail(vid: str):
    v = get(vid)
    s = db.one("SELECT lines FROM scripts WHERE video=? ORDER BY v DESC LIMIT 1", vid)
    jobs = db.rows("SELECT id,kind,agent,status,request,v,note,error,created,started,finished,paused,grp FROM jobs WHERE video=? ORDER BY id DESC LIMIT 40", vid)
    for j in jobs:
        j["agent"] = commands.AGENTS.get(j["agent"], j["agent"])
        j["activity"] = queue.activity.get((db.brand(), j["id"]), "")[:400]
        if j["status"] in ("queued", "running"):
            j["talk"], j["usual"] = notes.public(j["id"]), queue.usual(j["kind"], v["duration"])
    live = None
    editing = next((j for j in jobs if j["status"] == "running" and commands.LANE[j["kind"]] == "edit"), None)
    if editing:  # no url until the video has a composition: Studio's own home would show another video
        c = results.composition(vid, editing["kind"] == "preview")
        live = {"url": f"http://{studio.HOST}:{studio.PORT}/{c}" if c else "", "up": studio.up()}
    now = next((j for j in jobs if j["status"] in ("queued", "running")), jobs[0] if jobs else None)
    writer = commands.AGENTS.get(db.setting(f"writer:{vid}:{v['script_v']}"), "")
    pieces = {}
    for c in db.rows("SELECT * FROM copy WHERE video=? ORDER BY ord, piece", vid):
        pieces.setdefault(c["piece"], {"name": c["piece"], "copy": {}})["copy"][c["platform"]] = json.loads(c["data"])
    post = v["kind"] == "post"
    pack = results.out_paths(v, "package", v["pack_v"]) if v["pack_v"] and not post else None
    keep = ("id", "title", "kind", "stage", "status", "idea", "wide", "duration", "due", "note", "skip_script", "imported", "recording", "edit_note",
            "script_v", "preview_v", "full_v", "pack_v")
    return {**{k: v[k] for k in keep}, "lines": json.loads(s["lines"]) if s else [], "jobs": jobs, "pieces": list(pieces.values()),
            "files": lib.files_of(vid), "studio": live, "recordings": lib.recordings(v), "next": next_step(v, now),
            "agent": db.app_setting("agent", "codex"), "writer": writer, "compare": None if post else results.compare(v), "post": images.public(vid) if post else None,
            "before": [{"role": m["role"], "text": m["text"]} for m in chat.messages(f"{db.brand()}#{vid}") if m["role"] != "error"] if post else [],
            "picks": json.loads(db.setting("covers:" + vid, "{}")),
            "accounts": brands.public(db.brand())["accounts"],
            "posting": p if (p := posting()) and p["video"] == vid else None,
            "preview": results.out_paths(v, "preview", v["preview_v"]) if v["preview_v"] else None,
            "full": results.out_paths(v, "full", v["full_v"]) if v["full_v"] else None,
            "covers": [f"{pack}/{c}.jpg" for c in "ABC"] if pack else [],
            "posts": db.rows("SELECT piece,platform,status,at,url FROM posts WHERE video=?", vid)}


@router.patch("/api/videos/{vid}")
def patch(vid: str, d: dict = Body()):
    v = get(vid)
    with db.tx():
        if "title" in d:
            db.run("UPDATE videos SET title=? WHERE id=?", text(d, "title", need=True), vid)
        if "note" in d:
            db.run("UPDATE videos SET note=? WHERE id=?", text(d, "note", 4000), vid)
        if "due" in d:
            db.run("UPDATE videos SET due=? WHERE id=?", num(d, "due"), vid)
        if d.get("shape") in SHAPE:
            free(v)
            db.run("UPDATE videos SET wide=?, shape_set=1 WHERE id=?", int(SHAPE[d["shape"]]), vid)
        if "edit_note" in d:
            recording_open(vid)
            db.run("UPDATE videos SET edit_note=? WHERE id=?", text(d, "edit_note", 4000), vid)
        db.touch(vid)
    return {"ok": True}


@router.delete("/api/videos/{vid}")
def drop(vid: str):
    v = get(vid)
    if v["kind"] == "post":
        free(v)
        if db.one("SELECT 1 FROM posts WHERE video=?", vid):
            raise HTTPException(409, "This post is already recorded as posted or scheduled, so it stays")
        images.stop_image(vid)
    elif not v["idea"]:
        raise HTTPException(409, "Only planned ideas can be removed here")
    db.run("UPDATE videos SET hidden=1 WHERE id=?", vid)
    return {"ok": True}


@router.put("/api/videos/{vid}/script")
def save_script(vid: str, d: dict = Body()):
    raw = d.get("lines")
    if not isinstance(raw, list) or len(raw) > 2000:
        raise HTTPException(422, "The script could not be read")
    lines = [re.sub(r"\s+", " ", re.sub(r"<(?!/?u>)[^>]*>", "", str(x)))[:3000].strip() for x in raw]
    lines = [x for x in lines if re.sub(r"</?u>", "", x).strip()]
    with db.tx():
        v = get(vid)
        free(v)
        n = v["script_v"] or 1
        db.run("INSERT OR REPLACE INTO scripts VALUES(?,?,?,?)", vid, n, json.dumps(lines, ensure_ascii=False), time.time())
        db.run("UPDATE videos SET script_v=? WHERE id=?", n, vid)
        search.index(vid)
    return {"ok": True}


@router.post("/api/videos/{vid}/approve")
def approve(vid: str, d: dict = Body()):
    """The owner approves the step on screen. The version is checked, so a newer one is never approved unseen."""
    v = get(vid)
    free(v)
    st = v["stage"]
    if v["kind"] == "post":
        return approve_post(v, d)
    if d.get("stage") != st or d.get("v") != [v["script_v"], 0, v["preview_v"], v["full_v"], v["pack_v"], 0][st]:
        raise HTTPException(409, "There is a newer version. Look at it, then approve")
    con, base = os.path.join(db.root(), "content", vid), f"{vid[:3]}_{vid[4:]}"
    if st == 0 and results.compare(v):
        raise HTTPException(409, "Choose one of the two scripts first")
    if st == 0 and v["script_v"]:
        write_script_file(v)
        db.run("UPDATE videos SET stage=1 WHERE id=?", vid)
    elif st == 2 and v["preview_v"]:
        add_job(vid, "full")
    elif st == 3 and v["full_v"]:
        link(os.path.join(db.root(), results.out_paths(v, "full", v["full_v"])), os.path.join(con, "final", f"{base}_{'16x9' if v['wide'] else '9x16'}.mp4"))
        build_output(v)
        add_job(vid, "package")
    elif st == 4 and v["pack_v"]:
        pack = os.path.join(db.root(), results.out_paths(v, "package", v["pack_v"]))
        for c in "ABC":
            link(os.path.join(pack, f"{c}.jpg"), os.path.join(con, "thumbnail", f"{vid[:3]}_cover_{c}.jpg"))
        old = os.path.join(con, "publish.md")
        if os.path.exists(old):
            n = 1
            while os.path.exists(old[:-3] + f".v{n:03d}.md"):
                n += 1
            shutil.copy2(old, old[:-3] + f".v{n:03d}.md")
        lib.write(old, publish_md(v))
        build_output(v)
        db.run("UPDATE videos SET stage=5 WHERE id=?", vid)
    else:
        raise HTTPException(409, "There is nothing to approve here yet")
    db.touch(vid)
    return {"ok": True}


@router.post("/api/videos/{vid}/back")
def go_back(vid: str, d: dict = Body()):
    """Reopens an approved step. Later versions and all files are kept; only the stage moves."""
    with db.tx():
        v = get(vid)
        free(v)
        st = d.get("stage")
        if v["kind"] == "post":
            db.run("UPDATE videos SET stage=0 WHERE id=?", vid)
            db.touch(vid)
            return {"ok": True}
        if type(st) is not int or not 0 <= st < v["stage"] or v["idea"] or not [
                v["script_v"], lib.recordings(v), v["preview_v"], v["full_v"], v["pack_v"]][min(st, 4)]:
            raise HTTPException(409, "This step cannot be reopened")
        db.run("UPDATE videos SET stage=? WHERE id=?", st, vid)
        db.touch(vid)
    return {"ok": True}


@router.post("/api/videos/{vid}/script-file")
def script_file(vid: str):
    """The owner edited a script after approving it: write script.md again (the old one is kept as a copy)."""
    v = get(vid)
    free(v)
    if v["stage"] > 0 and v["script_v"]:
        write_script_file(v)
        db.touch(vid)
    return {"ok": True}


@router.post("/api/videos/{vid}/ask")
def ask(vid: str, d: dict = Body()):
    v = get(vid)
    req = text(d, "text", 4000)
    if not req:
        raise HTTPException(422, "Write the change you want first")
    kind = {0: "script", 2: "preview", 3: "full", 4: "package"}.get(v["stage"])
    if v["kind"] == "post":
        if v["stage"]:
            raise HTTPException(409, "Go back to editing first")
        kind = "post"
    elif d.get("step") == 0 and v["script_v"]:  # a change to the script after it was approved
        kind = "script"
    if not kind:
        raise HTTPException(409, "Changes can be asked for in the script, edit and caption steps")
    return {"job": add_job(vid, kind, req)}


@router.post("/api/jobs/{jid}/cancel")
def cancel(jid: int):
    queue.cancel(jid)
    return {"ok": True}


KINDS = {"script": "Writing the script", "preview": "Editing the first 30 seconds", "full": "Rendering the full video",
         "package": "Making captions and covers", "post": "Writing the post"}


@router.post("/api/jobs/{jid}/talk")
def talk_to(jid: int, d: dict = Body()):
    """A note for the working agent ("add"), or a question about the work ("ask")."""
    j, said = db.one("SELECT * FROM jobs WHERE id=?", jid), text(d, "text", 2000)
    if not j or j["status"] not in ("queued", "running"):
        raise HTTPException(409, "The agent has just finished. Ask for the change on the finished work")
    if d.get("kind") == "ask":
        v = get(j["video"])
        u = queue.usual(j["kind"], v["duration"])
        notes.ask(j, said, KINDS[j["kind"]], v["title"], u and max(1, round(u / 60)))
        return {"ok": True}
    if not said:
        raise HTTPException(422, "Write your idea first")
    both = db.rows("SELECT * FROM jobs WHERE grp=? AND status IN ('queued','running')", j["grp"]) if j["grp"] else [j]
    for x in both:  # two agents on one script both get it
        notes.add(x, said)
    return {"ok": True}


@router.post("/api/jobs/{jid}/retry")
def retry(jid: int):
    j = db.one("SELECT * FROM jobs WHERE id=?", jid)
    if not j or j["status"] not in ("failed", "cancelled"):
        raise HTTPException(409, "This work is not stopped")
    v = get(j["video"])
    if j["kind"] == "preview" and v["stage"] == 1 and not lib.recordings(v):
        raise HTTPException(409, "Upload a recording first")
    return {"job": add_job(j["video"], j["kind"], j["request"], j["agent"] if j["grp"] else "", j["grp"])}


@router.post("/api/videos/{vid}/use")
def use_script(vid: str, d: dict = Body()):
    """Picks one of the two scripts written by "Both agents"."""
    free(get(vid))
    try:
        results.use(vid, d.get("v"))
    except ValueError as e:
        raise HTTPException(409, str(e))
    search.index(vid)
    return {"ok": True}


@router.post("/api/jobs/{jid}/{what}")
def hold(jid: int, what: str):
    """The owner takes over ("pause") or hands the edit back to the agent ("continue")."""
    if what not in ("pause", "continue"):
        raise HTTPException(404, "Unknown action")
    try:
        queue.pause(jid, what == "pause")
    except ValueError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}
