# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""A stand-in for the AI agent, used by the tests through HUB_FAKE_AGENT and friends. It never calls anything outside this computer.

Usage: fake_agent.py job|chat|trends|picture [argument from the app], with the prompt on stdin.
A word in the owner's notes or request picks what it does:
  fake:slow=TAG      starts a child process that keeps writing fake/beat-TAG, and waits for the file fake/release-TAG
  fake:fail          ends with an error
  fake:failonce=TAG  ends with an error the first time only
  fake:nothing       ends well but writes nothing
"""
import json
import os
import re
import subprocess
import sys
import time

FAKE = os.path.join(os.environ["HUB_HOME"], "fake")
PLATFORMS = ("youtube", "tiktok", "instagram", "facebook", "linkedin")
# a child of the agent, as a render would be: a heartbeat shows the tests whether it still runs
BEAT = """import sys, time
end = time.time() + 180
n = 0
while time.time() < end:
    n += 1
    with open(sys.argv[1], 'w') as f:
        f.write(str(n))
    time.sleep(.05)
"""


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True, stdin=subprocess.DEVNULL, timeout=60)


def video(path, seconds=1, size="180x320"):
    ffmpeg("-f", "lavfi", "-i", f"color=c=teal:s={size}:d={seconds}:r=10", "-f", "lavfi", "-i", f"sine=d={seconds}",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path)


def picture(path, color="navy", codec="mjpeg"):
    ffmpeg("-f", "lavfi", "-i", f"testsrc=s=320x400:d=1,drawbox=c={color}:w=80:h=80:t=fill", "-frames:v", "1", "-c:v", codec, "-f", "image2", "-update", "1", path)


def say(text):
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": text}}), flush=True)


def behave(prompt):
    """The part that is the same for every role: waiting and failing when asked to."""
    for word, tag in re.findall(r"fake:(\w+)(?:=([\w-]+))?", prompt):
        tag = tag or "x"
        if word == "slow" and not os.path.exists(os.path.join(FAKE, "release-" + tag)):
            child = subprocess.Popen([sys.executable, "-c", BEAT, os.path.join(FAKE, "beat-" + tag)])
            say("Still working")
            end = time.time() + 180
            while not os.path.exists(os.path.join(FAKE, "release-" + tag)) and time.time() < end:
                time.sleep(.05)
            child.kill()
            child.wait()
        if word == "fail":
            sys.exit(failed())
        if word == "failonce" and not os.path.exists(os.path.join(FAKE, "failed-" + tag)):
            write(os.path.join(FAKE, "failed-" + tag), "")
            sys.exit(failed())
        if word == "nothing":
            say("I did nothing")
            sys.exit(0)


def failed():
    print(json.dumps({"type": "error", "message": "The fake agent was told to fail"}), flush=True)
    return 1


def job(a, prompt):
    notes = re.search(r"Then write (\d+) to (content/\S+?\.txt)", prompt)  # run again, for the owner's notes
    if notes:
        write(notes[2], notes[1])
    behave(prompt)
    kind, out = a["kind"], a["out"]
    n = int(re.search(r"v(\d+)", os.path.basename(out))[1])
    say("Writing files")
    if kind == "script":
        write(out, json.dumps({"title": "A fake title", "lines": [f"Hook of version {n}", "The <u>middle</u> line", "Follow for more · تابعني"],
                               "hook": 1, "ending": 1, "notes": "Check the hook"}, ensure_ascii=False))
    elif kind in ("preview", "full"):
        video(out, size="320x180" if a["wide"] else "180x320")
        if kind == "full":
            srt = re.search(r"subtitles to (content/\S+\.srt)", prompt)
            write(srt[1], "1\n00:00:00,000 --> 00:00:01,000\nzebracrossing spoken words\n")
    elif kind == "package":
        texts = {p: {"title": f"{p} title {n}", "text": f"{p} text {n}", "hash": "#a #b", "pin": "a comment", "tags": "a, b"} for p in PLATFORMS}
        write(os.path.join(out, "copy.json"), json.dumps(texts))
        for c, color in zip("ABC", ("red", "green", "yellow")):
            picture(os.path.join(out, c + ".jpg"), color)
    elif kind == "post":
        names = re.search(r"texts: one entry for each of ([\w, ]+),", prompt)[1].split(", ")
        write(out, json.dumps({"title": "A fake post", "texts": {p: {"text": f"{p} post {n}", "hash": "#x", "pin": ""} for p in names},
                               "card": {"layout": "tip", "title": f"One *idea* {n}", "text": "Short and clear", "items": []},
                               "picture": "A quiet desk in morning light"}))
    say("I made the files. Check them.")


def chat(prompt):
    last = prompt.rsplit("Owner: ", 1)[-1]
    behave(last)
    if "You are answering a question" in prompt:
        print("Half of it is done.")
    elif "You are the editor for the brand" in prompt:
        print(json.dumps({"reply": "I will write about one clear point.", "choices": ["Yes", "Change it"],
                          "post": {"brief": "One useful tip about bread", "write": "write it" in last}}))
    else:
        files = {"BRAND.md": "# Chat Bakery\n\nBread for everyone.\n"}
        print(json.dumps({"reply": "Here is a draft.", "choices": ["Looks good"], "draft": {
            "name": "Chat Bakery", "handle": "@bakery", "language": "en", "dialect": "",
            "colors": {"background": "#101010", "text": "#FFFFFF", "accent": "#FF8800"}, "summary": ["Bread videos"], "files": files}}))


def main():
    role = sys.argv[1]
    prompt = sys.stdin.buffer.read().decode("utf-8", "replace").replace("\r\n", "\n")
    a = json.loads(sys.argv[2]) if role == "job" else {}
    write(os.path.join(FAKE, "calls", f"{time.time_ns()}-{os.getpid()}.json"), json.dumps({"role": role, **a, "prompt": prompt}))
    if role == "job":
        job(a, prompt)
    elif role == "chat":
        chat(prompt)
    elif role == "trends":
        print(json.dumps({"trends": [{"title": "Ovens got smarter", "why": "New models are out", "angle": "Show what matters",
                                      "source": "Example", "url": "https://example.com/ovens", "date": "2026-01-02"},
                                     {"title": "No source", "url": "nowhere"}]}))
    elif role == "picture":
        picture(sys.argv[2], codec="png")


if __name__ == "__main__":
    main()
