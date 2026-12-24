# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Brands: the folder, the basics (brand.json) and the files the agent follows, each with a history that can be undone."""
import json
import os
import re
import shutil
import time
import unicodedata

import db
from content import library as lib
from system import processes

TEMPLATE = os.path.join(db.HERE, "template")
MAIN = {"BRAND.md": "Brand guide", "STYLE.md": "Style", "CLAUDE.md": "Rules", "CONTENT_PLAN.md": "Content plan", "PRODUCTS.md": "Products"}
SKILL_FILE = re.compile(r"\.claude/skills/[\w-]+(/[\w-]+)*/[\w-][\w.-]*\.md")
RTL = {"ar", "fa", "he", "ur", "ps", "ckb", "ug", "yi", "dv"}
COLORS = {"background": "#101418", "text": "#FFFFFF", "accent": "#2FB9AC"}
BASICS = ("name", "handle", "language", "dialect", "youtube", "font")
LOGO = (".png", ".jpg", ".jpeg", ".webp")
BIG = 200_000


def clean(d, old=None):
    """The basics, checked. Unknown or broken values keep what was there before."""
    old = old or {"name": "", "handle": "", "language": "en", "dialect": "", "youtube": "", "font": "", "colors": dict(COLORS)}
    m = {**old, "colors": {**COLORS, **old.get("colors", {})}}
    for k in BASICS:
        if isinstance(d.get(k), str):
            m[k] = re.sub(r"\s+", " ", d[k]).strip()[:120]
    m["name"] = m["name"] or old["name"]
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", m["language"]):
        m["language"] = old["language"]
    if m["youtube"] and not re.fullmatch(r"UC[\w-]{22}", m["youtube"]):
        raise ValueError("The YouTube channel ID starts with UC and has 24 characters")
    if not re.fullmatch(r"[\w -]{0,60}", m.get("font", "")):
        raise ValueError("Write the font's name as it is installed on this computer")
    for k, v in (d.get("colors") if isinstance(d.get("colors"), dict) else {}).items():
        if k in COLORS and re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v)):
            m["colors"][k] = v.upper()
    return m


def _account_of(b, platform):
    with db.use(b):
        return account(platform)


def public(b):
    m = db.meta(b)
    lang = m.get("language", "en")
    return {"id": b, "name": m.get("name") or b, "handle": m.get("handle", ""), "language": lang, "dialect": m.get("dialect", ""),
            "youtube": m.get("youtube", ""), "font": m.get("font", ""), "colors": {**COLORS, **m.get("colors", {})}, "archived": bool(m.get("archived")),
            "accounts": {k: a for k in ("youtube", "tiktok", "instagram", "facebook", "linkedin") for a in [_account_of(b, k)] if a},
            "dir": "rtl" if lang.split("-")[0].lower() in RTL else "ltr"}


def logo():
    """The brand's logo for images: logo.png (or .jpg, .webp) in its folder, or "" when there is none."""
    return next((p for e in LOGO for p in [os.path.join(db.root(), "logo" + e)] if os.path.isfile(p)), "")


def write_meta(m):
    """brand.json, and the same colours as code for the videos."""
    lib.write(os.path.join(db.root(), "brand.json"), json.dumps(m, ensure_ascii=False, indent=2) + "\n")
    tokens = {"name": m["name"], "handle": m["handle"], **m["colors"]}
    lib.write(os.path.join(db.root(), "remotion", "src", "brand.js"),
              "// Written by One Content Hub from the brand's basics. Change them in the app.\nexport const brand = "
              + json.dumps(tokens, ensure_ascii=False, indent=2) + ";\n")
    lib.set_channel(m["youtube"])


def save_basics(d):
    m = clean(d, db.meta())
    write_meta(m)


# ---------- the account this brand posts with, per platform
def account(platform):
    """What was confirmed before, or None. For YouTube it is the channel ID of the basics, so there is only one."""
    m = db.meta()
    a = (m.get("accounts") or {}).get(platform) or {}
    if platform == "youtube":
        cid = m.get("youtube", "")
        return {"id": cid, "name": a.get("name", "") if a.get("id") == cid else ""} if cid else None
    return {"id": a["id"], "name": a.get("name", "")} if a.get("id") else None


def set_account(platform, found):
    """found: {"id", "name"}, or None to forget it."""
    m = db.meta()
    every = {k: v for k, v in (m.get("accounts") or {}).items() if k != platform}
    if found:
        every[platform] = {"id": found["id"], "name": found["name"]}
    m["accounts"] = every
    if platform == "youtube":
        m["youtube"] = found["id"] if found else ""
    write_meta(m if "youtube" in m else {**m, "youtube": ""})


def archive(b, on):
    with db.use(b):
        m = db.meta()
        if on and db.one("SELECT 1 FROM jobs WHERE status IN ('queued','running')"):
            raise ValueError("The agent is working on a video of this brand. Wait for it or stop it first")
        m["archived"] = bool(on)
        lib.write(os.path.join(db.root(), "brand.json"), json.dumps(m, ensure_ascii=False, indent=2) + "\n")


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40].strip("-") or "brand"
    b, n = s, 1
    while processes.reserved(b) or os.path.exists(os.path.join(db.BRANDS, b)):
        n += 1
        b = f"{s}-{n}"
    return b


