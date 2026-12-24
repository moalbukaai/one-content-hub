# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Runs one job at a time per lane (two when two agents write the same script): adding, working, pausing and stopping them.

Contract for every agent (and for the built-in one later): a prompt goes in, named files come out.
The agent never decides that a step is approved; only the owner does, in the app.
"""
import json
import os
import subprocess
import threading
import time

import db
from agents import commands, notes, prompts, results
from content import library as lib
from system import memory, processes, studio
from system.processes import kill

wake = {"write": threading.Event(), "edit": threading.Event()}
running = {}  # (brand, job id) -> Popen
activity = {}  # (brand, job id) -> last line the agent reported
frozen = set()  # (brand, job id) paused while the owner edits
freezing = threading.Lock()


def enqueue(video, kind, request="", agent="", grp=0):
    """Adds a job. A pair such as "codex+claude" (scripts only) adds one for each agent, to run side by side."""
    agent = agent if agent in commands.AGENTS or (agent in commands.PAIRS and kind == "script") else db.app_setting("agent", "codex")
    who = agent.split("+")
    with db.tx():
        if db.one("SELECT 1 FROM jobs WHERE video=? AND status IN ('queued','running')", video):
            raise ValueError("This video already has work in progress")
        v = db.one("SELECT * FROM videos WHERE id=?", video)
        col = {"script": "script_v", "preview": "preview_v", "full": "full_v", "package": "pack_v", "post": "pack_v"}[kind]
        last = db.one("SELECT MAX(v) m FROM jobs WHERE video=? AND kind=?", video, kind)["m"] or 0
        n, jid = max(v[col], last), 0
        if v["title"] == prompts.SUGGEST:
            db.set_setting("suggest:" + video, 1)
        for a in who:
            n += 1
            while os.path.exists(results.path(results.out_paths(v, kind, n))):  # never write over an existing file
                n += 1
            jid = db.run("INSERT INTO jobs(video,kind,agent,status,request,v,created,grp) VALUES(?,?,?,'queued',?,?,?,?)",
                         video, kind, a, request, n, time.time(), grp).lastrowid
            if len(who) > 1 and not grp:
                grp = jid
                db.run("UPDATE jobs SET grp=? WHERE id=?", grp, jid)
        db.touch(video)
    wake[commands.LANE[kind]].set()
    return jid


def pause(jid, on):
    """Freeze or continue an editing agent, so the owner can edit without the agent writing over him."""
    with freezing:
        j, p = db.one("SELECT * FROM jobs WHERE id=?", jid), running.get((db.brand(), jid))
        if not j or j["status"] != "running" or commands.LANE[j["kind"]] != "edit" or not p:
            raise ValueError("This edit is not running any more")
        if on:
            frozen.add((db.brand(), jid))
            processes.pause(p, True)
        else:
            processes.pause(p, False)
            frozen.discard((db.brand(), jid))
        db.run("UPDATE jobs SET paused=? WHERE id=?", int(on), jid)
        db.touch(j["video"])


def work(job):
    jid, key = job["id"], (db.brand(), job["id"])
    v = db.one("SELECT * FROM videos WHERE id=?", job["video"])
    log, last = os.path.join(db.data(), "logs", f"job{jid}.jsonl"), os.path.join(db.data(), "logs", f"job{jid}.txt")
    note, err, timed, done = "", "", threading.Event(), threading.Event()
    edit = commands.LANE[job["kind"]] == "edit"
    try:
        results.prepare(v, job)
        cmd = commands.command(job["agent"], last, live=job["kind"] == "post")
        fake = os.environ.get("HUB_FAKE_AGENT")
        if fake:  # tests only
            cmd = [*json.loads(fake), json.dumps({"kind": job["kind"], "out": results.path(results.out_paths(v, job["kind"], job["v"])),
                                                  "wide": v["wide"], "request": job["request"]})]
        if edit:
            try:
                os.remove(results.path("content", v["id"], "dashboard", "composition.txt"))
            except OSError:
                pass
            if not fake:
                studio.start(commands.env())
        sid, given, first = "", 0, True
        while True:  # once, and again while the owner's notes are still open
            with open(log, "w" if first else "a", encoding="utf-8") as lf:
                e = commands.env()
                p = processes.start(memory.inside(cmd if first else commands.resume(cmd, job["agent"], sid) if sid and not fake else cmd, e), cwd=db.root(), env=e, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                running[key] = p
                if commands.stopping.is_set() or timed.is_set() or db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] != "running":
                    kill(p)  # stopped in the moment it was starting
                if first:
                    def clock():  # time spent paused does not count
                        left, was = commands.LIMIT[job["kind"]], time.monotonic()
                        while not done.wait(1):
                            now = time.monotonic()
                            if key not in frozen:
                                left -= now - was
                            was = now
                            if left <= 0:
                                timed.set()
                                kill(running.get(key, p))
                                return

                    threading.Thread(target=clock, daemon=True).start()
                try:
                    # without a conversation to go back to, the whole task is given again together with the notes
                    task = prompts.prompt(v, job, results.out_paths) if first or not sid else ""
                    p.stdin.write(task if first else (task and task + "\n\nThe files of this step already exist from your first pass.\n\n") + prompts.again(job, left))
                    p.stdin.close()
                except OSError:
                    pass
                for line in p.stdout:
                    lf.write(line)
                    lf.flush()
                    sid = sid or commands.session(line)
                    d = commands.describe(line).strip()
                    if d:
                        activity[key] = note = d[:1500]
                code = p.wait()
            first = False
            if code or timed.is_set() or commands.stopping.is_set() or db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] != "running":
                break
            left = notes.close(job, given)
            if not left:
                break
            given = left[-1]["n"]
        while key in frozen and not commands.stopping.is_set():  # the owner is still editing; check the result after he continues
            time.sleep(1)
        if timed.is_set():
            raise ValueError("Stopped: the agent took too long")
        if commands.stopping.is_set() or db.one("SELECT status FROM jobs WHERE id=?", jid)["status"] == "cancelled":
            return
        if code:
            raise ValueError(f"{commands.AGENTS[job['agent']]} stopped with an error. {note[:300]}".strip())
        extra = results.check(db.one("SELECT * FROM videos WHERE id=?", job["video"]), job)
        note = (lib.read(last).strip() or note) + (f"\n\n{extra}" if extra else "")
    except FileNotFoundError:
        err = f"{commands.AGENTS[job['agent']]} is not installed on this computer"
    except (ValueError, OSError) as e:
        err = str(e)
    finally:
        done.set()
        notes.over(job, not err)
        frozen.discard(key)
        running.pop(key, None)
        activity.pop(key, None)
        if edit and not commands.stopping.is_set():
            studio.stop()
        if not commands.stopping.is_set():
            with db.tx():
                db.run("UPDATE jobs SET paused=0 WHERE id=?", jid)
                db.run("UPDATE jobs SET status=?, note=?, error=?, finished=? WHERE id=? AND status='running'",
                       "failed" if err else "done", note[:4000], err[:600], time.time(), jid)
                db.touch(job["video"])


def cancel(jid):
    """Stop a job, and its partner when two agents were asked together."""
    g = db.one("SELECT grp FROM jobs WHERE id=?", jid)
    if g and g["grp"]:
        for j in db.rows("SELECT id FROM jobs WHERE grp=? AND id!=? AND status IN ('queued','running')", g["grp"], jid):
            cancel_one(j["id"])
    cancel_one(jid)


def cancel_one(jid):
    with db.tx():
        j = db.one("SELECT * FROM jobs WHERE id=?", jid)
        if not j or j["status"] not in ("queued", "running"):
            return
        db.run("UPDATE jobs SET status='cancelled', finished=? WHERE id=?", time.time(), jid)
        db.touch(j["video"])
    p = running.get((db.brand(), jid))
    with freezing:
        frozen.discard((db.brand(), jid))
        db.run("UPDATE jobs SET paused=0 WHERE id=?", jid)
        if p:
            kill(p)


def safely(job):
    try:
        work(job)
    except Exception as e:  # keep the lane alive whatever one job does
        db.run("UPDATE jobs SET status='failed', error=?, finished=? WHERE id=?", f"Unexpected problem: {e}"[:600], time.time(), job["id"])
        db.touch(job["video"])


def usual(kind, seconds=None):
    """How long this kind of work usually takes here, in seconds, from the brand's last finished jobs. None the first time.
    Editing and rendering grow with the length of the video, so those are compared by length when it is known."""
    r = db.rows("SELECT j.finished-j.started t, v.duration d FROM jobs j JOIN videos v ON v.id=j.video WHERE j.kind=? AND j.status='done' AND j.finished>j.started ORDER BY j.id DESC LIMIT 7", kind)
    if not r:
        return None
    if kind == "full" and seconds:
        same = [x["t"] * min(3, max(.33, seconds / x["d"])) for x in r if x["d"]]
        if same:
            return sorted(same)[len(same) // 2]
    return sorted(x["t"] for x in r)[len(r) // 2]


def oldest(kinds):
    """The brand whose waiting job was asked for first."""
    best = None
    for b in db.brands():
        with db.use(b):
            j = db.one(f"SELECT created FROM jobs WHERE status='queued' AND kind IN ({','.join('?' * len(kinds))}) ORDER BY id LIMIT 1", *kinds)
        if j and (best is None or j["created"] < best[0]):
            best = (j["created"], b)
    return best and best[1]


def turn(kinds):
    """Runs the next job of the brand in use."""
    with db.tx():
        job = db.one(f"SELECT * FROM jobs WHERE status='queued' AND kind IN ({','.join('?' * len(kinds))}) ORDER BY id LIMIT 1", *kinds)
        jobs = [job] if job else []
        if job and job["grp"]:  # two agents asked together run together
            jobs += db.rows("SELECT * FROM jobs WHERE status='queued' AND grp=? AND id!=?", job["grp"], job["id"])
        for j in jobs:
            db.run("UPDATE jobs SET status='running', started=? WHERE id=?", time.time(), j["id"])
    others = [db.thread(safely, j) for j in jobs[1:]]
    for t in others:
        t.start()
    if job:
        safely(job)
    for t in others:
        t.join()


def loop(lane):
    kinds = [k for k, x in commands.LANE.items() if x == lane]
    while not commands.stopping.is_set():
        b = None
        try:
            b = oldest(kinds)
            if b:
                with db.use(b):
                    turn(kinds)
        except Exception as e:  # one broken brand folder must not stop the others
            print("jobs:", b, repr(e), flush=True)
            commands.stopping.wait(5)
        if not b:
            wake[lane].wait(5)
            wake[lane].clear()


def start():
    for b in db.brands():
        with db.use(b):
            db.run("UPDATE jobs SET paused=0")
            for j in db.rows("SELECT * FROM jobs WHERE status='running'"):
                db.run("UPDATE jobs SET status='failed', error='The app restarted while this was running', finished=? WHERE id=?", time.time(), j["id"])
                db.touch(j["video"])
            notes.start()
    for lane in wake:
        threading.Thread(target=loop, args=(lane,), daemon=True, name=f"lane-{lane}").start()


def stop():
    commands.stopping.set()
    notes.stop_all()
    for p in list(running.values()):
        kill(p)
    studio.stop()
