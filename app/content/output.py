# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Collects a finished video in output/<NNN-slug>/: video/, captions/, thumbnail/, script.md. Usage: output.py <brand folder> <video id>"""
import json
import os
import re
import shutil
import sys
import time

ROOT = os.path.abspath(sys.argv[1])
CONTENT, OUT = os.path.join(ROOT, "content"), os.path.join(ROOT, "output")
VIDEO = (".mp4", ".mov", ".webm")
made = []  # the files this run put into output/


def place(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        remove(dst)  # copying onto a link would write into the file behind it
    made.append(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def remove(p):
    """On Windows a file that is being played cannot be deleted: wait a moment, then say so."""
    for left in range(20, -1, -1):
        try:
            return os.remove(p)
        except PermissionError:
            if os.name != "nt":
                raise
            if not left:
                sys.exit("This file is open in another program. Close it and try again")
            time.sleep(.1)


def files(d, exts=None):
    if not os.path.isdir(d):
        return []
    return sorted(os.path.join(d, f) for f in os.listdir(d)
                  if os.path.isfile(os.path.join(d, f)) and (exts is None or f.lower().endswith(exts)))


def status(d):
    for name in ("feedback.md", "script.md", "brief.md"):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            m = re.search(r"^Status:\s*(.+)$", open(p, encoding="utf-8").read(), re.M)
            if m:
                return m.group(1).strip()
    return "—"


def build(slug):
    src, dst = os.path.join(CONTENT, slug), os.path.join(OUT, slug)
    num = slug.split("-")[0]
    # Remove what was made last time, and nothing else: the owner's own files stay.
    # Folders are kept: deleting one leaves open file windows showing it as empty.
    record = os.path.join(src, "dashboard", "output-files.json")
    try:
        with open(record, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = []
    for name in old:
        p = os.path.join(dst, *name.split("/"))
        if os.path.isfile(p):
            remove(p)
    made.clear()
    got = {}

    vids = files(os.path.join(src, "final"), VIDEO) + files(os.path.join(src, "shorts"), VIDEO)
    for v in vids:
        place(v, os.path.join(dst, "video", os.path.basename(v)))
    if not vids:
        prev = [p for p in files(os.path.join(src, "previews"), VIDEO)]
        if prev:
            # latest version number, with all its variants (v006.mp4 + v006_short.mp4)
            last = max(prev, key=os.path.getmtime)
            tag = re.match(r"([^_.]*v\d+)", os.path.basename(last))
            group = [p for p in prev if tag and os.path.basename(p).startswith(tag.group(1))] or [last]
            for p in group:
                stem = os.path.splitext(os.path.basename(p))[0]
                place(p, os.path.join(dst, "video", f"{num}_{stem}_preview{os.path.splitext(p)[1]}"))
            vids = group
    got["video"] = len(vids)

    for name in ("script.md", "brief.md", "transcript.md", "feedback.md"):
        p = os.path.join(src, name)
        if os.path.isfile(p):
            place(p, os.path.join(dst, name)); got[name] = 1

    caps = files(os.path.join(src, "final"), (".srt", ".vtt"))
    caps += [p for p in files(os.path.join(src, "subs"), (".srt",)) if os.path.basename(p).startswith(num)]
    caps += files(os.path.join(src, "subs", "final"), (".srt",))
    caps += [p for p in files(src, (".md",)) if os.path.basename(p).startswith("publish") and "backup" not in p]
    caps += [p for p in files(os.path.join(src, "shorts"), (".md",))]
    for p in caps:
        name = os.path.basename(p)
        if p.startswith(os.path.join(src, "shorts")):
            name = "shorts_" + name
        place(p, os.path.join(dst, "captions", name))
    got["captions"] = len(caps)

    thumbs = [p for p in files(os.path.join(src, "thumbnail"), (".png", ".jpg", ".jpeg", ".webp"))
              if "side_by_side" not in os.path.basename(p)]
    for p in thumbs:
        place(p, os.path.join(dst, "thumbnail", os.path.basename(p)))
    got["thumbnail"] = len(thumbs)

    res = 0
    for sub in ("carousel", "resources"):
        for p in files(os.path.join(src, sub)):
            place(p, os.path.join(dst, "resources", sub, os.path.basename(p))); res += 1
    got["resources"] = res

    os.makedirs(os.path.dirname(record), exist_ok=True)
    with open(record, "w", encoding="utf-8") as f:
        json.dump(sorted({os.path.relpath(p, dst).replace(os.sep, "/") for p in made} | {"README.md"}), f, ensure_ascii=False)

    for base, _, _ in os.walk(dst, topdown=False):  # folders that stayed empty
        if not os.listdir(base):
            os.rmdir(base)
    if not os.path.isdir(dst):
        return None
    lines = [f"# {slug}", "", f"Status: {status(src)}", "",
             "| Folder / file | What |", "|---|---|"]
    desc = {"video": "the video (final, or latest preview until approved)", "script.md": "script",
            "brief.md": "brief: goal, audience, angle", "transcript.md": "what is said, as cut (unscripted videos)",
            "feedback.md": "review rounds and what changed", "captions": "subtitles (.srt) + publishing captions/hashtags",
            "thumbnail": "thumbnails / covers", "resources": "supporting material (slides, guides)"}
    for k, v in desc.items():
        if got.get(k):
            lines.append(f"| {k}{'/' if '.' not in k else ''} | {v} |")
    lines += ["", "Finished files only. The app replaces the files it made here when you approve again, and leaves the files you added. Work files stay in `content/`; the app does not delete them.", ""]
    open(os.path.join(dst, "README.md"), "w", encoding="utf-8").write("\n".join(lines))
    return got


if __name__ == "__main__":
    print(build(sys.argv[2]))
