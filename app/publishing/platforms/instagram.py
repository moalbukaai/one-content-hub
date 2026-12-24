# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Instagram: a reel or an image post through the Create dialog."""
import time

from content import library, posts
from publishing.page import Cancelled, NEXT, NeedLogin, ONE, Stop, full_text

LOGIN = "https://www.instagram.com/"
START = "https://www.instagram.com/"
START_POST = START
WHO = r"""() => { ONE
      const u = one([...document.querySelectorAll('a[href]')].filter(a => /^(profile|الملف الشخصي)$/i.test((a.textContent || a.getAttribute('aria-label') || '').trim())).map(a => (/^\/([\w.]+)\/$/.exec(new URL(a.href).pathname) || [])[1]))
        || one(code.map(c => (/\\?"viewer\\?":\{[^{}]*?\\?"username\\?":\\?"([\w.]+)/.exec(c) || [])[1]));
      return u ? [u, '@' + u] : null; }""".replace("ONE", ONE, 1)
CONFIRMED = (r"your (reel|post|video) has been shared|(reel|post) shared|تم(ت)? مشاركة", None)
CONFIRMED_POST = CONFIRMED
LINK = r"https://www\.instagram\.com/(?:reel|p)/[\w-]+/?"


def link(m):
    """The post's address, from a match of LINK."""
    return m.group(0)


def video(p, j):
    box = "[role=dialog] input[type=file]"
    # the side menu: "Create" opens a short list, whose "Post" entry opens the upload box (it publishes nothing)
    entry = ('a[role=link]:has(svg[aria-label="Post"])', 'a[role=link]:has(svg[aria-label="منشور"])')
    create = ('svg[aria-label="New post"]', 'svg[aria-label="Create"]', 'svg[aria-label="منشور جديد"]', 'svg[aria-label="إنشاء"]',
              'a[role=link]:has-text("Create")', '[role=button]:text-is("Create")', 'a[role=link]:has-text("إنشاء")')
    p.step("Open Instagram", lambda: p.ready(box, *create, *entry), must=True)
    p.account()

    def opened(wait):
        end = time.time() + wait
        while time.time() < end:
            if p.count(box):
                return True
            p.nap(300)
        return False

    def start():
        if opened(0.5):  # already open
            return
        for group in (entry, create, entry):
            try:
                p.tap(*group, wait=4)
            except LookupError:
                continue
            if opened(4):
                return
        raise LookupError("upload box")
    p.step("Start a new post", start, must=True)
    if j["post"]:
        p.step("Picture", lambda: p.file(j["file"], "photo", within="[role=dialog]"), must=True)
    else:
        p.step("Video", lambda: p.file(j["file"]), must=True)

    def dismiss():
        try:  # "Video posts are now shared as reels"
            p.tap('[role=dialog] button:text-is("OK")', 'button:text-is("OK")', wait=3, timeout=3000)
        except LookupError:
            pass

    def crop():
        """Instagram starts with a square. The choice is only on this first screen, before Next."""
        info = (0, *(posts.size(j["file"]) or (4, 5))) if j["post"] else library.probe(j["file"])
        size = "Original" if j["post"] else "9:16" if not info or info[2] > info[1] else "16:9" if info[1] > info[2] else "1:1"
        try:
            dismiss()
            p.tap('[role=dialog] button:has(svg[aria-label="Select crop"])', '[role=dialog] [role=button]:has(svg[aria-label="Select crop"])',
                  '[role=dialog] svg[aria-label="Select crop"]', '[role=dialog] svg[aria-label*="crop" i]', wait=60)
            p.nap(700)
            for want in (size, "Original"):
                try:
                    p.tap(f'[role=dialog] [role=button]:has-text("{want}")', f'[role=dialog] button:has-text("{want}")', f'[role=dialog] span:text-is("{want}")', wait=4, timeout=4000)
                    p.nap(700)
                    return f"Set to {want}"
                except LookupError:
                    continue
        except (Cancelled, NeedLogin):
            raise
        except Exception as e:
            print("poster: instagram crop", repr(e)[:200], flush=True)
        raise Stop(f"Instagram may show it as a square. Press the back arrow until you see Crop, then choose {size} at the bottom left")
    p.step("Picture shape" if j["post"] else "Video shape", crop)

    def forward():
        for _ in range(2):
            dismiss()
            p.press(*[f"[role=dialog] {x}" for x in NEXT], wait=90)
            p.nap(1500)
    p.step("Go to the caption", forward, must=True)
    p.step("Caption", lambda: p.write(full_text(j["copy"]), '[role=dialog] [aria-label^="Write a caption"]', "[role=dialog] [contenteditable=true][role=textbox]", "[role=dialog] [contenteditable=true]", typed=True))
    return "Check the picture and the text, then share." if j["post"] else "Go back one step to choose the cover, check the shape and the text, then share."


post = video  # one dialog for both; it looks at j["post"]
