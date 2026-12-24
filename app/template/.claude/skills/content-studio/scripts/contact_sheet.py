#!/usr/bin/env python3
"""Grid of evenly spaced frames from a video, for quick visual review.

Usage: python contact_sheet.py <video> <out.jpg> [cols=4] [rows=3]
"""
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the brand folder
import ff

USAGE = "<video> <out.jpg> [cols=4] [rows=3]"


def main():
    a = ff.args(2, USAGE)
    video, out = a[0], a[1]
    try:
        cols, rows = (int((a[i:i + 1] or [""])[0] or d) for i, d in ((2, 4), (3, 3)))
    except ValueError:
        ff.fail(f"usage: {ff.NAME} {USAGE}", 2)
    if not ff.has("v", video):
        ff.fail(f"no picture in {video}: it has no video stream")
    dur = ff.run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video)[0].strip()
    try:
        fps = f"{cols * rows / float(dur):.6g}"
    except (ValueError, ZeroDivisionError):
        ff.fail(f"cannot read the length of {video}")
    ff.run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", video,
           "-vf", f"fps={fps},scale=360:-2,tile={cols}x{rows}", "-frames:v", "1", out)
    print(out)


if __name__ == "__main__":
    main()
