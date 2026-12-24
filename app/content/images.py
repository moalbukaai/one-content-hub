# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The image of a post: drawn by the app from the card's words, the owner's own picture, or one made by AI
(an image service with the owner's key, or else Codex), with the settings of that service."""
import base64
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

import db
from agents import commands, prompts
from content import brands, posts, trends
from content import library as lib
from system import processes

SIZE = (1080, 1350)  # 4:5, accepted by all four platforms
lock = threading.Lock()
making = {}  # (brand, post id) -> the running process, or None


def public(vid):
    """The post as the page sees it, with the state of its image."""
    p = posts.load(vid)
    return {**{k: p[k] for k in ("platforms", "lang", "source", "kind", "card", "look", "picture", "error")},
            "image": posts.image(p), "stale": posts.stale(p), "making": (db.brand(), vid) in making, "can": can_picture()}


# ---------- making the image
def start_image(vid):
    p, key = posts.load(vid), (db.brand(), vid)
    if p["kind"] == "design" and not p["card"]["title"]:
        raise ValueError("Write the title of the image first")
    if p["kind"] == "ai" and not p["picture"]:
        raise ValueError("Describe the picture first")
    if p["kind"] == "ai" and not can_picture():
        raise ValueError("AI pictures need Codex on this computer, or an image service with your own key. See Settings")
    if p["kind"] not in ("design", "ai"):
        raise ValueError("Choose a kind of image first")
    with lock:
        if key in making:
            raise ValueError("The image is being made. Wait a moment")
        making[key] = None
    db.thread(make, vid, p, name="image").start()


def make(vid, p):
    key, err, name = (db.brand(), vid), "", ""
    try:
        folder = os.path.join(db.root(), "content", vid, "images")
        os.makedirs(folder, exist_ok=True)
        n = 1
        while any(f.startswith(f"image_v{n:03d}") for f in os.listdir(folder)):  # an earlier image is never replaced
            n += 1
        name = os.path.join(folder, f"image_v{n:03d}.jpg")
        if p["kind"] == "design":
            draw(p, name)
        else:
            picture(p["picture"], name, key)
    except ValueError as e:
        err = str(e)
    except Exception as e:
        print("image:", repr(e)[:400], flush=True)
        err = "The image could not be made. Try again"
    with lock:
        try:
            if key not in making:  # stopped by the owner
                return
            if err:
                posts.keep(vid, error=err)
                return
            with db.tx():
                now = posts.load(vid)
                posts.keep(vid, error="", images={**now["images"], p["kind"]: lib.rel(name)}, made={**now["made"], p["kind"]: posts.recipe(p)})
        finally:  # only after saving, so the page never sees "ready" without the image
            making.pop(key, None)


def stop_image(vid):
    with lock:
        p = making.pop((db.brand(), vid), None)
    if p:
        processes.kill(p)


def stop_all():
    """When the app closes: ends what is making images, and the search for trends."""
    with lock:
        ps = [p for p in making.values() if p]
        making.clear()
    for p in ps:
        processes.kill(p)
    trends.stop_all()


# ---------- the designed image
def light(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (r, g, b))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    x, y = sorted((light(a), light(b)), reverse=True)
    return (x + .05) / (y + .05)


def starred(t):
    return re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", html.escape(t))


def link(path):
    """A file of this computer as a web address."""
    return pathlib.Path(path).as_uri() if os.name == "nt" else "file://" + path


def page(p):
    """The image as a web page: large words, one accent, the brand's name at the bottom."""
    b, c = brands.public(db.brand()), p["card"]
    bg, fg = b["colors"]["background"], b["colors"]["text"]
    if p["look"] == "reversed":
        bg, fg = fg, bg
    accent = b["colors"]["accent"]
    em = f"color:{accent}" if contrast(accent, bg) >= 3 else f"text-decoration:underline {accent};text-decoration-thickness:.1em;text-underline-offset:.16em"
    code = p["lang"].split("-")[0].lower()
    rtl = code in brands.RTL
    tall = 1.4 if rtl or code in ("th", "hi", "my", "km", "lo", "bn", "ta") else 1.14
    web_dir = link(os.path.join(db.HERE, "web"))
    fonts = "".join(f"@font-face{{font-family:Plex;font-weight:{w};src:url({web_dir}/fonts/plex-{s}-{w}.woff2);unicode-range:{r}}}" for w in (400, 600)
                    for s, r in (("arabic", "U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFC,U+200C-200E"), ("latin", "U+0000-00FF,U+2013-2014,U+2018-201D,U+2022,U+2026")))
    family = (f'"{b["font"]}",' if b["font"] else "") + 'Plex,"IBM Plex Sans","Noto Sans Thai","Noto Sans","Noto Sans CJK SC",sans-serif'
    logo = brands.logo()
    items = "".join(f"<li>{starred(x)}</li>" for x in c["items"]) if c["layout"] == "list" else ""
    return f"""<!DOCTYPE html><html lang="{html.escape(p['lang'])}" dir="{'rtl' if rtl else 'ltr'}"><meta charset="utf-8"><style>{fonts}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{--s:1;width:{SIZE[0]}px;height:{SIZE[1]}px;padding:96px 92px 76px;background:{bg};color:{fg};font-family:{family};display:flex;flex-direction:column;overflow:hidden}}
main{{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;overflow-wrap:break-word}}
h1{{font-weight:600;font-size:calc(var(--s)*112px);line-height:{tall};letter-spacing:{'0' if tall > 1.2 else '-.02em'};text-wrap:balance}}
em{{font-style:normal;{em}}}
p{{font-size:calc(var(--s)*50px);line-height:{max(tall, 1.4)};margin-top:calc(var(--s)*44px);text-wrap:pretty}}
.quote h1{{font-size:calc(var(--s)*120px)}}.quote p{{font-size:calc(var(--s)*40px)}}
.list{{justify-content:flex-start}}.list h1{{font-size:calc(var(--s)*92px);margin-bottom:calc(var(--s)*52px)}}.list p{{margin:0 0 calc(var(--s)*40px)}}
.number h1{{font-size:calc(var(--s)*330px);line-height:1.1;{em};white-space:nowrap}}.number h1 em{{all:unset}}.number p{{font-size:calc(var(--s)*60px)}}
ul{{list-style:none}}li{{font-size:calc(var(--s)*58px);line-height:{max(tall, 1.35)};padding:calc(var(--s)*46px) 0;border-top:2px solid color-mix(in srgb,{fg} 28%,{bg})}}
footer{{display:flex;align-items:center;justify-content:space-between;gap:40px;padding-top:44px;font-size:32px;font-weight:600}}
footer img{{height:72px;max-width:360px;object-fit:contain}}footer bdi{{font-weight:400;white-space:nowrap}}</style>
<main class="{c['layout']}"><h1>{starred(c['title'])}</h1>{f'<p>{starred(c["text"])}</p>' if c['text'] else ''}{f'<ul>{items}</ul>' if items else ''}</main>
<footer>{f'<img src="{html.escape(link(logo))}" alt="">' if logo else f'<span>{html.escape(b["name"])}</span>'}<bdi>{html.escape(b['handle'])}</bdi></footer></html>"""

FIT = """async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
  const m = document.querySelector('main'), wide = () => [...m.querySelectorAll('h1,p,li')].some(e => e.scrollWidth > e.clientWidth + 1);
  for (let s = 1; s >= .42; s -= .03) { document.body.style.setProperty('--s', s); if (m.scrollHeight <= m.clientHeight + 1 && !wide()) return s; }
  return 0; }"""


def draw(p, out):
    """Draws the card with the Chrome that is on this computer, in the background. Costs nothing."""
    from playwright.sync_api import Error, sync_playwright
    tmp = os.path.join(db.data(), f"card-{time.time_ns()}.html")
    lib.write(tmp, page(p))
    try:
        with sync_playwright() as pw:
            try:
                b = pw.chromium.launch(channel="chrome", args=os.environ.get("HUB_CHROME_ARGS", "").split())
            except Error:
                raise ValueError("Google Chrome is needed to make this image. Install it on this computer, then try again")
            try:
                pg = b.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
                pg.goto(link(tmp))
                if not pg.evaluate(FIT):
                    raise ValueError("There are too many words for one image. Make them shorter")
                pg.screenshot(path=out, type="jpeg", quality=93)
            finally:
                b.close()
    finally:
        os.remove(tmp)


# ---------- pictures made by AI: an image service with the owner's key, or else Codex with its own sign-in
SERVICE = {"base": "https://api.openai.com/v1", "model": "gpt-image-2"}


def service_file():
    return os.path.join(db.HOME, "data", "image-service.json")


def service():
    try:
        with open(service_file(), encoding="utf-8") as f:
            return {**SERVICE, "key": "", **json.load(f)}
    except (OSError, ValueError):
        return {**SERVICE, "key": ""}


def service_public():
    s = service()
    return {"base": s["base"], "model": s["model"], "set": bool(s["key"]), "codex": codex()}  # never the key itself


def save_service(d):
    s = service()
    base, model, key = (str(d.get(k) or "").strip() for k in ("base", "model", "key"))
    base = base.rstrip("/") or SERVICE["base"]
    u = urlsplit(base)
    if not (u.scheme == "https" and u.hostname or u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1")) or re.search(r"[\s\"<>@]", base):
        raise ValueError("The address must start with https://, or be on this computer")
    if not re.fullmatch(r"[\w./:-]{1,120}", model or SERVICE["model"]) or re.search(r"\s", key) or len(key) > 500:
        raise ValueError("Check the model name and the key")
    if base != s["base"] and not key:
        s["key"] = ""  # a key is never sent to another address than the one it was given for
    s.update(base=base, model=model or SERVICE["model"], key="" if d.get("forget") else key or s["key"])
    os.makedirs(os.path.dirname(service_file()), exist_ok=True)
    tmp = service_file() + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:  # only this user can read it
        json.dump(s, f)
    os.replace(tmp, service_file())


def codex():
    return bool(shutil.which("codex", path=commands.env()["PATH"]))


def can_picture():
    return bool(service()["key"]) or codex()


def picture(what, out, key):
    raw = out[:-4] + ".raw"
    try:
        if service()["key"]:
            from_service(prompts.picture(what), raw)
        else:
            from_codex(what, raw, key)
        w, h = SIZE
        if not posts.size(raw):
            raise ValueError("No picture came back. Try again, or change the description")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-frames:v", "1", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", "-q:v", "2", out],
                       check=True, timeout=60, stdin=subprocess.DEVNULL)
    finally:
        if os.path.exists(raw):
            os.remove(raw)


