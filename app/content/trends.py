# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Trends for a post: the agent searches the web, and only what has a source is kept and shown."""
import json
import os
import re
import threading
import time

import db
from agents import commands, prompts
from content import posts
from system import processes

lock = threading.Lock()
looking = {}  # brand -> the running process, or None, while trends are searched


def trends():
    d = json.loads(db.setting("trends", "{}"))
    return {"items": d.get("items", []), "at": d.get("at", 0), "error": d.get("error", ""), "focus": d.get("focus", ""), "busy": db.brand() in looking}


def read_trends(out):
    a, b = out.find("{"), out.rfind("}")
    try:
        found = json.loads(out[a:b + 1])["trends"]
        found = [t for t in found if isinstance(t, dict)]
    except (ValueError, KeyError, TypeError):
        raise ValueError("The answer could not be read. Try again")
    items = []
    for t in found:
        x = {k: re.sub(r"\s+", " ", str(t.get(k) or "")).strip()[:400] for k in ("title", "why", "angle", "source", "date")}
        if x["title"] and posts.web(t.get("url")):  # without a source it is not shown
            x["date"] = x["date"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x["date"]) else ""
            items.append({**x, "url": t["url"]})
    if not items:
        raise ValueError("Nothing with a source was found. Try again, or write a topic first")
    return items[:6]


def find_trends(focus, agent):
    b = db.brand()
    with lock:
        if b in looking:
            raise ValueError("The agent is already looking")
        looking[b] = None
    db.thread(look, focus, agent, name="trends").start()


def look(focus, agent):
    b, err, items = db.brand(), "", []

    def hold(p):
        with lock:
            if b not in looking:
                return False
            looking[b] = p
            return True
    try:
        ask = prompts.trends(focus)
        items = read_trends(commands.answer(agent, db.root(), ask, hold, 8 * 60, fake=os.environ.get("HUB_FAKE_TRENDS"), live=True))
    except ValueError as e:
        err = str(e)
    except Exception as e:
        print("trends:", repr(e)[:400], flush=True)
        err = "Something unexpected happened. Try again"
    with lock:
        try:
            if b in looking:  # not stopped; when it failed, the earlier list stays
                old = trends()
                db.set_setting("trends", json.dumps({"items": items or old["items"], "at": time.time() if items else old["at"], "error": err, "focus": focus if items else old["focus"]}, ensure_ascii=False))
        finally:
            looking.pop(b, None)


def stop_trends():
    with lock:
        p = looking.pop(db.brand(), None)
    if p:
        processes.kill(p)


def stop_all():
    with lock:
        ps = [p for p in looking.values() if p]
        looking.clear()
    for p in ps:
        processes.kill(p)
