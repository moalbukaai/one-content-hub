# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Routes of the settings: the agent in use, the download of the agents and the pictures service."""
import re

from fastapi import APIRouter, Body

import db
from agents import commands, download
from content import images

router = APIRouter()


@router.get("/api/settings")
def settings():
    return {"agent": db.app_setting("agent", "codex"), "agents": commands.agent_status(), "tools": download.public(), "pictures": images.service_public()}


@router.get("/api/tools")
def tools_state():
    return download.public()


@router.post("/api/tools/{k}")
def tools_get(k: str):
    download.get(k)
    return download.public()


@router.put("/api/settings")
def save_settings(d: dict = Body()):
    if d.get("agent") in commands.AGENTS:
        db.set_app_setting("agent", d["agent"])
    if isinstance(d.get("opencode_model"), str) and re.fullmatch(r"([\w.@-]+/\S{1,150})?", d["opencode_model"]):
        db.set_app_setting("opencode_model", d["opencode_model"])
    if isinstance(d.get("pictures"), dict):
        images.save_service(d["pictures"])
    return {"ok": True}
