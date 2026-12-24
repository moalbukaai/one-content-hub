# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Talking to an agent while it works. Two kinds of messages:

- add: a note for the agent that is working. It is written to a numbered file the agent reads as it goes. If the agent finishes
  without having handled a note, queue.work() opens the same conversation again and gives it the note, so none is lost.
- ask: a question. A second, read-only agent answers from the work so far, so the work itself is not disturbed.
"""
import os
import re
import threading
import time

import db
from agents import commands, prompts
from content import library as lib
from system import processes

lock = threading.Lock()
closing = set()  # (brand, job id) that is finishing: too late for a note
_asking = {}  # talk id -> process
MOST = 20  # notes for one job


def notes(job):
    return db.rows("SELECT * FROM talk WHERE job=? AND kind='add' ORDER BY n", job["id"])


def waiting(job):
    """Notes the agent has not said it handled. Marks the others as done."""
    try:
        with open(os.path.join(db.root(), prompts.note_file(job, "notes_done")), encoding="utf-8") as f:
            last = int(re.search(r"\d+", f.read(100))[0])
    except (OSError, ValueError, TypeError):
        last = 0
    db.run("UPDATE talk SET state='done' WHERE job=? AND kind='add' AND n<=? AND state!='done'", job["id"], last)
    return [t for t in notes(job) if t["state"] != "done"]


def add(job, text):
    """Leaves a note for a job that is waiting or running."""
    key = (db.brand(), job["id"])
    with lock, db.tx():
        now = db.one("SELECT status FROM jobs WHERE id=?", job["id"])
        if not now or now["status"] not in ("queued", "running") or key in closing:
            raise ValueError("The agent has just finished. Ask for the change on the finished work")
        n = len(notes(job)) + 1
        if n > MOST:
            raise ValueError("That is a lot of notes. Let the agent finish first")
        db.run("INSERT INTO talk(job,n,kind,text,state,created) VALUES(?,?,'add',?,'sent',?)", job["id"], n, text, time.time())
        full = os.path.join(db.root(), prompts.note_file(job))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        lib.write(full, "# Notes from the owner, added while you work\n\n" + "\n\n".join(f"{t['n']}. {t['text']}" for t in notes(job)) + "\n")


def close(job, handled):
    """True when no note is open (handled: all were already given to the agent), and from then on no new one is taken."""
    with lock:
        left = [t for t in waiting(job) if t["n"] > handled]
        if not left:
            closing.add((db.brand(), job["id"]))
        return left


def over(job, good):
    with lock:
        closing.discard((db.brand(), job["id"]))
        db.run("UPDATE talk SET state=? WHERE job=? AND kind='add' AND state!='done'", "done" if good else "missed", job["id"])


def ask(job, text, what, title, left):
    if db.one("SELECT 1 FROM talk WHERE job=? AND kind='ask' AND state='sent'", job["id"]):
        raise ValueError("The agent is still answering your last question")
    said, was = [], ""
    for line in lib.read(os.path.join(db.data(), "logs", f"job{job['id']}.jsonl")).splitlines()[-1500:]:
        d = commands.describe(line).strip()[:400]
        if d and d != was:
            said.append("- " + d)
            was = d
    prompt = prompts.question(job, text, what, title, left, said, notes(job))
    tid = db.run("INSERT INTO talk(job,kind,text,state,created) VALUES(?,'ask',?,'sent',?)", job["id"], text, time.time()).lastrowid
    db.thread(_ask, job, tid, prompt).start()


def _ask(job, tid, prompt):
    def hold(p):
        _asking[tid] = p
        return not commands.stopping.is_set()
    try:
        fake = os.environ.get("HUB_FAKE_CHAT")
        r, state = commands.answer(job["agent"], db.root(), prompt, hold, 240, fake=fake).strip()[:3000], "done"
    except (ValueError, OSError) as e:
        r, state = str(e)[:400], "failed"
    finally:
        _asking.pop(tid, None)
    db.run("UPDATE talk SET reply=?, state=? WHERE id=?", r or "No answer came back. Try again", state if r else "failed", tid)


def start():
    db.run("UPDATE talk SET state='failed', reply='The app restarted before the answer came' WHERE kind='ask' AND state='sent'")
    db.run("UPDATE talk SET state='missed' WHERE kind='add' AND state='sent' AND job NOT IN (SELECT id FROM jobs WHERE status IN ('queued','running'))")


def stop_all():
    for p in list(_asking.values()):
        processes.kill(p)


def public(jid):
    return db.rows("SELECT id,n,kind,text,reply,state,created FROM talk WHERE job=? ORDER BY id", jid)