def create(d, who="you"):
    """A new brand folder from the template, then the given basics and files."""
    m = clean(d)
    if not m["name"]:
        raise ValueError("Give the brand a name first")
    b = slug(m["name"])
    part = os.path.join(db.BRANDS, f".new-{time.time_ns()}")
    try:
        shutil.copytree(TEMPLATE, part)
        for f in ("content", "output", "input"):
            os.makedirs(os.path.join(part, f))
        for p in MAIN:
            lib.write(os.path.join(part, p), lib.read(os.path.join(part, p)).replace("{{name}}", m["name"]))
        lib.write(os.path.join(part, "brand.json"), json.dumps(m, ensure_ascii=False, indent=2) + "\n")
        processes.retry(os.rename, part, os.path.join(db.BRANDS, b))  # complete, or not there at all
    finally:
        shutil.rmtree(part, ignore_errors=True)
    with db.use(b):
        write_meta(m)
        for p in MAIN:
            current(p)  # the first version in its history
        apply(d.get("files"), who)
        lib.scan()
    return b


def update(d, who):
    save_basics(d)
    apply(d.get("files"), who)
    lib.scan()


def apply(files, who):
    for p, text in (files if isinstance(files, dict) else {}).items():
        if allowed(p) and isinstance(text, str) and text.strip():
            save(p, text, who)


# ---------- the files the agent follows
def allowed(p):
    if p in MAIN:
        return True
    if not isinstance(p, str) or not SKILL_FILE.fullmatch(p) or any(processes.reserved(x) for x in p.split("/")):
        return False
    base = os.path.realpath(os.path.join(db.root(), ".claude", "skills"))
    return os.path.realpath(os.path.join(db.root(), p)).startswith(base + os.sep)


def latest(p):
    return db.one("SELECT * FROM docs WHERE path=? ORDER BY v DESC LIMIT 1", p)


def current(p):
    """The file as it is on disk. A change made outside the app becomes a version too."""
    if not allowed(p):
        raise ValueError("This file cannot be opened here")
    text, last = lib.read(os.path.join(db.root(), p)), latest(p)
    if not last or last["text"] != text:
        if not last and not text and p not in MAIN:
            raise ValueError("This file is not here any more")
        db.run("INSERT INTO docs VALUES(?,?,?,?,?)", p, (last["v"] if last else 0) + 1, text, "a change outside the app" if last else "the start", time.time())
        last = latest(p)
    return last


def save(p, text, who="you", base=None):
    if not allowed(p):
        raise ValueError("This file cannot be changed here")
    text = text.replace("\r\n", "\n")
    if len(text) > BIG:
        raise ValueError("This text is too long")
    with db.tx():
        full = os.path.join(db.root(), p)
        if os.path.exists(full):
            cur = current(p)
            if base is not None and base != cur["v"]:
                raise ValueError("This file changed since you opened it. Copy your text, reload the page and try again")
            if cur["text"] == text:
                return cur["v"]
        last = latest(p)
        lib.write(full, text)
        db.run("INSERT INTO docs VALUES(?,?,?,?,?)", p, (last["v"] if last else 0) + 1, text, who, time.time())
        return latest(p)["v"]


def original(p):
    return lib.read(os.path.join(TEMPLATE, p)).replace("{{name}}", db.meta().get("name", "")) if allowed(p) else ""


def doc(p):
    cur = current(p)
    return {"path": p, "title": title(p), "text": cur["text"], "v": cur["v"], "original": bool(original(p)) and original(p) != cur["text"],
            "history": db.rows("SELECT v, who, created FROM docs WHERE path=? ORDER BY v DESC LIMIT 50", p)}


def restore(p, v):
    old = {"text": original(p)} if v == "original" else db.one("SELECT text FROM docs WHERE path=? AND v=?", p, v)
    if not old:
        raise ValueError("This version is not here any more")
    return save(p, old["text"], "the original" if v == "original" else f"version {v}")


def title(p):
    if p in MAIN:
        return MAIN[p]
    n = os.path.basename(p)[:-3]
    return "How it works" if n == "SKILL" else n.replace("-", " ").replace("_", " ").capitalize()


# ---------- skills
def skills_dir(on=True):
    return os.path.join(db.root(), ".claude", "skills") if on else os.path.join(db.data(), "skills-off")


def skills():
    out = []
    for on in (True, False):
        d = skills_dir(on)
        for s in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not re.fullmatch(r"[\w-]+", s) or not os.path.isfile(os.path.join(d, s, "SKILL.md")):
                continue
            m = re.search(r"^description:\s*(.+)$", lib.read(os.path.join(d, s, "SKILL.md")), re.M)
            files = []
            if on:
                for base, _, names in os.walk(os.path.join(d, s)):
                    files += [lib.rel(os.path.join(base, n)) for n in names if n.endswith(".md")]
            files = sorted((f for f in files if allowed(f)), key=lambda f: (not f.endswith("/SKILL.md"), f))
            out.append({"id": s, "on": on, "about": m.group(1).strip().strip('"') if m else "", "files": [{"path": f, "title": title(f)} for f in files]})
    return sorted(out, key=lambda s: s["id"])


def switch(s, on):
    if not re.fullmatch(r"[\w-]+", s or "") or s == "content-studio":
        raise ValueError("This skill is needed for every video, so it stays on. You can still change its text")
    src, dst = os.path.join(skills_dir(not on), s), os.path.join(skills_dir(on), s)
    if not os.path.isdir(src) or os.path.exists(dst):
        raise ValueError("This skill is not here any more")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    processes.retry(os.rename, src, dst)


def add_skill(name, about, text):
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()).strip("-")[:40]
    about = re.sub(r"\s+", " ", about).strip()
    if not s or processes.reserved(s) or not about or not text.strip():
        raise ValueError("Give the skill a name in English letters, when to use it, and its instructions")
    if any(os.path.exists(os.path.join(skills_dir(on), s)) for on in (True, False)):
        raise ValueError("There is already a skill with this name")
    p = f".claude/skills/{s}/SKILL.md"
    save(p, f"---\nname: {s}\ndescription: {json.dumps(about, ensure_ascii=False)}\n---\n\n{text.strip()}\n")
    return p