class Stay(urllib.request.HTTPRedirectHandler):
    """The key goes to the address the owner gave and nowhere else."""
    def redirect_request(self, *a):
        return None


def from_service(text, raw):
    s = service()
    body = {"model": s["model"], "prompt": text, "n": 1, "size": "1024x1280"}
    req = urllib.request.Request(s["base"] + "/images/generations", json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + s["key"]})
    try:
        with urllib.request.build_opener(Stay).open(req, timeout=240) as r:
            x = json.loads(r.read(80_000_000))["data"][0]
        if x.get("b64_json"):
            data = base64.b64decode(x["b64_json"])
        elif posts.web(x.get("url")):
            with urllib.request.urlopen(x["url"], timeout=60) as r:
                data = r.read(60_000_000)
        else:
            raise ValueError("No picture came back. Try again, or change the description")
    except urllib.error.HTTPError as e:
        try:
            m = str(json.loads(e.read(20000))["error"]["message"])
        except Exception:
            m = f"error {e.code}"
        raise ValueError("The image service said: " + m.replace(s["key"], "[key]")[:300])
    except (OSError, KeyError, IndexError, TypeError) as e:
        raise ValueError("The image service did not answer. Check its address in Settings") from e
    with open(raw, "wb") as f:
        f.write(data)


