# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the web files, the brand's media and the languages. Included last: /{name} takes any single word."""
import os
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

import db
from content import library as lib
from db import HERE
from system import processes

router = APIRouter()


@router.get("/media/{b}/{p:path}")
def media(b: str, p: str):
    if not db.exists(b):
        raise HTTPException(404, "File not found")
    db.pick(b)
    if processes.WINDOWS and (p.startswith(("/", "\\")) or "\\" in p or ":" in p):  # asking about \\server\file would already contact that server
        raise HTTPException(404, "File not found")
    full = os.path.realpath(os.path.join(db.root(), p))
    ok = any(full.startswith(os.path.realpath(os.path.join(db.root(), b)) + os.sep) for b in ("content", "output", "input"))
    if not ok or not full.lower().endswith(lib.VIDEO + lib.AUDIO + lib.IMAGE + (".srt",)) or not os.path.isfile(full):
        raise HTTPException(404, "File not found")
    return FileResponse(full)


@router.get("/")
def index():
    return FileResponse(os.path.join(HERE, "web", "index.html"))


@router.get("/lang/{code}.json")
def language(code: str):
    full = os.path.join(HERE, "web", "lang", code + ".json")
    if not re.fullmatch(r"[a-z]{2}", code) or not os.path.isfile(full):
        raise HTTPException(404, "Page not found")
    return FileResponse(full)


def page_file(folder, kind, name):
    """A file of web/ or of one of its folders: a plain name with the folder's own ending, so no other file can be asked for."""
    full = os.path.join(HERE, "web", folder, name)
    if not re.fullmatch(rf"[A-Za-z0-9_-]+\.{kind}", name) or not os.path.isfile(full):
        raise HTTPException(404, "Page not found")
    return FileResponse(full)


@router.get("/js/{name}")
def script(name: str):
    return page_file("js", "js", name)


@router.get("/css/{name}")
def style(name: str):
    return page_file("css", "css", name)


@router.get("/fonts/{name}")
def font(name: str):
    return page_file("fonts", "woff2", name)


@router.get("/{name}")
def picture(name: str):
    return page_file("", "svg", name)
