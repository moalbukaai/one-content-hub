# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the app itself and of its brands: the list of brands, one brand's basics, documents and skills, and the set-up chat."""
import os

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import FileResponse

import db
from agents import chat
from api.common import receive_picture, text
from content import brands, posts
from content import library as lib
from publishing import autofill
from system import processes

router = APIRouter()


REPO = "https://github.com/moalbukaai/one-content-hub"
PUBLIC = False  # True once the project is on GitHub: shows the star links


@router.get("/api/hub")
def hub():
    every = [brands.public(b) for b in db.brands()]
    return {"brands": [b for b in every if not b["archived"]], "archived": [b for b in every if b["archived"]],
            "welcomed": db.app_setting("welcomed") == "1", "thanks": db.app_setting("thanks") != "1", "agent": db.app_setting("agent", "codex"),
            "repo": REPO if PUBLIC else ""}


@router.put("/api/hub")
def save_hub(d: dict = Body()):
    for k in ("welcomed", "thanks"):
        if d.get(k):
            db.set_app_setting(k, 1)
    return {"ok": True}


@router.post("/api/brands")
def new_brand(d: dict = Body()):
    """A brand from the short form, without the agent."""
    name, what, who, voice, style = (text(d, k, n) for k, n in (("name", 120), ("what", 2000), ("audience", 2000), ("voice", 2000), ("style", 20000)))
    if not name:
        raise HTTPException(422, "Give the brand a name first")
    guide = lib.read(os.path.join(brands.TEMPLATE, "BRAND.md")).replace("{{name}}", name)
    for mark, t in (("[What it is about and why people should follow it.]", what), ("[Who it is for: their level, their country, what they want.]", who),
                    ("[Three words, then what to avoid.]", voice)):
        guide = guide.replace(mark, t or mark)
    files = {"BRAND.md": guide}
    if style:
        files["STYLE.md"] = f"# Style of {name}\n\nIn the owner's own words. It wins over the agent's defaults.\n\n{style}\n"
    return {"id": brands.create({**d, "files": files})}


@router.post("/api/brands/{b}/{what}")
def move_brand(b: str, what: str):
    if not db.exists(b) or what not in ("archive", "restore"):
        raise HTTPException(404, "This brand is not here any more")
    brands.archive(b, what == "archive")
    return {"ok": True}


@router.get("/api/brand")
def brand_page():
    return {"basics": brands.public(db.brand()), "logo": logo_mark(), "folder": db.root(), "docs": [{"path": p, "title": t} for p, t in brands.MAIN.items()], "skills": brands.skills()}


@router.put("/api/brand")
def save_brand(d: dict = Body()):
    db.root()
    brands.save_basics(d)
    return {"ok": True}


def logo_mark():
    """Changes with the file, so a new logo shows at once; empty when there is none."""
    p = brands.logo()
    return str(os.stat(p).st_mtime_ns) if p else ""


@router.get("/api/brand/logo")
def get_logo():
    if not brands.logo():
        raise HTTPException(404, "No logo yet")
    return FileResponse(brands.logo())


@router.put("/api/brand/logo")
async def put_logo(name: str, req: Request):
    def save(part):
        if not posts.size(part):
            raise HTTPException(415, "This file could not be read as a picture")
        old = brands.logo()
        processes.retry(os.replace, part, os.path.join(db.root(), "logo" + os.path.splitext(part)[1]))
        if old and os.path.splitext(old)[1] != os.path.splitext(part)[1]:
            processes.retry(os.remove, old)
    await receive_picture(name, req, save)
    return {"ok": True}


@router.delete("/api/brand/logo")
def drop_logo():
    if brands.logo():
        processes.retry(os.remove, brands.logo())
    return {"ok": True}


@router.delete("/api/brand/account/{platform}")
def forget_account(platform: str):
    """The next Autofill asks again which account is the right one."""
    if platform not in autofill.FILL:
        raise HTTPException(404, "Choose a platform")
    brands.set_account(platform, None)
    return {"ok": True}


@router.get("/api/brand/doc")
def get_doc(path: str):
    return brands.doc(path)


@router.put("/api/brand/doc")
def put_doc(d: dict = Body()):
    v = brands.save(str(d.get("path")), str(d.get("text") or ""), base=d.get("v"))
    lib.scan_plan()
    return {"v": v}


@router.post("/api/brand/doc/restore")
def restore_doc(d: dict = Body()):
    return {"v": brands.restore(str(d.get("path")), d.get("v"))}


@router.post("/api/brand/skills")
def skill(d: dict = Body()):
    if "on" in d:
        brands.switch(str(d.get("id")), bool(d["on"]))
        return {"ok": True}
    return {"path": brands.add_skill(text(d, "name", 60), text(d, "about", 500), text(d, "text", 50000))}


def whom(d):
    t = str(d.get("target") or "")
    if t and not db.exists(t):
        raise HTTPException(404, "This brand is not here any more")
    return t


@router.get("/api/chat")
def get_chat(target: str = ""):
    t = whom({"target": target})
    return {"target": t, "messages": chat.messages(t), "busy": t in chat.busy}


@router.post("/api/chat")
def post_chat(d: dict = Body()):
    agent = db.app_setting("agent", "codex")
    chat.ask(whom(d), text(d, "text", 12000), agent)
    return {"ok": True}


@router.post("/api/chat/{what}")
def chat_action(what: str, d: dict = Body()):
    t = whom(d)
    if what == "accept":
        return {"id": chat.accept(t, d.get("message"))}
    if what not in ("stop", "clear"):
        raise HTTPException(404, "Unknown action")
    (chat.stop if what == "stop" else chat.clear)(t)
    return {"ok": True}
