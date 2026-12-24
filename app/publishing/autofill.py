# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Fills in a platform's upload page in a real Chrome window on this PC, then stops.

- Chrome uses its own profile folder. The owner logs in there once per platform, in a plain window with no automation attached.
- Before anything is filled in, the account that is open is compared with the one this brand uses. Another account: it stops.
- The page is filled and every field is read back. The owner checks it and presses Post.
- After that this only watches the page: when the owner pressed Post and the platform confirms it, the post is recorded.
- The page is only worked on through publishing.page, which refuses buttons that publish.
"""
import os
import re
import sys
import threading
import time

import db
from content import brands
from publishing import chrome, platforms
from publishing import page as safe
from publishing.page import Cancelled, NeedLogin, Page, Stop, WrongAccount

if os.name == "nt":  # a console or log file there may not know Arabic; a print must never stop the work
    for out in (sys.stdout, sys.stderr):
        if hasattr(out, "reconfigure"):
            out.reconfigure(errors="backslashreplace")


def profile():
    """One Chrome profile per brand, so each keeps its own logins."""
    return os.path.join(db.HOME, "data", "browsers", db.brand())  # outside the brand folder, which may be shared


def picture():
    return os.path.join(db.data(), "post.jpg")


LOGIN, FILL = platforms.LOGIN, platforms.FILL  # the server asks which platforms there are
UNSURE_AFTER = float(os.environ.get("HUB_TEST_UNSURE", "120"))  # seconds after pressing Post without a confirmation
WATCH = 3 * 3600
youtube_until = 0  # after a YouTube page was filled, the channel feed is read more often until then
lock = threading.Lock()
state = {"active": False}
current = {}  # the job being filled in


WHO_WAIT = float(os.environ.get("HUB_TEST_WHO", "12"))  # how long the page may take to show its account
ANSWER_WAIT = 1800  # how long to wait for the owner's yes


def who(page, platform):
    """The open account as {"id", "name"}, or None."""
    r = page.evaluate(platforms.ALL[platform].WHO)
    if not isinstance(r, list) or not re.fullmatch(r"[^\s\"<>]{1,120}", str(r[0])):
        return None
    return {"id": str(r[0]), "name": re.sub(r"\s+", " ", str(r[1] or "")).strip()[:120]}


def called(a):
    return a["name"] or a["id"]


# ---------- the Chrome window
def owner_pid():
    return chrome.owner_pid(profile())


def close():
    chrome.close(profile())


def launch(url, debug):
    try:
        chrome.launch(profile(), url, debug)
    except chrome.Failed as e:
        raise Stop(str(e))


def port():
    return chrome.port(profile())


def login(platform):
    """A normal Chrome window for signing in. Nothing is connected to it and nothing is read from it."""
    with lock:
        if state["active"]:
            raise Stop("A page is being filled in right now. Wait for it to finish")
        close()
        state.clear()
        state["active"] = False
        launch(LOGIN[platform], False)


# ---------- the account question
def check_account(p):
    """Nothing is filled in before this: the open account must be the one this brand uses."""
    k = p.job["platform"]

    def compare():
        saved, found, end = brands.account(k), None, time.time() + WHO_WAIT
        while not found and time.time() < end:
            found = who(p._p, k)
            if not found:
                p.nap(500)
        if found and saved:
            if found["id"] != saved["id"]:
                a, b = called(saved), called(found)
                if a == b:  # two pages with the same name
                    a, b = f"{a} ({saved['id']})", f"{b} ({found['id']})"
                raise WrongAccount(f"This brand uses {a}, but Chrome is logged in as {b}. Nothing was filled in. Switch the account in Chrome, then press Try again")
            if found["name"] and found["name"] != saved["name"]:
                brands.set_account(k, found)
            return called(found)
        # the first time, or the page does not show whose it is: the owner decides
        p.job["yes"].clear()
        tell(p.job, status="account", next="", account={"found": found and called(found), "saved": saved and called(saved)})
        began = last = time.time()
        while not p.job["yes"].is_set():
            p.nap(300)
            p.job["end"] += time.time() - last  # the owner's time does not use up the limit
            last = time.time()
            if last > began + ANSWER_WAIT:
                raise WrongAccount("Nobody confirmed the account, so it stopped. Press Try again")
        if found:
            again = who(p._p, k)  # it may have been switched while the question was open
            if again and again["id"] != found["id"]:
                raise WrongAccount("The account in Chrome changed. Press Try again")
            brands.set_account(k, found)
        tell(p.job, status="filling", account=None, end=p.job["end"])
        return called(found) if found else "Checked by you"
    p.step("Account", compare, must=True)


def tell(job, **kw):
    """Update the panel, unless the owner has started filling in another page since."""
    if state.get("id") == job["id"]:
        state.update(kw)


def record(job, url):
    """The same record the owner would make by hand."""
    with db.tx():
        db.run("INSERT OR REPLACE INTO posts VALUES(?,?,?,'posted',?,?)", job["video"], job["piece"], job["platform"], time.time(), url)
        db.touch(job["video"])


# Remembers the last publishing button the owner pressed on this page. Changes nothing on the page itself.
LISTEN = """(pattern) => {
  if (!window.__vsListening) {
    window.__vsListening = true;
    const re = new RegExp(pattern, 'i');
    document.addEventListener('click', e => {
      for (const n of e.composedPath().slice(0, 8)) {
        const t = n.getAttribute ? (n.getAttribute('aria-label') || n.innerText || '') : '';
        if (t && re.test(t.trim())) { sessionStorage.setItem('vsPressed', JSON.stringify([t.trim(), Date.now()])); break; }
      }
    }, true);
  }
  const p = JSON.parse(sessionStorage.getItem('vsPressed') || 'null');
  return [p ? p[0] : '', p ? p[1] : 0, location.href, (document.body ? document.body.innerText : '').slice(0, 150000), [...document.querySelectorAll('a[href]')].map(a => a.href).slice(-400)];
}"""
PRESSED = r"^(post|post now|share|share now|publish|schedule|نشر|مشاركة|جدولة)$"


def watch(page, job):
    """Wait for the owner's own Post click and the platform's confirmation. Looks only; never clicks or types."""
    global youtube_until
    k = job["platform"]
    if k == "youtube":
        youtube_until = time.time() + WATCH
    site = platforms.ALL[k]
    words, place = site.CONFIRMED_POST if job["post"] else site.CONFIRMED
    end, seen_before, asked, start_url = time.time() + WATCH, False, 0, page.url
    try:
        page.evaluate("() => sessionStorage.removeItem('vsPressed')")
    except Exception:
        pass
    while time.time() < end and not page.is_closed():
        try:
            label, at, url, text, links = page.evaluate(LISTEN, PRESSED)
        except Exception:  # the page is changing, or the window was closed
            if page.is_closed() or not owner_pid():
                return
            time.sleep(1)
            continue
        said = bool(re.search(words, text, re.I)) or bool(place and url != start_url and re.search(place, url))
        if not at:
            seen_before = said
        elif re.match(r"schedule|جدولة", label, re.I):
            if asked != at:
                asked = at
                tell(job, status="scheduled", next="You scheduled this one. Press Record by hand and enter the date, so it shows in your calendar.")
        elif said and not seen_before:
            # a feed is full of other people's links, so a post is recorded without one
            m = None if job["post"] else next((m for m in (re.search(site.LINK, x) for x in [url, *links[::-1]]) if m), None)
            link = site.link(m) if m else ""
            record(job, link)
            tell(job, status="posted", next="Recorded in the app. You can close Chrome now, or fill in the next platform.")
            return
        elif time.time() - at / 1000 > UNSURE_AFTER and asked != at:
            asked = at
            tell(job, status="unsure", next="You pressed the button, but the page did not show a confirmation yet. If it did post, press Record by hand.")
        page.wait_for_timeout(1200)


def name_of(page):
    try:
        return page.evaluate("() => window.name")
    except Exception:
        return ""


def control(what):
    """Stop, pause or continue the page that is being filled in."""
    j = current.get("job")
    if not j or not state.get("active"):
        raise Stop("Nothing is being filled in right now")
    if what == "stop":
        j["stop"].set()
        tell(j, status="stopping", next="Stopping.")
    elif what == "account":
        if state.get("status") != "account":
            raise Stop("There is no account to confirm right now")
        j["yes"].set()
    elif what == "pause":
        j["pause"].set()
    else:
        j["pause"].clear()


def rescue(job):
    """Last resort: a page that stopped answering must never block the app."""
    while state.get("id") == job["id"] and state.get("active"):
        late = time.time() - job["end"]
        if late > 60 and not job["pause"].is_set() or job["stop"].is_set() and time.time() - job.setdefault("asked", time.time()) > 30:
            job["stop"].set()
            tell(job, status="stopped", active=False, error="Chrome stopped answering. Press Close Chrome, then Try again")
            return
        time.sleep(1)


def run(job):
    from playwright.sync_api import sync_playwright
    try:
        if not (owner_pid() and port()):  # a window from an earlier page stays open; this one gets its own tab
            close()
            launch("about:blank", True)
        with sync_playwright() as pw:
            browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port()}", timeout=20000)
            mark = "one-content-hub|" + "|".join((job["video"], job["piece"], job["platform"]))
            page = None
            for old in browser.contexts[0].pages:
                if old.url == "about:blank":
                    page = page or old  # use Chrome's own first tab instead of leaving it empty
                elif name_of(old) == mark:
                    old.close()  # an earlier try of this same post
            page = page or browser.contexts[0].new_page()
            page.set_default_timeout(15000)
            p = Page(page, job)
            try:
                p.check()
                try:
                    page.goto((platforms.START_POST if job["post"] else platforms.START)[job["platform"]], wait_until="domcontentloaded", timeout=45000)
                except Exception as e:
                    print("poster: opening", job["platform"], repr(e)[:200], flush=True)
                    raise Stop(f"{job['platform'].capitalize()} did not open. Check the internet connection on your computer, then press Try again")
                page.evaluate("m => { window.name = m }", mark)
                tell(job, status="filling")
                done = (platforms.FILL_POST if job["post"] else FILL)[job["platform"]](p, job)
                page.bring_to_front()
                p.shot()
                tell(job, status="review", active=False, next=done)
            except Exception:
                p.shot()
                raise
            try:
                watch(page, job)
            except Exception as e:  # the tab or window was closed: nothing to record, and the panel may already show another page
                print("poster: stopped watching", job["platform"], repr(e)[:120], flush=True)
        # leaving the block drops the connection; the window stays open for the owner
    except NeedLogin:
        try:
            close()
            launch(LOGIN[job["platform"]], False)
            tell(job, status="login", error="", next="A normal Chrome window just opened on your computer. Log in there, close that window, then press Autofill again. You only do this once.")
        except Exception as e:
            tell(job, status="stopped", error=str(e) if isinstance(e, Stop) else "The login window did not open. Use Log in on the Brand page")
    except Cancelled:
        tell(job, status="cancelled", error="", next="You stopped it. The Chrome window is still open, and nothing was posted.")
    except Stop as e:
        tell(job, status="stopped", error=str(e))
    except Exception as e:
        print("poster:", repr(e)[:500], flush=True)
        tell(job, status="stopped", error="Something unexpected happened. Look at the Chrome window on your computer, or press Try again")
    finally:
        tell(job, active=False)


def start(video, piece, platform, copy, file, covers, post=False):
    """post: an image or text post; file is then its picture, or "" for text only."""
    with lock:
        if state["active"]:
            raise Stop("Another page is being filled in right now. Wait for it to finish")
        try:
            os.remove(picture())
        except OSError:
            pass
        state.clear()
        jid = time.time_ns()
        state.update(id=jid, brand=db.brand(), active=True, status="opening", video=video, piece=piece, platform=platform, steps=[], shot=0, error="", next="", file=os.path.basename(file))
    full = lambda f: os.path.normpath(os.path.join(db.root(), f))  # Chrome on Windows wants one kind of slash
    job = {"id": jid, "video": video, "piece": piece, "platform": platform, "copy": copy, "post": post, "file": file and full(file), "covers": [full(c) for c in covers],
           "stop": threading.Event(), "pause": threading.Event(), "yes": threading.Event(), "end": time.time() + safe.LIMIT}
    current["job"] = job
    state.update(began=time.time(), end=job["end"])
    db.thread(rescue, job, name="rescue").start()
    db.thread(run, job, name="poster").start()


def finish():
    """Close the Chrome window when the owner is done with it."""
    with lock:
        if state["active"]:
            raise Stop("Wait until the page is filled in")
        close()
        state.clear()
        state["active"] = False


safe.state, safe.tell, safe.picture, safe.check_account = state, tell, picture, check_account