def from_codex(what, raw, key):
    def hold(p):
        with lock:
            if key not in making:
                return False
            making[key] = p
            return True
    commands.answer("codex", db.root(), prompts.save_picture(what, lib.rel(raw)), hold, 6 * 60, fake=os.environ.get("HUB_FAKE_PICTURE"), write=True, extra=raw)


# ---------- the owner's own picture
def own(vid, part):
    """The owner's own picture, already saved as `part`. Kept at its own shape."""
    if not posts.size(part):
        raise ValueError("This file could not be read as a picture")
    folder = os.path.join(db.root(), "content", vid, "images")
    os.makedirs(folder, exist_ok=True)
    n = 1
    while any(f.startswith(f"own_v{n:03d}") for f in os.listdir(folder)):
        n += 1
    ext = os.path.splitext(part)[1].lower()
    out = os.path.join(folder, f"own_v{n:03d}" + (ext if ext in (".jpg", ".jpeg", ".png") else ".jpg"))
    if out.endswith(ext):
        os.rename(part, out)
    else:  # not every platform takes WebP
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", part, "-frames:v", "1", "-q:v", "2", out], check=True, timeout=60, stdin=subprocess.DEVNULL)
    with db.tx():
        posts.keep(vid, kind="own", error="", images={**posts.load(vid)["images"], "own": lib.rel(out)})
