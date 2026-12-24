# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The platforms Autofill knows, one file each. To repair one, or to add one, only its file is needed (plus its line in ALL).

A platform file has:
    LOGIN, START, START_POST   addresses: signing in, where a video starts, where an image or text post starts
    WHO                        script for the page: [id, name] of the account that is open, or null when not clear. Reads only.
                               ONE from publishing.page adds the helpers one() and code.
    CONFIRMED, CONFIRMED_POST  (words, address or None), both regular expressions: what the page shows or opens once a video,
                               or a post, went through. Only counts after the owner pressed the publishing button.
    LINK, link(m)              pattern of a post's address, and the address to record from a match of it
    video(p, j)                fills in a video, then returns what the owner still has to do
    post(p, j)                 the same for an image or text post (j["file"] is "" for text only), or None if there is none
p is a publishing.page.Page and j the job: j["file"], j["copy"] (the texts), j["covers"], j["post"].
A file works through p only (step, account, ready, press, tap, seen, file, attach, write, fill_box, images, count, nap, pause)
and never clicks by any other way: press() and tap() are what refuse the buttons that publish.
The tests' HUB_TEST_<NAME> replaces all three addresses with a fake page.
"""
import os

from publishing.platforms import facebook, instagram, linkedin, tiktok, youtube

ALL = {"youtube": youtube, "tiktok": tiktok, "instagram": instagram, "facebook": facebook, "linkedin": linkedin}


def _address(name, real):
    return os.environ.get(f"HUB_TEST_{name.upper()}", real)


LOGIN = {k: _address(k, m.LOGIN) for k, m in ALL.items()}
START = {k: _address(k, m.START) for k, m in ALL.items()}
START_POST = {k: _address(k, m.START_POST) for k, m in ALL.items()}
FILL = {k: m.video for k, m in ALL.items()}
FILL_POST = {k: m.post for k, m in ALL.items() if m.post}
