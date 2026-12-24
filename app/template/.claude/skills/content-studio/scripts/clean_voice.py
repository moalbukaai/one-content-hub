#!/usr/bin/env python3
"""Clean a voice recording for social video: high-pass, denoise, de-ess, compress,
shorten long pauses, two-pass loudness to -14 LUFS, limit at -1.5 dBTP. Output: mono 48 kHz WAV.

Usage: python clean_voice.py <input> <output.wav> [--keep-pauses]
"""
import math
import os
import sys
import tempfile

sys.dont_write_bytecode = True  # no __pycache__ in the brand folder
import ff

PRE = "highpass=f=80,afftdn=nf=-32:tn=1,deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2"
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15:"
        "stop_periods=-1:stop_duration=0.45:stop_threshold=-45dB:stop_silence=0.3")


def main():
    a = ff.args(2, "<input> <output.wav> [--keep-pauses]")
    src, out, keep = a[0], a[1], a[2:3] == ["--keep-pauses"]
    if not ff.has("a", src):
        ff.fail(f"no sound in {src}: it has no audio stream")
    pre = PRE if keep else f"{PRE},{TRIM}"
    with tempfile.TemporaryDirectory() as folder:
        tmp = os.path.join(folder, "clean.wav")
        ff.run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", pre, "-ac", "1", "-ar", "48000", tmp)
        lines = ff.loudness(tmp)
        cur = float(lines[-1].split()[1]) if lines else -math.inf
        if not cur > -70:  # ebur128 says -70 (or -inf) when it found nothing to measure
            ff.fail(f"no sound to level in {src}: it is silent, too quiet or shorter than half a second")
        gain = f"{-14 - cur:.6g}"
        ff.run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp,
               "-af", f"volume={gain}dB,alimiter=limit=0.84:attack=3:release=50:level=false", "-ac", "1", "-ar", "48000", out)
    print("\n".join(ff.loudness(out, peak=True)))


if __name__ == "__main__":
    main()
