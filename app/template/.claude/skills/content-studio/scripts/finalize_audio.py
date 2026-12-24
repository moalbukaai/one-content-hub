#!/usr/bin/env python3
"""Two-pass loudnorm of a rendered video's audio to -14 LUFS / -1.5 dBTP; video stream copied untouched.

Usage: python finalize_audio.py <in.mp4> <out.mp4>
"""
import json
import math
import re
import sys

sys.dont_write_bytecode = True  # no __pycache__ in the brand folder
import ff

NORM = "loudnorm=I=-14:TP=-1.5:LRA=11"


def main():
    src, out = ff.args(2, "<in.mp4> <out.mp4>")[:2]
    if not ff.has("a", src):
        ff.fail(f"no sound in {src}: it has no audio stream")
    err = ff.run("ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", f"{NORM}:print_format=json", "-f", "null", "-")[1]
    block = re.search(r"^\{.*?^\}", err, re.M | re.S)
    if not block:
        ff.fail("ffmpeg printed no loudness measurement")
    j = json.loads(block[0])
    if not float(j["input_i"]) > -70 or not math.isfinite(float(j["target_offset"])):
        ff.fail(f"no sound to level in {src}: it is silent or too quiet")
    af = (f"{NORM}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    ff.run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-c:v", "copy",
           "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", out)
    print("\n".join(ff.loudness(out, peak=True)))


if __name__ == "__main__":
    main()
