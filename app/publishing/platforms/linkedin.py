# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""LinkedIn: a video, image or text post from the feed."""
from publishing.page import NEXT, ONE, full_text

LOGIN = "https://www.linkedin.com/login"
START = "https://www.linkedin.com/feed/?shareActive=true"
START_POST = START
WHO = r"""() => { ONE
      const u = one(code.filter(c => c.includes('"plainId"')).map(c => { const s = [...new Set([...c.matchAll(/"publicIdentifier":"([^"]+)"/g)].map(m => m[1]))]; return s.length === 1 ? s[0] : ''; }))
        || one([...document.querySelectorAll('.feed-identity-module a[href*="/in/"], [class*="profile-card"] a[href*="/in/"]')].map(a => (/\/in\/([^/]+)/.exec(new URL(a.href).pathname) || [])[1]));
      return u ? [u, 'linkedin.com/in/' + decodeURIComponent(u)] : null; }""".replace("ONE", ONE, 1)
CONFIRMED = (r"post successful|your post (was|is|has been) (shared|posted|live)|تم النشر|تم نشر", None)
CONFIRMED_POST = CONFIRMED
LINK = r"https://www\.linkedin\.com/feed/update/[\w:%-]+"


def link(m):
    """The post's address, from a match of LINK."""
    return m.group(0)


def video(p, j):
    p.step("Open a new post", lambda: p.ready(".ql-editor", "[role=dialog] [contenteditable=true]", 'button:has-text("Start a post")'), must=True)
    p.account()

    def media():
        if not p.count(".ql-editor, [role=dialog] [contenteditable=true]"):
            p.press('button:has-text("Start a post")')
        p.press('[aria-label="Add media"]', 'button[aria-label*="media" i]')
        p.file(j["file"])
        p.press(*NEXT, wait=120)
    p.step("Video", media, must=True)
    p.step("Text", lambda: p.write(full_text(j["copy"]), ".ql-editor", "[role=dialog] [contenteditable=true]"))
    return "Check who can see it, then post."


def post(p, j):
    box = (".ql-editor", "[role=dialog] [contenteditable=true]")
    p.step("Open a new post", lambda: p.ready(*box, 'button:has-text("Start a post")'), must=True)
    p.account()

    def begin():
        try:
            p.seen(*box, wait=2)  # already open
        except LookupError:
            p.press('button:has-text("Start a post")')
            p.seen(*box, wait=20)
    p.step("Start a new post", begin, must=True)
    if j["file"]:
        def photo():
            p.attach(j["file"], '[aria-label="Add media"]', 'button[aria-label*="media" i]')
            p.press(*NEXT, wait=60)
        p.step("Picture", photo)
    p.step("Text", lambda: p.write(full_text(j["copy"]), *box))
    return "Check who can see it, then post."
