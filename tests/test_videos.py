# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The life of a video, from an idea to the posted result, and everything the owner can do while the agent works."""
import os
import time
import unittest
from urllib.parse import quote

from hub import HubCase, clip, wait, in_parallel

load_tests = in_parallel(__name__)


class VideoLife(HubCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.brand, cls.clip = cls.new_brand(), clip(2)

    def test_from_idea_to_approved_package_and_back(self):
        idea = self.post("/api/videos", {"mode": "idea", "title": "Sourdough at home", "due": time.time() + 86400 * 3, "shape": "vertical", "note": "keep it short"})["id"]
        self.assertIn(idea, [r["id"] for r in self.get("/api/plan")["rows"]])
        self.post(f"/api/videos/{quote(idea)}/approve", status=409)
        vid = self.post(f"/api/videos/{quote(idea)}/begin", {"note": "with one tip"})["id"]
        self.assertRegex(vid, r"^\d{3}-sourdough-at-home$")
        self.assertNotIn(idea, [r["id"] for r in self.get("/api/plan")["rows"]])

        # the script
        d = self.done(vid)
        self.assertEqual((d["stage"], d["script_v"], d["status"], d["title"]), (0, 1, "pending", "Sourdough at home"))
        self.assertEqual(d["lines"][1], "The <u>middle</u> line")
        self.assertIn("تابعني", d["lines"][2])
        self.assertIn("keep it short\nwith one tip", self.calls()[-1]["prompt"])
        lines = ["My own first line", "Words with <u>my face</u> <b>bold</b>", "   "]
        self.put(f"/api/videos/{vid}/script", {"lines": lines})
        self.assertEqual(self.video(vid)["lines"], ["My own first line", "Words with <u>my face</u> bold"])
        self.post(f"/api/videos/{vid}/approve", {"stage": 0, "v": 9}, status=409)
        self.approve(vid)
        script = self.read("content", vid, "script.md")
        self.assertIn("1. My own first line\n2. Words with <u>my face</u> bold", script)
        self.assertIn("vertical 9:16", script)

        # going back a step, and approving again keeps the earlier file
        self.post(f"/api/videos/{vid}/back", {"stage": 0})
        self.assertEqual(self.video(vid)["stage"], 0)
        self.put(f"/api/videos/{vid}/script", {"lines": ["A second go · مرة تانية"]})
        self.approve(vid)
        self.assertIn("مرة تانية", self.read("content", vid, "script.md"))
        self.assertEqual(self.read("content", vid, "script.v001.md"), script)
        self.put(f"/api/videos/{vid}/script", {"lines": ["Edited after approval"]})
        self.post(f"/api/videos/{vid}/script-file")
        self.assertIn("Edited after approval", self.read("content", vid, "script.md"))
        self.assertIn("مرة تانية", self.read("content", vid, "script.v002.md"))

        # the recording
        self.post(f"/api/videos/{vid}/start", status=409)
        self.upload(vid, "me talking.mp4", self.clip)
        self.patch(vid, {"edit_note": "cut the start"})
        self.post(f"/api/videos/{vid}/start")
        d = self.done(vid)
        self.assertEqual((d["stage"], d["preview_v"]), (2, 1))
        self.assertIn("cut the start", self.calls()[-1]["prompt"])
        self.assertEqual(self.hub.request("GET", f"/media/{self.brand}/{d['preview']}")[0], 200)

        # the preview, a change to it, then the full video
        self.post(f"/api/videos/{vid}/ask", {"step": 2, "text": "zoom in more"})
        d = self.done(vid)
        self.assertEqual((d["stage"], d["preview_v"]), (2, 2))
        self.assertIn("CHANGE THE OWNER ASKED FOR:\nzoom in more", self.calls()[-1]["prompt"])
        self.assertTrue(os.path.isfile(self.path("content", vid, "previews", "preview_v001.mp4")))
        self.approve(vid)
        d = self.done(vid)
        self.assertEqual((d["stage"], d["full_v"]), (3, 1))

        # captions and covers, and the output folder
        self.approve(vid)
        d = self.done(vid)
        self.assertEqual((d["stage"], d["pack_v"], len(d["covers"])), (4, 1, 3))
        base = f"{vid[:3]}_{vid[4:]}"
        self.assertTrue(os.path.isfile(self.path("output", vid, "video", base + "_9x16.mp4")))
        self.assertTrue(os.path.isfile(self.path("content", vid, "final", base + "_9x16.mp4")))
        self.assertEqual({c for c in d["pieces"][0]["copy"]}, {"youtube", "tiktok", "instagram", "facebook", "linkedin"})
        self.put(f"/api/videos/{vid}/copy", {"piece": "Main", "platform": "youtube", "data": {"title": "My title", "other": "no"}})
        self.put(f"/api/videos/{vid}/copy", {"piece": "Main", "platform": "nowhere", "data": {}}, status=404)
        self.post(f"/api/videos/{vid}/ask", {"text": "shorter texts"})
        d = self.done(vid)
        self.assertEqual(d["pack_v"], 2)
        self.assertEqual(d["pieces"][0]["copy"]["youtube"]["title"], "youtube title 2")
        self.put(f"/api/videos/{vid}/copy", {"piece": "Main", "platform": "youtube", "data": {"title": "My title"}})
        self.approve(vid)
        d = self.video(vid)
        self.assertEqual((d["stage"], d["status"]), (5, "ready"))
        self.assertIn("My title", self.read("content", vid, "publish.md"))
        self.assertIn("My title", self.read("output", vid, "captions", "publish.md"))
        self.assertEqual(sorted(os.listdir(self.path("output", vid, "thumbnail"))), [f"{vid[:3]}_cover_{c}.jpg" for c in "ABC"])
        self.assertTrue(os.listdir(self.path("output", vid, "captions")))
        self.assertIn("script.md", os.listdir(self.path("output", vid)))
        mine = next(f for f in self.get("/api/files") if f["id"] == vid)
        self.assertEqual((len(mine["videos"]), len(mine["covers"])), (1, 3))
        status, head, data = self.hub.request("GET", f"/media/{self.brand}/{mine['videos'][0]}", headers={"Range": "bytes=0-99"})
        self.assertEqual((status, len(data)), (206, 100))

        # thumbnails chosen, then recorded as posted
        covers = [mine["covers"][1], "", mine["covers"][0]]
        self.put(f"/api/videos/{vid}/covers", {"piece": "Main", "platform": "youtube", "covers": covers})
        self.assertEqual(self.video(vid)["picks"], {"Main|youtube": covers})
        self.put(f"/api/videos/{vid}/covers", {"piece": "Main", "platform": "youtube", "covers": ["output/x.jpg"]}, status=422)
        self.post(f"/api/videos/{vid}/fill", {"piece": "Main", "platform": "youtube", "file": "output/none.mp4"}, status=422)
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "scheduled", "at": time.time() + 3600})
        self.assertEqual(self.video(vid)["status"], "scheduled")
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "posted", "at": time.time(), "url": "http://bad"}, status=422)
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "posted", "at": time.time(), "url": "https://youtu.be/abcdefghijk"})
        home = self.get(f"/api/home?since={time.time() - 86400}&until={time.time() + 86400}&platform=youtube&status=posted")
        self.assertEqual([r["id"] for r in home["rows"]], [vid])
        self.assertEqual(home["bars"][0]["status"], "posted")
        cal = self.get(f"/api/calendar?since={time.time() - 86400}&until={time.time() + 86400}")
        self.assertIn((vid, "posted"), [(e["id"], e["s"]) for e in cal])

        # search finds the words of the post texts
        self.assertEqual(self.get("/api/home?q=youtube+text")["rows"][0]["id"], vid)

        # reopening an approved step keeps everything made after it
        self.post(f"/api/videos/{vid}/back", {"stage": 3})
        d = self.video(vid)
        self.assertEqual((d["stage"], d["full_v"], d["pack_v"]), (3, 1, 2))
        self.post(f"/api/videos/{vid}/back", {"stage": 4}, status=409)
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "none"})
        self.assertEqual(self.video(vid)["posts"], [])

    def patch(self, vid, body, **more):
        return self.api("PATCH", f"/api/videos/{quote(vid)}", body, **more)

    def test_change_the_basics_of_a_video(self):
        idea = self.post("/api/videos", {"mode": "idea", "title": "An idea to drop"})["id"]
        self.patch(idea, {"title": "A better name", "note": "why", "due": time.time() + 9e4})
        row = next(r for r in self.get("/api/plan")["rows"] if r["id"] == idea)
        self.assertEqual((row["title"], row["note"]), ("A better name", "why"))
        self.patch(idea, {"title": " "}, status=422)
        self.patch(idea, {"due": "soon"}, status=422)
        self.api("DELETE", "/api/videos/" + idea)
        self.get("/api/videos/" + idea, status=404)
        self.post("/api/videos", {"title": ""}, status=422)

    def test_recording_rules(self):
        vid = self.new_video("My own recording", mode="upload")
        d = self.video(vid)
        self.assertEqual((d["stage"], d["skip_script"], d["jobs"]), (1, 1, []))
        self.api("DELETE", "/api/videos/" + vid, status=409)  # only ideas and posts can be removed
        self.upload(vid, "notes.txt", b"hello", status=415)
        self.upload(vid, "broken.mp4", b"not a video", status=415)
        self.upload(vid, "empty.mp4", b"", status=400)
        self.post(f"/api/videos/{vid}/start", status=409)
        self.upload(vid, "me.mp4", self.clip)
        self.upload(vid, "screen capture.mp4", self.clip)
        self.upload(vid, "me.mp4", self.clip)
        r = self.video(vid)["recordings"]
        self.assertEqual([x["label"] for x in r], ["face", "screen", "other"])
        self.assertEqual([x["file"] for x in r], [f"input/{vid}.mp4", f"input/{vid}_2.mp4", f"input/{vid}_3.mp4"])
        self.assertEqual([x["size"] for x in r], [len(self.clip)] * 3)
        self.assertEqual([f for f in os.listdir(self.path("input")) if ".part" in f], [])
        self.api("PATCH", f"/api/videos/{vid}/recording", {"file": r[2]["file"], "label": "take"})
        self.api("PATCH", f"/api/videos/{vid}/recording", {"file": r[2]["file"], "label": "nonsense"}, status=404)
        self.api("DELETE", f"/api/videos/{vid}/recording?file={quote(r[1]['file'])}")
        self.assertEqual([x["label"] for x in self.video(vid)["recordings"]], ["face", "take"])
        self.assertTrue(os.path.isfile(self.path(r[1]["file"])), "removing from the list keeps the file")

    def test_a_cut_off_upload_leaves_nothing_and_can_be_sent_again(self):
        import socket
        vid = self.new_video("Cut off", mode="upload")
        with socket.create_connection(("127.0.0.1", self.hub.port), 10) as s:
            s.sendall((f"PUT /api/videos/{vid}/recording?name=a.mp4 HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Hub: 1\r\nX-Brand: {self.brand}\r\n"
                       f"Content-Length: {len(self.clip)}\r\n\r\n").encode() + self.clip[:2000])
        time.sleep(.5)
        wait(lambda: not [f for f in os.listdir(self.path("input")) if vid in f], 10, "the half file to go")
        self.assertEqual(self.video(vid)["recordings"], [])
        self.upload(vid, "a.mp4", self.clip)
        self.assertEqual(len(self.video(vid)["recordings"]), 1)

    def test_a_change_to_an_approved_script(self):
        vid = self.new_video("Ask later")
        self.done(vid)
        self.approve(vid)
        self.post(f"/api/videos/{vid}/ask", {"text": ""}, status=422)
        self.post(f"/api/videos/{vid}/ask", {"text": "no"}, status=409)  # nothing to change while waiting for the recording
        self.post(f"/api/videos/{vid}/ask", {"step": 0, "text": "a stronger hook"})
        d = self.done(vid)
        self.assertEqual((d["script_v"], d["lines"][0]), (2, "Hook of version 2"))
        self.assertIn("a stronger hook", d["jobs"][0]["request"])

    def test_two_agents_write_and_the_owner_chooses(self):
        vid = self.new_video("Two writers", agent="codex+claude")
        d = wait(lambda: (x := self.video(vid))["compare"] and x, 40, "both scripts")
        self.assertEqual([c["agent"] for c in d["compare"]], ["Codex", "Claude Code"])
        self.assertEqual(sorted(c["v"] for c in d["compare"]), [1, 2])
        self.assertEqual(d["compare"][0]["parts"], [1, 1])
        self.approve(vid, status=409)
        self.post(f"/api/videos/{vid}/use", {"v": 7}, status=409)
        self.post(f"/api/videos/{vid}/use", {"v": 2})
        d = self.video(vid)
        self.assertEqual((d["script_v"], d["compare"], d["writer"]), (3, None, "Claude Code"))
        self.approve(vid)

    def test_a_suggested_topic_gets_the_agents_title(self):
        vid = self.post("/api/videos", {"mode": "suggest"})["id"]
        self.assertEqual(self.done(vid)["title"], "A fake title")

    def test_a_failing_agent_and_one_that_writes_nothing(self):
        vid = self.new_video("Will fail", note="fake:fail")
        d = self.done(vid, "failed")
        self.assertIn("The fake agent was told to fail", d["jobs"][0]["error"])
        self.assertEqual((d["next"], d["lines"]), ("Stopped: needs your attention", []))
        self.approve(vid, status=409)

        vid = self.new_video("Will write nothing", note="fake:nothing")
        self.assertIn("without writing a usable script", self.done(vid, "failed")["jobs"][0]["error"])

        vid = self.new_video("Fails once", note="fake:failonce=once")
        d = self.done(vid, "failed")
        self.post(f"/api/jobs/{d['jobs'][0]['id']}/retry")
        self.assertEqual(self.done(vid)["script_v"], 2)
        self.post(f"/api/jobs/{self.video(vid)['jobs'][0]['id']}/retry", status=409)


