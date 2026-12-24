# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Facebook: a reel through its own page, an image or text post from the home page."""
from publishing.page import NEXT, ONE, full_text

LOGIN = "https://www.facebook.com/"
START = "https://www.facebook.com/reels/create"
START_POST = LOGIN  # image and text posts start on the home page
# Facebook: the page or profile that is acting now
WHO = r"""() => { ONE
      const ck = k => (new RegExp('(?:^|; )' + k + '=(\\d+)').exec(document.cookie) || [])[1], id = ck('i_user') || ck('c_user');
      if (!id) return null;
      for (const c of code) { const m = /"USER_ID":"(\d+)","NAME":("(?:[^"\\]|\\.)*")/.exec(c); if (m && m[1] === id) { try { return [id, JSON.parse(m[2])]; } catch {} } }
      return [id, '']; }""".replace("ONE", ONE, 1)
CONFIRMED = (r"your reel (is|has been|was) |reel (published|is being processed)|(post|reel) (is )?published|تم نشر", r"facebook\.com/(?!reels/create)")
CONFIRMED_POST = (r"your post (is now |is |was |has been )?(published|shared|posted)|\bpost (published|shared)\b|تم نشر منشورك|تمت مشاركة منشورك", None)
LINK = r"https://www\.facebook\.com/reel/\d+"


def link(m):
    """The post's address, from a match of LINK."""
    return m.group(0)


def video(p, j):
    p.step("Open the reel page", lambda: p.ready("input[type=file]"), must=True)
    p.account()
    p.step("Video", lambda: p.file(j["file"]), must=True)

    def forward():
        for _ in range(3):
            if p.count("[contenteditable=true][role=textbox]"):
                return
            p.press(*NEXT, wait=60)
            p.pause(1500)
    p.step("Go to the description", forward)
    p.step("Description", lambda: p.write(full_text(j["copy"]), '[contenteditable=true][aria-placeholder*="eel"]', "[contenteditable=true][role=textbox]"))
    return "Check that the right page or profile is selected, then publish."


def post(p, j):
    box = "[role=dialog] [contenteditable=true][role=textbox]"
    create = ('[role=button]:has-text("on your mind")', '[role=button]:has-text("بم تفكر")', '[role=button]:text-is("Create post")', '[role=button]:text-is("إنشاء منشور")')
    p.step("Open Facebook", lambda: p.ready(*create), must=True)
    p.account()

    def begin():
        p.press(*create)
        p.seen(box, wait=20)
    p.step("Start a new post", begin, must=True)
    if j["file"]:
        def photo():
            p.attach(j["file"], '[role=dialog] [aria-label="Photo/video"]', '[role=dialog] [aria-label="صورة/فيديو"]', within="[role=dialog]")
            return "Check that it shows in the post"
        p.step("Picture", photo)
    p.step("Text", lambda: p.write(full_text(j["copy"]), box))
    return "Check that the right page or profile is selected and who can see it, then post."
