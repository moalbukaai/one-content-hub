# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""One Content Hub: the local web server. Run: python app/server.py"""
import asyncio
import os
import re
import socket
import sys
import threading
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import db
from agents import chat, commands, queue
from api import home, hub, pages, publishing, recordings, settings, videos, voice
from api import posts as post_routes
from content import images
from content import library as lib
from db import HERE
from publishing import autofill
from system import memory, processes, studio
from voice import speech

HOST, PORT = os.environ.get("HUB_HOST", "127.0.0.1"), int(os.environ.get("HUB_PORT", "8791"))
NAMES = {h.strip().lower() for h in os.environ.get("HUB_NAMES", "").split(",") if h.strip()} | {HOST, "localhost", "127.0.0.1"}


def version():
    """Changes whenever a page file changes; open pages then reload by themselves."""
    d = os.path.join(HERE, "web")
    files = [os.path.join(d, f) for f in ("lang", "index.html")]
    files += [e.path for folder in ("js", "css") for e in os.scandir(os.path.join(d, folder))]
    return str(max(os.stat(f).st_mtime_ns for f in files))


def background():
    """Pick up plan changes and YouTube numbers without slowing any page."""
    last = 0
    while not commands.stopping.is_set():
        feed = time.time() - last > (120 if time.time() < autofill.youtube_until else 1800)
        if feed:
            last = time.time()
        for b in db.brands():
            try:
                with db.use(b):
                    lib.scan()
                    if feed:
                        lib.sync_youtube()
            except Exception as e:
                print("background:", b, repr(e), flush=True)
        commands.stopping.wait(60)


@asynccontextmanager
async def life(app):
    await asyncio.to_thread(memory.clear)
    queue.start()
    threading.Thread(target=background, daemon=True).start()
    yield
    chat.stop_all()
    images.stop_all()
    speech.stop_all()
    await asyncio.to_thread(queue.stop)
    await asyncio.to_thread(memory.clear)


app = FastAPI(lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def guard(req: Request, nxt):
    # Only this private address may be used, and only this page may change things (other websites cannot send the header).
    if (req.url.hostname or "").lower() not in NAMES:
        return JSONResponse({"detail": "Unknown address"}, 403)
    if req.method not in ("GET", "HEAD") and req.headers.get("x-hub") != "1":
        return JSONResponse({"detail": "Open the app to do this"}, 403)
    b = req.headers.get("x-brand") or req.query_params.get("brand") or ""
    if b and not db.exists(b):
        return JSONResponse({"detail": "This brand is not here any more"}, 404)
    if not b and re.match(r"/api/(home|calendar|plan|videos|jobs|files|post|login|brand(/|$))", req.url.path):
        return JSONResponse({"detail": "Choose a brand first"}, 404)
    db.pick(b)
    r = await nxt(req)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Version"] = version()
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Content-Security-Policy"] = f"default-src 'self'; img-src 'self' data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; frame-src http://{studio.HOST}:{studio.PORT}"
    if not req.url.path.startswith("/media/"):
        r.headers["Cache-Control"] = "no-cache"
    return r


@app.exception_handler(db.NoBrand)
async def no_brand(req, e):
    return JSONResponse({"detail": str(e)}, 404)


@app.exception_handler(ValueError)
async def not_possible(req, e):
    return JSONResponse({"detail": str(e)}, 409)


for area in (hub, home, videos, recordings, publishing, post_routes, voice, settings, pages):  # pages last: /{name} takes any single word
    app.include_router(area.router)


if __name__ == "__main__":
    if processes.WINDOWS:  # the console's own letters cannot show every title
        for out in (sys.stdout, sys.stderr):
            if out:
                out.reconfigure(encoding="utf-8", errors="replace")
    # Also at localhost when another address is set: browsers allow the microphone there, so the voice works on this computer itself.
    doors = []
    for h in dict.fromkeys((HOST, "127.0.0.1")):
        s = socket.socket(socket.AF_INET6 if ":" in h else socket.AF_INET)
        # on Windows SO_REUSEADDR would let a second app take the same port
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE if processes.WINDOWS else socket.SO_REUSEADDR, 1)
        try:
            s.bind((h, PORT))
        except OSError:
            s.close()
            if h == HOST:
                raise
            continue
        doors.append(s)
        if h == "0.0.0.0":  # already includes localhost
            break
    print(f"One Content Hub, made by Mohamad Albukaai (mohamadalbukaai.com). Open http://127.0.0.1:{PORT}", flush=True)
    try:
        uvicorn.Server(uvicorn.Config(app, host=HOST, port=PORT, log_level="warning", timeout_graceful_shutdown=5)).run(sockets=doors)
    except KeyboardInterrupt:  # uvicorn passes Ctrl+C on after it has closed everything
        if not processes.WINDOWS:
            raise
