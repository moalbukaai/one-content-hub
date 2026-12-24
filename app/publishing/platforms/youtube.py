# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""YouTube: a video through Studio's upload page. It takes no image or text posts."""
import re
import time

from publishing.page import Stop, full_text

LOGIN = "https://studio.youtube.com/"
START = "https://www.youtube.com/upload"
START_POST = START
# YouTube Studio has the channel in its address
WHO = r"""() => { const m = /\/channel\/(UC[\w-]{22})/.exec(location.pathname); if (!m) return null;
      const n = document.querySelector('#entity-name'); return [m[1], n ? n.textContent.trim() : '']; }"""
CONFIRMED = (r"video (has been )?published|short (has been )?published|تم نشر (الفيديو|المقطع)", None)
CONFIRMED_POST = CONFIRMED
LINK = r"(?:youtu\.be/|/shorts/|watch\?v=)([\w-]{11})"


def link(m):
    """The post's address, from a match of LINK."""
    return f"https://www.youtube.com/watch?v={m.group(1)}"


def ab_test(p, covers):
    """YouTube's own A/B test box. Not on every account, and not for Shorts."""
    by_hand = Stop(f"Add thumbnail {' and '.join('ABC'[1:len(covers)])} yourself: press A/B testing next to the thumbnail")
    before = p.images()
    try:
        p.press('button:has-text("A/B")', '[role=button]:has-text("A/B")', 'button:has-text("Test & compare")', 'button[aria-label*="A/B" i]', wait=8)
    except LookupError:
        raise by_hand
    end = time.time() + 10
    while p.images() - before < len(covers):
        if time.time() > end:
            raise by_hand
        p.nap(300)
    for i, c in enumerate(covers):
        p.file(c, "image", skip=before + i)
        p.pause(600)
    return "Check the A/B box on the page and press Done there"


def video(p, j):
    c = j["copy"]
    p.step("Open the upload page", lambda: p.ready("input[type=file]"), must=True)
    p.account()
    p.step("Video", lambda: p.file(j["file"]), must=True)
    if c.get("title"):
        p.step("Title", lambda: p.write(c["title"][:100], "#title-textarea #textbox", wait=90))
    p.step("Description", lambda: p.write(full_text(c), "#description-textarea #textbox"))
    if j["covers"]:
        p.step("Thumbnail A", lambda: p.file(j["covers"][0], "image"))
    p.step("Audience: not made for kids", lambda: p.press('[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]'))
    if c.get("tags"):
        def tags():
            p.press("#toggle-button")
            p.fill_box(re.sub(r"\s*\n\s*", ", ", c["tags"])[:498] + ",", "#tags-container input#text-input", "#tags-container input")
        p.step("Tags", tags)
    if len(j["covers"]) > 1:
        p.step("A/B test thumbnails", lambda: ab_test(p, j["covers"]))
    return "Check everything, press Next, choose who can watch, then publish. "


post = None
