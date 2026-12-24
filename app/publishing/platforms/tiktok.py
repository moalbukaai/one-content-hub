# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""TikTok: a video or a photo post through the upload page."""
from publishing.page import ONE, Stop, full_text

LOGIN = "https://www.tiktok.com/login"
START = "https://www.tiktok.com/tiktokstudio/upload"
START_POST = START
WHO = r"""() => { ONE
      let u = null;
      for (const c of code) { try { u = u || JSON.parse(c).__DEFAULT_SCOPE__['webapp.app-context'].user.uniqueId; } catch {} }
      u = u ? u.toLowerCase() : one([...document.querySelectorAll('a[href*="/@"]')].map(a => (/\/@([\w.-]+)\/?$/.exec(new URL(a.href).pathname) || [])[1]));
      return u ? [u, '@' + u] : null; }""".replace("ONE", ONE, 1)
CONFIRMED = (r"(video|post) (has been |is being )?(uploaded|published|posted)\b|your video is being processed|تم نشر", r"tiktokstudio/content")
CONFIRMED_POST = (r"(photo|post)s? (has been |have been |is being )?(uploaded|published|posted)\b|تم نشر", r"tiktokstudio/content")
LINK = r"https://www\.tiktok\.com/@[\w.-]+/video/\d+"


def link(m):
    """The post's address, from a match of LINK."""
    return m.group(0)


def video(p, j):
    p.step("Open the upload page", lambda: p.ready("input[type=file]"), must=True)
    p.account()
    p.step("Video", lambda: p.file(j["file"]), must=True)
    p.step("Caption", lambda: p.write(full_text(j["copy"]), ".public-DraftEditor-content", ".caption-editor [contenteditable=true]", "[contenteditable=true]", wait=120, typed=True, prefilled=True))
    return "Choose the cover, check the settings, then post."


def post(p, j):
    p.step("Open the upload page", lambda: p.ready("input[type=file]"), must=True)
    p.account()

    def photo():
        for again in (False, True):
            try:
                p.file(j["file"], "photo", wait=3)
                return
            except LookupError:
                pass
            if not again:
                try:  # accounts that can post photos here have their own tab for it
                    p.press('[role=tab]:has-text("Photo")', 'button:text-is("Photos")', 'button:text-is("Photo")', '[role=tab]:has-text("صور")', wait=2)
                except LookupError:
                    break
        raise Stop("TikTok takes only videos on this page for your account. Download the image here and post it from the TikTok app on your phone")
    p.step("Picture", photo, must=True)
    p.step("Caption", lambda: p.write(full_text(j["copy"]), ".public-DraftEditor-content", ".caption-editor [contenteditable=true]", "[contenteditable=true]", wait=60, typed=True, prefilled=True))
    return "Check the settings, then post."
