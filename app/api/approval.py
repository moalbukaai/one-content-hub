# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""What approving a step writes: script.md, the publishing package, the finished files; and the approval of a post."""
import json
import os
import shutil
import subprocess
import sys
import time

from fastapi import HTTPException

import db
from agents import prompts
from content import images, posts
from content import library as lib
from db import HERE
from system import processes


PNAME = {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram", "facebook": "Facebook", "linkedin": "LinkedIn"}


def write_script_file(v):
    lines = json.loads(db.one("SELECT lines FROM scripts WHERE video=? ORDER BY v DESC LIMIT 1", v["id"])["lines"])
    if not lines:
        raise HTTPException(409, "The script is empty")
    p = os.path.join(db.root(), "content", v["id"], "script.md")
    if os.path.exists(p):
        n = 1
        while os.path.exists(p[:-3] + f".v{n:03d}.md"):
            n += 1
        shutil.copy2(p, p[:-3] + f".v{n:03d}.md")
    body = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(lines))
    lib.write(p, f"# {v['id'][:3]} · {v['title']}\nStatus: approved {time.strftime('%Y-%m-%d')} (One Content Hub, version {v['script_v']})\n"
                 f"Format: {prompts.shape(v)}\n\n<u>Underlined</u> words: face on screen.\n\n## Voice (read this)\n\n{body}\n")


def link(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        processes.retry(os.remove, dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def publish_md(v):
    out = [f"# Publishing package — {v['id'][:3]} «{v['title']}»", "Status: approved", ""]
    for r in db.rows("SELECT platform, data FROM copy WHERE video=? AND piece='Main'", v["id"]):
        c = json.loads(r["data"])
        out.append(f"## {PNAME[r['platform']]}")
        if c.get("title"):
            out += ["Title:", c["title"], ""]
        out += ["Description:", c.get("text", ""), "", c.get("hash", ""), ""]
        if c.get("pin"):
            out += ["Pinned comment:", c["pin"], ""]
        if c.get("tags"):
            out += ["Tags: " + c["tags"], ""]
    return "\n".join(out)


def build_output(v):
    r = subprocess.run([sys.executable, "-I", *(("-X", "utf8") if processes.WINDOWS else ()), os.path.join(HERE, "content", "output.py"), db.root(), v["id"]],
                       capture_output=True, text=True, timeout=600, **processes.TEXT)
    if r.returncode:
        raise HTTPException(500, "The output folder could not be updated: " + r.stderr.strip()[-200:])


def approve_post(v, d):
    p = images.public(v["id"])
    if v["stage"] or not v["pack_v"] or d.get("v") != v["pack_v"]:
        raise HTTPException(409, "There is a newer version. Look at it, then approve")
    if p["making"]:
        raise HTTPException(409, "The image is being made. Wait a moment")
    if p["stale"] and p["kind"] != "ai":
        raise HTTPException(409, "The image does not show your last changes. Press Update image first")
    if p["stale"] and not d.get("anyway"):  # a new picture costs money, so the owner may keep this one
        raise HTTPException(409, "The image does not show your last changes")
    if not p["image"] and p["kind"] != "none":
        raise HTTPException(409, "There is no image yet. Make one, or choose No image")
    if not p["image"] and set(p["platforms"]) & set(posts.NEEDS_IMAGE):
        raise HTTPException(409, "Instagram and TikTok need an image")
    lib.write(os.path.join(db.root(), "content", v["id"], "publish.md"), publish_md(v) + (f"\nImage: {p['image']}\n" if p["image"] else ""))
    db.run("UPDATE videos SET stage=5 WHERE id=?", v["id"])
    db.touch(v["id"])
    return {"ok": True}
