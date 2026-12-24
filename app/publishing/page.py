# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""A platform's page and the only things that may be done on it: steps, safe clicks, files, texts that are read back.

press() and tap() refuse buttons that publish, so a wrong selector cannot post by accident.
"""
import json
import os
import re
import time

import db

# Handed over by publishing.autofill, which owns them: the panel's state, its update, the picture's path, the account question.
state = tell = picture = check_account = None

LOGIN_PAGE = re.compile(r"accounts\.google\.|/login|/accounts/login|/uas/|authwall|checkpoint|/challenge", re.I)
PUBLISHES = re.compile(r"^\s*(post|post now|share|share now|publish|schedule|save|done|نشر|مشاركة|جدولة|حفظ)\s*$", re.I)
SHOW_WAIT = float(os.environ.get("HUB_TEST_SHOW", "120"))  # how long to wait for the owner to open a hidden window
LIMIT = float(os.environ.get("HUB_TEST_LIMIT", "300"))  # one platform, from start to "ready to check"; pauses do not count
NEXT = ('button:text-is("Next")', '[role=button]:text-is("Next")', '[aria-label="Next"]', 'button:text-is("التالي")', '[role=button]:text-is("التالي")', '[aria-label="التالي"]')
# for the scripts that read which account is open
ONE = "const one = a => { const s = [...new Set(a.filter(Boolean).map(x => x.toLowerCase()))]; return s.length === 1 ? s[0] : null; }, code = [...document.querySelectorAll('script:not([src]), code')].map(e => e.textContent);"


class Stop(Exception):
    """Filling cannot go on; the message tells the owner what to do."""


class Cancelled(Stop):
    """The owner pressed Stop."""


class NeedLogin(Stop):
    """The platform wants a login. That only works in a plain window: Google refuses logins while a program is connected."""


class WrongAccount(Stop):
    """Another account is open than the one this brand posts with."""


def too_long():
    return f"This took longer than {max(1, round(LIMIT / 60))} minutes, so it stopped. Check the Chrome window, then press Try again"


def full_text(c):
    return "\n\n".join(x for x in (c.get("text", "").strip(), c.get("hash", "").strip()) if x)


class Page:
    def __init__(self, page, job):
        self._p, self.job = page, job  # platform files use the methods, never the browser page itself

    def check(self):
        """Called in every wait: stop, pause and the time limit all work from here."""
        j = self.job
        if j["stop"].is_set():
            raise Cancelled("You stopped it")
        if j["pause"].is_set():
            t, was = time.time(), state.get("status")
            tell(j, status="paused", next="Paused. You can change the texts here or on the page. Press Continue when you are ready.")
            while j["pause"].is_set() and not j["stop"].is_set():
                time.sleep(.2)
            j["end"] += time.time() - t
            tell(j, status="filling" if was == "paused" else was, next="", end=j["end"])
            return self.check()
        if time.time() > j["end"]:
            raise Stop(too_long())

    def nap(self, ms=250):
        self.check()
        self._p.wait_for_timeout(ms)

    def login_wanted(self):
        """A login page, or a login form on the home page (Instagram, Facebook)."""
        if LOGIN_PAGE.search(self._p.url):
            return True
        box = self._p.locator("input[type=password]")
        return bool(box.count() and box.first.is_visible())

    def drawing(self):
        """Is Chrome really showing this page? A hidden window draws nothing, and upload boxes then never finish opening."""
        return self._p.evaluate("""() => new Promise(r => { let n = 0; const f = () => ++n > 2 ? r(true) : requestAnimationFrame(f);
          requestAnimationFrame(f); setTimeout(() => r(false), 900); })""")

    def show(self):
        """Bring the window back when it is minimized, and put this tab in front."""
        try:
            cdp = self._p.context.new_cdp_session(self._p)
            try:
                w = cdp.send("Browser.getWindowForTarget")
                if w["bounds"].get("windowState") == "minimized":
                    cdp.send("Browser.setWindowBounds", {"windowId": w["windowId"], "bounds": {"windowState": "normal"}})
            finally:
                cdp.detach()
            self._p.bring_to_front()
        except Exception as e:
            print("poster: could not bring the window forward", repr(e)[:120], flush=True)

    def awake(self):
        """Go on only while the page is being shown; otherwise ask the owner to open the window, and wait."""
        self.check()
        if self.login_wanted():
            raise NeedLogin("You are not logged in here yet")
        if self.drawing():
            return
        self.show()
        began, asked, last = time.time(), False, time.time()
        while not self.drawing():
            self.job["end"] += time.time() - last  # waiting for the owner does not use up the time limit
            last = time.time()
            self.check()
            last = max(last, time.time())  # a pause has already been added
            if self.login_wanted():
                raise NeedLogin("You are not logged in here yet")
            if time.time() > began + SHOW_WAIT:
                raise Stop("The Chrome window stayed hidden. Open it on your computer, then press Try again")
            if not asked:
                asked = True
                tell(self.job, status="waiting", next="Chrome is open on your computer, but its window is hidden. Click it so you can see it. Filling in goes on by itself.")
        tell(self.job, status="filling", next="", end=self.job["end"])

    def step(self, name, fn, must=False):
        s = {"name": name, "ok": None, "note": ""}
        state["steps"].append(s)
        try:
            self.awake()
            r = db.one("SELECT data FROM copy WHERE video=? AND piece=? AND platform=?", self.job["video"], self.job["piece"], self.job["platform"])
            if r:  # the owner may have changed a text during a pause
                self.job["copy"].clear()
                self.job["copy"].update(json.loads(r["data"]))
            for tries in range(4):
                try:
                    s["note"] = fn() or ""
                    break
                except Exception as e:  # the platform reloaded or moved the page while it was read: wait, then read again
                    if tries == 3 or not re.search(r"context was destroyed|because of a navigation|frame was detached", str(e)):
                        raise
                    self.nap(1500)
            s["ok"] = True
        except Exception as e:
            s["ok"] = False
            text = str(e)
            print("poster:", self.job["platform"], name, repr(e)[:160], "...", text[-420:].replace("\n", " "), flush=True)
            if isinstance(e, Stop):
                s["note"] = text
            elif isinstance(e, LookupError):
                s["note"] = "Not found on the page. Do this one by hand"
            elif "intercepts pointer events" in text:
                s["note"] = "A message on the page is covering it. Close that message, then do this one by hand or press Try again"
            elif "closed" in text:
                raise Stop("The Chrome tab was closed. Press Try again to start over")
            else:
                s["note"] = "The page did not react. Do this one by hand"
            if isinstance(e, (NeedLogin, Cancelled, WrongAccount)):
                raise
            if time.time() > self.job["end"]:
                raise Stop(too_long())
            if must:
                raise Stop(f"{name}: {s['note']}")
        finally:
            self.shot()

    def account(self):
        """Nothing is filled in before this: the open account must be the one this brand uses."""
        check_account(self)

    def shot(self):
        try:
            self._p.screenshot(path=picture() + ".tmp.jpg", type="jpeg", quality=55, timeout=8000)
            for wait in (.1, .3, 0):
                try:
                    os.replace(picture() + ".tmp.jpg", picture())
                    break
                except PermissionError:  # Windows: the app is sending the earlier picture just now
                    if not wait:
                        raise
                    time.sleep(wait)
            state["shot"] = time.time()
        except Exception:
            pass

    def _find(self, *sels, wait=15):
        """The first visible match of any selector."""
        end = time.time() + wait
        while True:
            for s in sels:
                loc = self._p.locator(s)
                for i in range(min(loc.count(), 8)):
                    if loc.nth(i).is_visible():
                        return loc.nth(i)
            if time.time() > end:
                raise LookupError(sels)
            self.nap()

    def press(self, *sels, wait=15):
        b = self._find(*sels, wait=wait)
        self._refuse(b)
        try:
            b.click(timeout=6000)
        except Exception:  # something lies over it: press it directly; publishing buttons were refused above
            self.check()
            b.evaluate("e => e.click()")

    def tap(self, *sels, wait=15, timeout=5000):
        """One ordinary click, with no second way if something lies over it. The only publishing word let through is on a
        menu link with an icon, which opens something: Instagram's "Post" entry."""
        b = self._find(*sels, wait=wait)
        self._refuse(b, menu=True)
        b.click(timeout=timeout)

    def _refuse(self, b, menu=False):
        """The one place that keeps the app from publishing: every click passes here first."""
        label = (b.get_attribute("aria-label") or b.inner_text(timeout=3000) or "").strip()
        if PUBLISHES.match(label) and not (menu and b.evaluate("e => e.matches('a[role=link]') && !!e.querySelector('svg[aria-label]')")):
            raise Stop(f"Stopped before the “{label}” button")

    def seen(self, *sels, wait=15):
        """Wait until one of these is visible."""
        self._find(*sels, wait=wait)

    def fill_box(self, value, *sels, wait=15):
        """Put a value in a plain box, without reading it back."""
        self._find(*sels, wait=wait).fill(value)

    def count(self, sel):
        return self._p.locator(sel).count()

    def pause(self, ms):
        """A plain wait: unlike nap() it does not look at stop, pause or the time limit."""
        self._p.wait_for_timeout(ms)

    def images(self):
        return self._p.evaluate("() => [...document.querySelectorAll('input[type=file]')].filter(e => /image|jpe?g|png/i.test(e.accept) && !/video|mp4/i.test(e.accept)).length")

    def file(self, path, kind="video", wait=20, skip=0, within=""):
        """Give the page's file box a path on this PC. Done through Chrome itself, so large videos are not copied.
        photo: any box that takes pictures; within: only inside this part of the page."""
        js = """(kind, skip, within) => { const all = (r) => [...r.querySelectorAll('*')].flatMap(e => e.shadowRoot ? [e, ...all(e.shadowRoot)] : [e]);
          const f = all(document).filter(e => e.tagName === 'INPUT' && e.type === 'file' && (!within || e.closest(within)));
          const a = e => (e.accept || '').toLowerCase(), img = e => /image|jpe?g|png/.test(a(e)), vid = e => /video|mp4/.test(a(e));
          if (kind === 'photo') return f.find(e => img(e) && !vid(e)) || f.find(img) || (within && f.find(e => !a(e))) || null;
          return (kind === 'image' ? f.filter(e => img(e) && !vid(e))[skip] : f.find(vid) || f.find(e => !img(e))) || null }"""
        cdp = self._p.context.new_cdp_session(self._p)
        try:
            end = time.time() + wait
            while True:
                o = cdp.send("Runtime.evaluate", {"expression": f"({js})('{kind}', {int(skip)}, {json.dumps(within)})"})["result"]
                if o.get("objectId"):
                    break
                if time.time() > end:
                    raise LookupError("file box")
                self.nap(300)
            cdp.send("DOM.setFileInputFiles", {"files": [path], "objectId": o["objectId"]})
        finally:
            cdp.detach()

    def attach(self, path, *sels, within=""):
        """Press the picture button. Some pages open the computer's own file window: that one is answered here, so it never shows."""
        got = []
        self._p.on("filechooser", got.append)
        try:
            self.press(*sels)
            end = time.time() + 3
            while not got and time.time() < end:
                self.nap()
            if got:
                got[0].set_files(path)
                return
        finally:
            self._p.remove_listener("filechooser", got.append)
        self.file(path, "photo", within=within)

    def write(self, text, *sels, wait=30, typed=False, prefilled=False):
        """Replace a field's text, then read it back. typed: for editors that only accept real typing (TikTok, Instagram).
        prefilled: the platform puts the file name in by itself, so wait for that first and remove it."""
        box = self._find(*sels, wait=wait)
        read = lambda: re.sub(r"\s+", "", (box.evaluate("e => e.value ?? e.innerText") or "").replace("\ufeff", ""))
        want = re.sub(r"\s+", "", text)
        if prefilled:
            end = time.time() + 12
            while not read() and time.time() < end:
                self.nap()
            self.nap(800)
        if not typed:
            try:
                box.fill(text, timeout=5000)
                self.nap(400)
                if read() == want:
                    return
            except Cancelled:
                raise
            except Exception:
                pass
        for attempt in range(3):
            for _ in range(4):  # empty it completely before typing
                self.check()
                box.evaluate("e => e.focus()")  # works even when a message on the page covers the field
                self._p.keyboard.press("ControlOrMeta+A")
                self._p.keyboard.press("Backspace")
                self.nap(350)
                if not read():
                    break
            lines = text.split("\n")
            for i, line in enumerate(lines):
                self.check()
                # a space after a hashtag closes the suggestion list, so Enter never picks a suggestion
                self._p.keyboard.insert_text(line + (" " if re.search(r"[#@]\S+$", line) else ""))
                if i < len(lines) - 1:
                    self._p.keyboard.press("Enter")
            self.nap(2500 if prefilled else 600)  # the platform may still change it after a moment
            if read() == want:
                return
        raise Stop("The text on the page is different. Check it, or copy it from the app")

    def ready(self, *sels, wait=45):
        """Wait for the upload page. Login and security pages are left to the owner."""
        end = time.time() + wait
        while time.time() < end:
            try:
                if self.login_wanted():
                    raise NeedLogin("You are not logged in here yet")
                for s in sels:
                    if self._p.locator(s).count():
                        return
            except Exception as e:  # the page is still moving to its next address
                if not re.search(r"context was destroyed|because of a navigation|frame was detached", str(e)):
                    raise
            self.nap(500)
        raise Stop("The upload page did not open as expected. Look at the Chrome window on your computer: it may be asking you something")
