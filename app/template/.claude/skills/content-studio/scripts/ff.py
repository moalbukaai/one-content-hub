"""Shared by the scripts here: run ffmpeg the same way on Linux, macOS and Windows."""
import os
import re
import subprocess
import sys

NAME = os.path.basename(sys.argv[0])
for stream in (sys.stdout, sys.stderr):  # a Windows console or pipe cannot print Arabic file names by default
    stream.reconfigure(encoding="utf-8", errors="replace")


def fail(msg, code=1):
    print(f"{NAME}: {msg}", file=sys.stderr)
    sys.exit(code)


def args(n, usage):
    """The arguments, when at least n are there and the first one is a file."""
    a = sys.argv[1:]
    if len(a) < n:
        fail(f"usage: {NAME} {usage}", 2)
    if not os.path.isfile(a[0]):
        fail(f"no such file: {a[0]}")
    return a


def run(tool, *a):
    """ffmpeg or ffprobe with an argument list, so no shell ever reads the file names. Returns (stdout, stderr)."""
    try:
        r = subprocess.run([tool, *a], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        fail(f"{tool} is not installed (not found in PATH)")
    if r.returncode:
        lines = [x.strip() for x in r.stderr.splitlines() if x.strip()]
        why = [x for x in lines if re.search(r"rror|Invalid|No such|not found", x)] or lines[-1:]
        fail(f"{tool} failed: {why[0] if why else r.returncode}")
    return r.stdout, r.stderr


def has(kind, path):
    """Whether the file has a stream of this kind: "a" sound, "v" picture."""
    return bool(run("ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=index", "-of", "csv=p=0", path)[0].strip())


def loudness(path, peak=False):
    """The summary lines of ebur128: I (and Peak)."""
    err = run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128" + ("=peak=true" if peak else ""), "-f", "null", "-")[1]
    return [x for x in err.splitlines() if re.match(r"\s+(I|Peak):", x)]
