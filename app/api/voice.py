# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the teleprompter's own speech engine, if the owner chose to download it."""
import asyncio

from fastapi import APIRouter, Body, HTTPException, Request

from voice import speech

router = APIRouter()


@router.get("/api/speech")
def speech_state():
    return speech.public()


@router.put("/api/speech")
def speech_choose(d: dict = Body()):
    speech.choose(d.get("choice"))
    return speech.public()


@router.post("/api/speech/get")
def speech_get():
    speech.get()
    return speech.public()


@router.delete("/api/speech")
def speech_remove():
    speech.remove()
    return speech.public()


@router.post("/api/speech/listen")
def speech_listen(d: dict = Body()):
    return speech.listen(d.get("lang"))


@router.post("/api/speech/{ear}/hear")
async def speech_hear(ear: str, req: Request, lang: str = ""):
    raw = bytearray()
    async for chunk in req.stream():
        raw += chunk
        if len(raw) > 2_000_000:  # a minute of sound
            raise HTTPException(413, "That is too much sound at once")
    return await asyncio.to_thread(speech.hear, ear, bytes(raw), lang)


@router.post("/api/speech/{ear}/end")
def speech_end(ear: str):
    speech.end(ear)
    return {"ok": True}
