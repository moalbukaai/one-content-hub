# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Two chats with the agent, by typing or speaking:
- the set-up chat: the owner describes a brand in their own words or answers a short interview, and the agent drafts it
- the post chat (target "brand#post"): the owner talks about a topic, the agent asks what it needs, then the post is written

The agent only reads and answers. Nothing is saved until the owner presses the button under a draft.
"""
import json
import os
import re
import threading
import time

import db
from agents import commands, prompts
from content import brands
from system import processes

LIMIT = 6 * 60
busy = {}  # target -> the running process, or None while it starts
lock, writing = threading.Lock(), threading.Lock()
make = None  # set by api/posts.py: makes the post from the brief


def split(target):
    """(brand, is it a post chat)"""
    b, _, what = target.partition("#")
    return b, bool(what)


def messages(target):
    with db.use(""):
        out = db.rows("SELECT * FROM messages WHERE target=? ORDER BY id", target)
    for m in out:
        m["data"] = json.loads(m["data"]) if m["data"] else {}
    return out


def add(target, role, text, data=None):
    with db.use(""):
        return db.run("INSERT INTO messages(target,role,text,data,created) VALUES(?,?,?,?,?)",
                      target, role, text, json.dumps(data, ensure_ascii=False) if data else "", time.time()).lastrowid


def parse(out):
    """The JSON object in the agent's answer, with only the parts the app understands."""
    a, b = out.find("{"), out.rfind("}")
    try:
        d = json.loads(out[a:b + 1])
        reply = str(d["reply"]).strip()
    except (ValueError, KeyError, TypeError):
        return (out.strip()[:3000] if a < 0 else ""), {}
    keep = {"choices": [str(c)[:80] for c in d.get("choices") or [] if str(c).strip()][:4]} if isinstance(d.get("choices"), list) else {}
    p = d.get("post")
    if isinstance(p, dict) and str(p.get("brief") or "").strip():
        keep["post"] = {"brief": str(p["brief"]).strip()[:6000], "write": p.get("write") is True}
    dr = d.get("draft")
    if isinstance(dr, dict):
        ok = {k: str(dr[k]) for k in ("name", "handle", "language", "dialect") if isinstance(dr.get(k), str)}
        if isinstance(dr.get("colors"), dict):
            ok["colors"] = {k: str(v) for k, v in dr["colors"].items() if k in brands.COLORS and re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v))}
        s = dr.get("summary")
        ok["summary"] = [str(x)[:300] for x in (s if isinstance(s, list) else str(s or "").splitlines()) if str(x).strip()][:8]
        ok["files"] = {k: v[:brands.BIG] for k, v in (dr.get("files") if isinstance(dr.get("files"), dict) else {}).items()
                       if isinstance(v, str) and v.strip() and (k in brands.MAIN or brands.SKILL_FILE.fullmatch(k))}
        if ok["files"] or ok.get("name") or ok.get("colors"):
            keep["draft"] = ok
    return reply, keep


def think(target, agent):
    err, reply, keep = "", "", {}

    def hold(p):
        with lock:
            if target not in busy:
                return False
            busy[target] = p
            return True
    try:
        folder = os.path.join(db.HOME, "data", "chat")
        os.makedirs(folder, exist_ok=True)
        cwd = os.path.join(db.BRANDS, split(target)[0]) if target else folder
        reply, keep = parse(commands.answer(agent, cwd, prompts.chat(target, *split(target), messages(target)), hold, LIMIT, fake=os.environ.get("HUB_FAKE_CHAT")))
        if split(target)[1]:
            keep.pop("draft", None)
        else:
            keep.pop("post", None)
        if not reply:
            err = "The answer could not be read. Try again"
    except ValueError as e:
        err = str(e)
    except Exception as e:
        err = f"Unexpected problem: {e}"[:400]
    with lock:
        mine = target in busy
    if mine:  # not stopped or cleared meanwhile
        mid = add(target, "error" if err else "agent", err or reply, keep)
        with lock:  # only now: a page that asks in between must see the wait or the answer
            busy.pop(target, None)
        if keep.get("post", {}).get("write") and not err:
            try:
                write(target, mid)
            except Exception as e:
                add(target, "error", str(e)[:400])


def write(target, mid=None):
    """Has the post written from the last brief. The conversation moves to the post, so it goes on there. Returns the post's id."""
    with writing:
        ms = messages(target)
        m = next((m for m in reversed(ms) if m["data"].get("post") and mid in (None, m["id"])), None)
        if not m:
            raise ValueError("Tell the agent first what the post is about")
        s = next((x["data"]["set"] for x in reversed(ms) if x["data"].get("set")), {})
        b = split(target)[0]
        with db.use(b):
            vid = make({**s, "text": m["data"]["post"]["brief"]})
            db.set_setting("talked", vid)
        with db.use(""):
            db.run("UPDATE messages SET target=? WHERE target=?", f"{b}#{vid}", target)
        return vid


def ask(target, text, agent, data=None):
    with lock:
        if target in busy:
            raise ValueError("Wait for the answer first")
        busy[target] = None
    if text:
        add(target, "you", text, data)
    threading.Thread(target=think, args=(target, agent), daemon=True, name="chat").start()


def stop(target):
    with lock:
        p = busy.pop(target, None)
    if p:
        processes.kill(p)


def clear(target):
    stop(target)
    with db.use(""):
        db.run("DELETE FROM messages WHERE target=?", target)


def accept(target, mid):
    """Saves a draft: a new brand, or changes to one. Returns the brand."""
    m = next((m for m in messages(target) if m["id"] == mid and m["data"].get("draft")), None)
    if not m or m["data"].get("saved"):
        raise ValueError("This draft was already saved")
    if target:
        with db.use(target):
            brands.update(m["data"]["draft"], "the chat")
        b = target
    else:
        b = brands.create(m["data"]["draft"], "the chat")
    m["data"]["saved"] = True
    with db.use(""):
        db.run("UPDATE messages SET data=? WHERE id=?", json.dumps(m["data"], ensure_ascii=False), mid)
        if not target:  # the talk goes on inside the new brand
            db.run("UPDATE messages SET target=? WHERE target=''", b)
    return b


def stop_all():
    for t in list(busy):
        stop(t)