class WhileWorking(HubCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.brand, cls.clip = cls.new_brand(), clip(2)

    def running(self, vid, tag):
        self.addCleanup(self.release, tag)  # a failed test must not leave the other tests waiting
        d = wait(lambda: self.beat(tag) and self.video(vid), 30, "the agent to start")
        self.assertEqual((d["status"], d["jobs"][0]["status"]), ("process", "running"))
        return d["jobs"][0]["id"]

    def test_notes_questions_and_a_waiting_job(self):
        vid = self.new_video("Notes", note="fake:slow=notes")
        jid = self.running(vid, "notes")
        other = self.new_video("Waits its turn")
        self.assertEqual(self.video(other)["jobs"][0]["status"], "queued")
        self.assertIn("waiting its turn", self.video(other)["next"])
        self.post(f"/api/videos/{vid}/ask", {"text": "x"}, status=409)  # one job at a time for a video
        self.put(f"/api/videos/{vid}/script", {"lines": ["no"]}, status=409)
        self.approve(vid, status=409)
        self.post(f"/api/brands/{self.brand}/archive", status=409)
        now = self.get("/api/now")
        self.assertEqual({(j["video"], j["status"], j["brand"]) for j in now["jobs"] if j["video"] in (vid, other)},
                         {(vid, "running", self.brand), (other, "queued", self.brand)})

        self.post(f"/api/jobs/{jid}/talk", {"kind": "add", "text": ""}, status=422)
        self.post(f"/api/jobs/{jid}/talk", {"kind": "add", "text": "Make it warmer"})
        self.assertIn("1. Make it warmer", self.read("content", vid, "dashboard", f"notes_job{jid}.md"))
        self.post(f"/api/jobs/{jid}/talk", {"kind": "ask", "text": "How far are you?"})
        talk = wait(lambda: [t for t in self.video(vid)["jobs"][0]["talk"] if t["kind"] == "ask" and t["state"] == "done"], 30, "the answer")
        self.assertEqual(talk[0]["reply"], "Half of it is done.")
        self.release("notes")
        self.assertEqual(self.done(vid)["jobs"][0]["id"], jid)
        again = [c for c in self.calls() if "Make it warmer" in c["prompt"]]
        self.assertEqual(len(again), 1, "the unhandled note is given to the agent again")
        self.assertEqual(self.read("content", vid, "dashboard", f"notes_done_job{jid}.txt"), "1")
        self.done(other)
        self.post(f"/api/jobs/{jid}/talk", {"kind": "add", "text": "too late"}, status=409)

    def test_stop_ends_the_agent_and_what_it_started(self):
        vid = self.new_video("Stop me", note="fake:slow=stop")
        jid = self.running(vid, "stop")
        self.assertTrue(self.beating("stop", 3))
        self.post(f"/api/jobs/{jid}/cancel")
        d = self.done(vid, "cancelled")
        self.assertEqual(d["lines"], [])
        wait(lambda: not self.beating("stop", .4), 10, "the child process to end")
        self.release("stop")
        self.post(f"/api/jobs/{jid}/retry")
        self.assertEqual(self.done(vid)["stage"], 0)

    def test_pause_and_continue_an_edit(self):
        vid = self.new_video("Pause me", mode="upload")
        self.upload(vid, "me.mp4", self.clip)
        self.patch_note(vid, "fake:slow=pause")
        self.post(f"/api/videos/{vid}/start")
        jid = self.running(vid, "pause")
        self.assertTrue(self.beating("pause", 3))
        self.post(f"/api/jobs/{jid}/nonsense", status=404)
        self.post(f"/api/jobs/{jid}/pause")
        try:
            self.assertFalse(self.beating("pause"), "the agent's child keeps running while paused")
            d = self.video(vid)
            self.assertEqual((d["jobs"][0]["paused"], d["next"]), (1, "Paused: you are editing"))
        finally:
            self.post(f"/api/jobs/{jid}/continue")
        self.assertTrue(self.beating("pause", 3))
        self.assertEqual(self.video(vid)["jobs"][0]["paused"], 0)
        self.release("pause")
        self.assertEqual(self.done(vid)["stage"], 2)
        self.post(f"/api/jobs/{jid}/pause", status=409)

    def patch_note(self, vid, note):
        self.api("PATCH", "/api/videos/" + vid, {"edit_note": note})

    def test_stop_while_paused(self):
        vid = self.new_video("Pause then stop", mode="upload")
        self.upload(vid, "me.mp4", self.clip)
        self.patch_note(vid, "fake:slow=both")
        self.post(f"/api/videos/{vid}/start")
        jid = self.running(vid, "both")
        self.post(f"/api/jobs/{jid}/pause")
        self.post(f"/api/jobs/{jid}/cancel")
        self.done(vid, "cancelled")
        wait(lambda: not self.beating("both", .4), 10, "the paused child to end")


class Restart(HubCase):
    def test_what_was_saved_stays_and_cut_work_is_marked(self):
        self.brand = self.new_brand("Comes Back")
        kept = self.new_video("Kept")
        self.done(kept)
        cut = self.new_video("Cut short", note="fake:slow=cut")
        wait(lambda: self.beat("cut"), 30, "the agent to start")
        lines = self.video(kept)["lines"]
        self.hub.stop()
        self.release("cut")
        self.hub.start()
        self.assertEqual(self.video(kept)["lines"], lines)
        d = self.video(cut)
        self.assertEqual(d["jobs"][0]["status"], "failed")
        self.assertEqual(d["jobs"][0]["error"], "The app restarted while this was running")
        self.post(f"/api/jobs/{d['jobs'][0]['id']}/retry")
        self.done(cut)


if __name__ == "__main__":
    unittest.main()
