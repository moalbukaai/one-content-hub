# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Image and text posts: writing, changing, the image in its four kinds, approval, removal, the talk about a post and trends."""
import json
import os
import unittest

from hub import HubCase, clip, wait, in_parallel

load_tests = in_parallel(__name__)

ALL = ["facebook", "linkedin", "instagram", "tiktok"]


class Posts(HubCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.brand = cls.new_brand("Post House")

    def new_post(self, text, **more):
        return self.post("/api/posts", {"text": text, "platforms": ALL, "image": "design", "lang": "en", **more})["id"]

    def image(self, vid):
        d = self.done(vid, None)
        self.assertEqual(d["post"]["error"], "", "the designed image needs Google Chrome")
        return d

    def test_from_idea_to_approval_and_back(self):
        self.post("/api/posts", {"text": "", "platforms": ALL}, status=422)
        self.post("/api/posts", {"text": "x", "platforms": []}, status=409)
        self.post("/api/posts", {"text": "x", "platforms": ["tiktok"], "image": "none"}, status=409)
        vid = self.new_post("Why bread rises")
        self.assertRegex(vid, r"^\d{3}-why-bread-rises$")
        d = self.image(vid)
        self.assertEqual((d["kind"], d["title"], d["pack_v"], d["jobs"][0]["status"]), ("post", "A fake post", 1, "done"))
        self.assertEqual([p["copy"].keys() == set(ALL) for p in d["pieces"]], [True])
        first = d["post"]["image"]
        self.assertEqual(first, f"content/{vid}/images/image_v001.jpg")
        status, head, data = self.hub.request("GET", f"/media/{self.brand}/{first}")
        self.assertEqual((status, head["content-type"], data[:2]), (200, "image/jpeg", b"\xff\xd8"))
        mine = next(r for r in self.get("/api/posts")["rows"] if r["id"] == vid)
        self.assertEqual((mine["image"], mine["next"]), (first, "Check the post"))

        # a change asked of the agent, and one made by hand
        self.post(f"/api/videos/{vid}/ask", {"text": "shorter please"})
        d = self.image(vid)
        self.assertEqual(d["pack_v"], 2)
        self.assertIn("shorter please", self.calls()[-1]["prompt"])
        self.assertEqual(d["pieces"][0]["copy"]["linkedin"]["text"], "linkedin post 2")
        self.put(f"/api/videos/{vid}/copy", {"piece": "Main", "platform": "facebook", "data": {"text": "My own words · كلماتي"}})
        card = {"layout": "list", "title": "Three *steps*", "items": ["Mix", "Wait", "Bake"]}
        self.put(f"/api/posts/{vid}/image", {"card": card, "look": "reversed"})
        d = self.video(vid)
        self.assertTrue(d["post"]["stale"])
        self.post(f"/api/videos/{vid}/approve", {"stage": 0, "v": d["pack_v"]}, status=409)
        self.post(f"/api/posts/{vid}/image")
        d = self.image(vid)
        self.assertEqual((d["post"]["stale"], d["post"]["image"]), (False, f"content/{vid}/images/image_v003.jpg"))
        self.assertTrue(os.path.isfile(self.path(first)), "an earlier image is never replaced")

        # no image, an AI picture, and the owner's own
        self.put(f"/api/posts/{vid}/image", {"kind": "none"}, status=409)
        self.put(f"/api/posts/{vid}/image", {"kind": "ai"})
        self.post(f"/api/posts/{vid}/image")
        ai = self.image(vid)["post"]["image"]
        self.assertTrue(os.path.getsize(self.path(ai)) > 1000)
        self.api("PUT", f"/api/posts/{vid}/picture?name=x.gif", b"GIF89a", status=415)
        self.api("PUT", f"/api/posts/{vid}/picture?name=x.jpg", b"not a picture", status=409)
        with open(self.path(first), "rb") as f:
            self.api("PUT", f"/api/posts/{vid}/picture?name=mine.jpg", f.read())
        d = self.video(vid)
        self.assertEqual((d["post"]["kind"], d["post"]["image"]), ("own", f"content/{vid}/images/own_v001.jpg"))
        self.assertEqual([f for f in os.listdir(self.path(".hub")) if f.startswith(("picture-", "card-"))], [])

        # approval, going back, the record
        self.post(f"/api/videos/{vid}/fill", {"piece": "Main", "platform": "facebook"}, status=409)  # not approved yet
        self.post(f"/api/videos/{vid}/approve", {"stage": 0, "v": 1}, status=409)
        self.post(f"/api/videos/{vid}/approve", {"stage": 0, "v": d["pack_v"]})
        d = self.video(vid)
        self.assertEqual((d["stage"], d["status"], d["next"]), (5, "ready", "Review and post"))
        published = self.read("content", vid, "publish.md")
        self.assertIn("My own words · كلماتي", published)
        self.assertIn("Image: " + d["post"]["image"], published)
        self.put(f"/api/posts/{vid}/image", {"look": "brand"}, status=409)
        self.post(f"/api/videos/{vid}/ask", {"text": "x"}, status=409)
        self.post(f"/api/videos/{vid}/back", {"stage": 0})
        self.assertEqual(self.video(vid)["stage"], 0)
        self.put(f"/api/videos/{vid}/posts", {"platform": "facebook", "status": "posted", "url": "https://www.facebook.com/reel/1"})
        self.api("DELETE", "/api/videos/" + vid, status=409)  # posted: it stays

    def test_text_only_and_removal(self):
        vid = self.new_post("Only words", platforms=["linkedin"], image="none")
        d = self.done(vid)
        self.assertEqual((d["post"]["image"], d["post"]["platforms"]), ("", ["linkedin"]))
        self.post(f"/api/posts/{vid}/image", status=409)
        self.post(f"/api/posts/{vid}/image/stop")
        self.api("DELETE", "/api/videos/" + vid)
        self.get("/api/videos/" + vid, status=404)
        self.assertNotIn(vid, [r["id"] for r in self.get("/api/posts")["rows"]])
        self.assertTrue(os.path.isfile(self.path("content", vid, "dashboard", "post_v001.json")), "its files stay")

    def test_a_video_is_not_a_post(self):
        vid = self.new_video("Plain video", mode="upload")
        self.put(f"/api/posts/{vid}/image", {"kind": "ai"}, status=404)
        self.post(f"/api/posts/{vid}/image", status=404)

    def talk(self):
        def answered():
            t = self.get("/api/posts")["talk"]
            return t if not t["busy"] and not (t["messages"] and t["messages"][-1]["role"] == "you") else None
        return wait(answered, 30, "the chat's answer")

    def test_talking_about_a_post(self):
        self.post("/api/posts/talk/write", status=409)
        self.post("/api/posts/talk", {"text": "Something about bread", "platforms": ["linkedin"], "image": "none", "lang": "en"})
        t = self.talk()
        self.assertEqual([m["role"] for m in t["messages"]], ["you", "agent"])
        self.assertEqual(t["messages"][1]["data"]["choices"], ["Yes", "Change it"])
        self.post("/api/posts/talk/stop")
        self.post("/api/posts/talk/nonsense", status=404)
        vid = self.post("/api/posts/talk/write")["id"]
        d = self.done(vid)
        self.assertEqual((d["note"], d["post"]["platforms"]), ("One useful tip about bread", ["linkedin"]))
        self.assertEqual([m["role"] for m in d["before"]], ["you", "agent"])
        t = self.get("/api/posts")["talk"]
        self.assertEqual((t["messages"], t["last"]), ([], vid))

        # "write it" starts the post without another press
        self.post("/api/posts/talk", {"text": "Bread again, write it", "platforms": ["linkedin"], "image": "none"})
        second = wait(lambda: (x := self.get("/api/posts")["talk"]["last"]) != vid and x, 30, "the post to be started")
        self.done(second)
        self.post("/api/posts/talk", {"text": "Another one", "platforms": ["linkedin"], "image": "none"})
        self.talk()
        self.post("/api/posts/talk/clear")
        self.assertEqual(self.get("/api/posts")["talk"]["messages"], [])

    def test_trends(self):
        self.post("/api/posts/trends", {"text": "ovens"})
        t = wait(lambda: not (x := self.get("/api/posts")["trends"])["busy"] and x, 30, "the trends")
        self.assertEqual((t["error"], t["focus"], [i["title"] for i in t["items"]]), ("", "ovens", ["Ovens got smarter"]))
        self.assertIn("ovens", self.calls("trends")[-1]["prompt"])
        self.post("/api/posts/trends/stop")


if __name__ == "__main__":
    unittest.main()
