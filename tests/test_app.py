# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""The app and its brands, the set-up chat, settings, the safety rules, and a list of every route and of what the answers hold."""
import json
import os
import re
import socket
import subprocess
import sys
import time
import unittest
from urllib.parse import quote

from hub import APP, OTHER_NAME, SERVER, Hub, HubCase, clip, tiny_png, wait, in_parallel

load_tests = in_parallel(__name__)


class NewInstall(HubCase):
    def test_a_new_install(self):
        h = self.get("/api/hub")
        self.assertEqual((h["brands"], h["welcomed"], h["agent"]), ([], False, "codex"))
        for url in ("/api/home", "/api/plan", "/api/brand", "/api/videos/x", "/api/files", "/api/post", "/api/calendar?since=0&until=1"):
            self.assertEqual(self.get(url, status=404)["detail"], "Choose a brand first", url)
        self.put("/api/hub", {"welcomed": True, "thanks": True})
        h = self.get("/api/hub")
        self.assertEqual((h["welcomed"], h["thanks"]), (True, False))


class Brands(HubCase):
    def test_a_brand_its_files_and_their_versions(self):
        self.post("/api/brands", {"name": " "}, status=422)
        b = self.post("/api/brands", {"name": "Café Olé", "handle": "@cafe", "language": "ar", "what": "Coffee for beginners", "audience": "Students", "voice": "Warm", "style": "Start with the smell."})["id"]
        self.assertEqual(b, "cafe-ole")
        self.assertEqual(self.post("/api/brands", {"name": "Café Olé"})["id"], "cafe-ole-2")
        d = self.get("/api/brand", brand=b)
        self.assertEqual((d["basics"]["name"], d["basics"]["dir"], d["logo"], d["folder"]), ("Café Olé", "rtl", "", self.path(brand=b)))
        self.assertEqual([x["path"] for x in d["docs"]], ["BRAND.md", "STYLE.md", "CLAUDE.md", "CONTENT_PLAN.md", "PRODUCTS.md"])
        self.assertIn("content-studio", [s["id"] for s in d["skills"]])
        guide = self.get("/api/brand/doc?path=BRAND.md", brand=b)
        self.assertIn("Coffee for beginners", guide["text"])
        self.assertIn("Start with the smell.", self.read("STYLE.md", brand=b))
        self.assertIn("[For example", self.get("/api/brand/doc?path=STYLE.md", brand="cafe-ole-2")["text"])

        # a brand made before there was a style: it opens empty, and the start text can be brought in
        os.remove(self.path("STYLE.md", brand="cafe-ole-2"))
        self.get("/api/brand", brand="cafe-ole-2")
        self.post("/api/brand/doc/restore", {"path": "STYLE.md", "v": "original"}, brand="cafe-ole-2")
        self.assertIn("# Style of Café Olé", self.read("STYLE.md", brand="cafe-ole-2"))

        # basics
        self.put("/api/brand", {"name": "Café Uno", "colors": {"accent": "#ff0000", "text": "red"}}, brand=b)
        basics = self.get("/api/brand", brand=b)["basics"]
        self.assertEqual((basics["name"], basics["colors"]["accent"], basics["colors"]["text"]), ("Café Uno", "#FF0000", "#FFFFFF"))
        self.assertIn("#FF0000", self.read("remotion", "src", "brand.js", brand=b))
        self.put("/api/brand", {"youtube": "nonsense"}, brand=b, status=409)

        # saving, a clash, a change made outside the app, and going back
        v1 = guide["v"]
        v2 = self.put("/api/brand/doc", {"path": "BRAND.md", "text": "# New guide\r\nLine", "v": v1}, brand=b)["v"]
        self.assertEqual((v2, self.read("BRAND.md", brand=b)), (v1 + 1, "# New guide\nLine"))
        self.put("/api/brand/doc", {"path": "BRAND.md", "text": "clash", "v": v1}, brand=b, status=409)
        with open(self.path("BRAND.md", brand=b), "w", encoding="utf-8") as f:
            f.write("# Edited in another program\n")
        d = self.get("/api/brand/doc?path=BRAND.md", brand=b)
        self.assertEqual((d["v"], d["history"][0]["who"], d["original"]), (v2 + 1, "a change outside the app", True))
        self.post("/api/brand/doc/restore", {"path": "BRAND.md", "v": v1}, brand=b)
        self.assertEqual(self.read("BRAND.md", brand=b), guide["text"])
        self.post("/api/brand/doc/restore", {"path": "BRAND.md", "v": "original"}, brand=b)
        self.post("/api/brand/doc/restore", {"path": "BRAND.md", "v": 99}, brand=b, status=409)
        for bad in ("brand.json", "../cafe-ole-2/BRAND.md", ".claude/skills/../../BRAND.md", ".hub/studio.db"):
            self.get("/api/brand/doc?path=" + quote(bad), brand=b, status=409)
            self.put("/api/brand/doc", {"path": bad, "text": "x"}, brand=b, status=409)

        # skills
        p = self.post("/api/brand/skills", {"name": "Recipe videos", "about": "For recipes", "text": "Show the pan."}, brand=b)["path"]
        self.assertEqual(p, ".claude/skills/recipe-videos/SKILL.md")
        self.assertIn("Show the pan.", self.get("/api/brand/doc?path=" + quote(p), brand=b)["text"])
        self.post("/api/brand/skills", {"name": "Recipe videos", "about": "a", "text": "b"}, brand=b, status=409)
        self.post("/api/brand/skills", {"id": "recipe-videos", "on": False}, brand=b)
        on = lambda: {s["id"]: s["on"] for s in self.get("/api/brand", brand=b)["skills"]}
        self.assertFalse(on()["recipe-videos"])
        self.post("/api/brand/skills", {"id": "recipe-videos", "on": True}, brand=b)
        self.assertTrue(on()["recipe-videos"])
        self.post("/api/brand/skills", {"id": "content-studio", "on": False}, brand=b, status=409)

        # ideas come from the plan's table
        plan = self.get("/api/brand/doc?path=CONTENT_PLAN.md", brand=b)
        self.put("/api/brand/doc", {"path": "CONTENT_PLAN.md", "v": plan["v"], "text": "| Date | Idea | Notes |\n|---|---|---|\n| 2099-01-02 | Cold brew at home | slow |\n| | قهوة عربية | |\n"}, brand=b)
        ideas = self.get("/api/plan", brand=b)
        self.assertEqual([r["title"] for r in ideas["rows"]], ["Cold brew at home", "قهوة عربية"])
        self.assertEqual(self.get("/api/home?q=" + quote("قهوه"), brand=b)["rows"][0]["title"], "قهوة عربية")

        # logo
        self.get("/api/brand/logo", brand=b, status=404)
        self.api("PUT", "/api/brand/logo?name=a.svg", b"<svg/>", brand=b, status=415)
        self.api("PUT", "/api/brand/logo?name=a.png", b"junk", brand=b, status=415)
        png = tiny_png()
        self.api("PUT", "/api/brand/logo?name=a.png", png, brand=b)
        self.assertEqual(self.hub.request("GET", f"/api/brand/logo?brand={b}")[::2], (200, png))
        self.assertTrue(self.get("/api/brand", brand=b)["logo"])
        self.api("DELETE", "/api/brand/logo", brand=b)
        self.get("/api/brand/logo", brand=b, status=404)
        self.api("DELETE", "/api/brand/account/linkedin", brand=b)
        self.api("DELETE", "/api/brand/account/nowhere", brand=b, status=404)

        # archive and bring back
        self.post(f"/api/brands/{b}/archive")
        h = self.get("/api/hub")
        self.assertEqual([x["id"] for x in h["archived"]], [b])
        self.assertNotIn(b, [x["id"] for x in h["brands"]])
        self.post(f"/api/brands/{b}/restore")
        self.assertEqual(self.get("/api/hub")["archived"], [])
        self.post(f"/api/brands/{b}/delete", status=404)
        self.post("/api/brands/nothing/archive", status=404)

    def test_two_brands_stay_apart(self):
        a, b = self.new_brand("First One"), self.new_brand("Second One")
        vid = self.post("/api/videos", {"title": "Only in the first", "mode": "upload"}, brand=a)["id"]
        with_a = self.get("/api/home", brand=a)
        self.assertEqual(with_a["total"], 1)
        self.assertEqual(self.get("/api/home", brand=b)["total"], 0)
        self.get("/api/videos/" + vid, brand=b, status=404)
        self.assertEqual(self.post("/api/videos", {"title": "Its own numbers", "mode": "upload"}, brand=b)["id"][:3], "001")
        self.assertTrue(os.path.isfile(self.path(".hub", "studio.db", brand=a)))
        self.assertFalse(os.path.exists(self.path("content", vid, brand=b)))


class Chat(HubCase):
    def said(self, target=""):
        def answered():
            c = self.get("/api/chat?target=" + target)
            # "not busy" can be seen a moment before the answer is saved, so wait for the answer too
            return c if not c["busy"] and not (c["messages"] and c["messages"][-1]["role"] == "you") else None
        return wait(answered, 30, "the chat's answer")

    def test_a_brand_made_by_chat(self):
        self.post("/api/chat", {"text": "I bake bread"})
        c = self.said()
        self.assertEqual([m["role"] for m in c["messages"]], ["you", "agent"])
        draft = c["messages"][1]
        self.assertEqual(draft["data"]["draft"]["name"], "Chat Bakery")
        b = self.post("/api/chat/accept", {"target": "", "message": draft["id"]})["id"]
        self.assertIn("Bread for everyone", self.read("BRAND.md", brand=b))
        self.assertEqual(self.said()["messages"], [])
        kept = self.said(b)["messages"]
        self.assertTrue(kept[1]["data"]["saved"])
        self.post("/api/chat/accept", {"target": b, "message": draft["id"]}, status=409)
        self.post("/api/chat", {"target": b, "text": "warmer"})
        self.assertEqual(len(self.said(b)["messages"]), 4)
        self.post("/api/chat/clear", {"target": b})
        self.assertEqual(self.said(b)["messages"], [])
        self.post("/api/chat/nonsense", {}, status=404)
        self.get("/api/chat?target=nothing", status=404)

    def test_stop_and_errors(self):
        self.post("/api/chat", {"text": "fake:slow=chat"})
        wait(lambda: self.beat("chat"), 30, "the agent to start")
        self.addCleanup(self.release, "chat")
        self.post("/api/chat", {"text": "again"}, status=409)
        self.post("/api/chat/stop", {})
        self.assertFalse(self.get("/api/chat")["busy"])
        self.post("/api/chat", {"text": "fake:fail"})
        last = self.said()["messages"][-1]
        self.assertEqual(last["role"], "error")
        self.assertIn("stopped with an error", last["text"])
        self.post("/api/chat/clear", {})


class Settings(HubCase):
    def test_agents_and_tools(self):
        s = self.get("/api/settings")
        self.assertEqual({k: (a["ok"], a["msg"]) for k, a in s["agents"].items()},
                         {"codex": (True, "Signed in, ready"), "claude": (False, "Installed, but not signed in"), "opencode": (True, "Installed, ready")})
        self.assertEqual(s["agents"]["opencode"]["models"], ["fake/model-free"])
        self.assertEqual({k: t["here"] for k, t in s["tools"].items()}, {"codex": True, "claude": True, "opencode": True})
        self.assertEqual(self.post("/api/tools/codex")["codex"]["getting"], False)  # here already: nothing is downloaded
        self.post("/api/tools/nothing", status=409)
        self.put("/api/settings", {"agent": "claude", "opencode_model": "fake/model-free"})
        s = self.get("/api/settings")
        self.assertEqual((s["agent"], s["agents"]["opencode"]["model"]), ("claude", "fake/model-free"))
        self.put("/api/settings", {"agent": "nobody", "opencode_model": "bad model name"})
        s = self.get("/api/settings")
        self.assertEqual((s["agent"], s["agents"]["opencode"]["model"]), ("claude", "fake/model-free"))

    def test_the_picture_key_is_never_shown(self):
        self.put("/api/settings", {"pictures": {"base": "http://example.com/v1", "key": "test-key"}}, status=409)
        self.put("/api/settings", {"pictures": {"base": "http://127.0.0.1:9/v1", "model": "m", "key": "test-key-not-real"}})
        _, _, raw = self.hub.request("GET", "/api/settings")
        self.assertNotIn(b"test-key-not-real", raw)
        self.assertEqual(json.loads(raw)["pictures"], {"base": "http://127.0.0.1:9/v1", "model": "m", "set": True, "codex": True})
        self.put("/api/settings", {"pictures": {"base": "http://127.0.0.1:10/v1"}})
        self.assertFalse(self.get("/api/settings")["pictures"]["set"], "a key never moves to another address")
        self.put("/api/settings", {"pictures": {"forget": True}})

    def test_speech_without_the_engine(self):
        s = self.get("/api/speech")
        self.assertEqual((s["state"], s["choice"]), ("none", ""))
        self.assertIn("ar", s["langs"])
        self.assertEqual(self.put("/api/speech", {"choice": "browser"})["choice"], "browser")
        self.put("/api/speech", {"choice": "other"}, status=409)
        self.post("/api/speech/listen", {"lang": "en"}, status=409)
        self.api("POST", "/api/speech/none/hear?lang=en", b"\0\0", status=409)
        self.api("POST", "/api/speech/none/hear", bytes(2_000_002), status=413)
        self.post("/api/speech/none/end")
        self.assertEqual(self.api("DELETE", "/api/speech")["state"], "none")
        # /api/speech/get is not called: it downloads the model

    def test_nothing_being_filled_in(self):
        b = self.new_brand("Poster")
        self.assertEqual(self.get("/api/post", brand=b), {})
        self.get("/api/post/picture", brand=b, status=404)
        for what in ("stop", "pause", "continue", "account"):
            self.post("/api/post/" + what, brand=b, status=409)
        self.post("/api/post/nonsense", brand=b, status=404)
        self.post("/api/post/close", brand=b)
        self.post("/api/login/nowhere", brand=b, status=404)


class Safety(HubCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.brand = cls.new_brand("Locked")
        cls.other = cls.new_brand("Next Door")

    def status(self, url, method="GET", **more):
        return self.hub.request(method, url, **more)[0]

    def test_only_one_file_may_click_on_a_platform(self):
        """Autofill never presses Post: publishing/page.py checks every click, so nothing else may click or type by itself."""
        found = []
        for folder, _, names in os.walk(APP):
            if "template" in folder or "node_modules" in folder:
                continue
            for name in names:
                if name.endswith(".py") and name != "page.py":
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        found += [f"{name}: {line.strip()}" for line in f if re.search(r"\.(click|dblclick|tap_at|dispatch_event|keyboard|mouse|locator|_p)\b\s*[.(]", line)]
        self.assertEqual(found, [])

    def test_only_its_own_addresses(self):
        for host in ("evil.example", "evil.example:80", "127.0.0.1.evil.example"):
            self.assertEqual(self.status("/api/hub", headers={"Host": host}), 403, host)
            self.assertEqual(self.status("/", headers={"Host": host}), 403, host)
        for host in ("localhost", "127.0.0.1:1", OTHER_NAME):
            self.assertEqual(self.status("/api/hub", headers={"Host": host}), 200, host)

    def test_other_websites_cannot_change_anything(self):
        evil = {"Origin": "https://evil.example"}
        # a page of another site cannot send X-Hub without the app allowing it first, and the app never does
        status, head, _ = self.hub.request("OPTIONS", "/api/brands", headers={**evil, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-hub"}, hub=False)
        self.assertEqual(status, 403)
        self.assertFalse([k for k in head if k.startswith("access-control")])
        for method, url in (("POST", "/api/brands"), ("PUT", "/api/hub"), ("PATCH", "/api/videos/x"), ("DELETE", "/api/speech")):
            self.assertEqual(self.status(url, method, body=b'{"name":"x"}', headers={**evil, "Content-Type": "application/json"}, hub=False), 403, url)
            self.assertEqual(self.status(url, method, headers={"X-Hub": "0"}, hub=False), 403, url)
        self.assertEqual(len(self.get("/api/hub")["brands"]), 2)
        for url in ("/api/hub", "/", "/js/core.js"):
            self.assertFalse([k for k in self.hub.request("GET", url, headers=evil)[1] if k.startswith("access-control")], url)

    def test_protective_headers(self):
        _, head, _ = self.hub.request("GET", "/")
        self.assertEqual((head["x-frame-options"], head["x-content-type-options"], head["cache-control"]), ("DENY", "nosniff", "no-cache"))
        self.assertIn("default-src 'self'", head["content-security-policy"])
        self.assertIn("frame-ancestors 'none'", head["content-security-policy"])
        self.assertRegex(head["x-version"], r"^\d+$")

    def test_only_listed_page_files(self):
        _, _, page = self.hub.request("GET", "/")
        _, _, css = self.hub.request("GET", "/css/base.css")
        wanted = {"/" + x.lstrip("/") for x in re.findall(r'(?:src|href)="(/[^"#]+)"', page.decode())}
        wanted |= {"/" + x.lstrip("/") for x in re.findall(r"url\(['\"]?([^'\")#:]+\.woff2)", css.decode())}
        self.assertGreater(len(wanted), 10)
        for url in sorted(wanted) + ["/lang/ar.json", "/lang/ms.json", "/lang/th.json"]:
            self.assertEqual(self.status(url), 200, url)
        for url in ("/server.py", "/db.py", "/index.html", "/lang", "/requirements.txt", "/lang/en.json", "/lang/xx.json", "/lang/../server.json",
                    "/%2e%2e%2fserver.py", "/..%5cserver.py", "/lang/%2e%2e.json", "/app/server.py", "/docs", "/openapi.json"):
            self.assertIn(self.status(url), (404,), url)

    def test_no_file_outside_the_brand_folders(self):
        for parts in (("content", "a.jpg"), ("output", "a.srt"), ("input", "a.mp4")):
            with open(self.path(*parts), "wb") as f:
                f.write(b"x")
            self.assertEqual(self.status(f"/media/{self.brand}/{'/'.join(parts)}"), 200)
        for p in (self.path("top.jpg"), self.path(".hub", "a.jpg"), self.path("content", "a.txt"), self.path("a.jpg", brand=self.other),
                  os.path.join(self.hub.home, "secret.jpg"), self.path("content", "secret.jpg", brand=self.other)):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"x")
        b = self.brand
        for url in (f"/media/{b}/top.jpg", f"/media/{b}/.hub/a.jpg", f"/media/{b}/content/a.txt", f"/media/{b}/content", f"/media/{b}/brand.json",
                    f"/media/{b}/content/../top.jpg", f"/media/{b}/content/%2e%2e/top.jpg", f"/media/{b}/content/%2e%2e%2f%2e%2e%2f{self.other}%2fa.jpg",
                    f"/media/{b}/content/../../{self.other}/content/secret.jpg", f"/media/{b}/content%2f..%2f..%2f..%2fsecret.jpg",
                    f"/media/{b}/content/..%5c..%5c..%5csecret.jpg", f"/media/{b}/content/..%5ctop.jpg",
                    f"/media/{b}/{quote(os.path.join(self.hub.home, 'secret.jpg'), safe='')}", "/media/../hub/secret.jpg", "/media/nothing/content/a.jpg"):
            self.assertEqual(self.status(url), 404, url)

    def test_unknown_brands(self):
        for b in ("nothing", "..", "../x", "Locked"):
            self.assertEqual(self.status("/api/home", headers={"X-Brand": b}), 404, b)
            self.assertEqual(self.status("/api/home?brand=" + quote(b)), 404, b)
        self.assertEqual(self.status(f"/api/home?brand={self.brand}"), 200)

    def test_an_upload_name_cannot_leave_the_folder(self):
        vid = self.post("/api/videos", {"title": "x", "mode": "upload"})["id"]
        self.upload(vid, "../../../evil.mp4", clip())
        r = self.video(vid)["recordings"][0]
        self.assertEqual((r["file"], r["name"]), (f"input/{vid}.mp4", "evil.mp4"))


# ---------- every route and the shape of the main answers
ROUTES = """
DELETE /api/brand/account/{platform}
DELETE /api/brand/logo
DELETE /api/speech
DELETE /api/videos/{vid}
DELETE /api/videos/{vid}/recording
GET /
GET /api/brand
GET /api/brand/doc
GET /api/brand/logo
GET /api/calendar
GET /api/chat
GET /api/files
GET /api/home
GET /api/hub
GET /api/now
GET /api/plan
GET /api/post
GET /api/post/picture
GET /api/posts
GET /api/settings
GET /api/speech
GET /api/tools
GET /api/videos/{vid}
GET /css/{name}
GET /fonts/{name}
GET /js/{name}
GET /lang/{code}.json
GET /media/{b}/{p:path}
GET /{name}
PATCH /api/videos/{vid}
PATCH /api/videos/{vid}/recording
POST /api/brand/doc/restore
POST /api/brand/skills
POST /api/brands
POST /api/brands/{b}/{what}
POST /api/chat
POST /api/chat/{what}
POST /api/jobs/{jid}/cancel
POST /api/jobs/{jid}/retry
POST /api/jobs/{jid}/talk
POST /api/jobs/{jid}/{what}
POST /api/login/{platform}
POST /api/post/{what}
POST /api/posts
POST /api/posts/talk
POST /api/posts/talk/{what}
POST /api/posts/trends
POST /api/posts/trends/stop
POST /api/posts/{vid}/image
POST /api/posts/{vid}/image/stop
POST /api/speech/get
POST /api/speech/listen
POST /api/speech/{ear}/end
POST /api/speech/{ear}/hear
POST /api/tools/{k}
POST /api/videos
POST /api/videos/{vid}/approve
POST /api/videos/{vid}/ask
POST /api/videos/{vid}/back
POST /api/videos/{vid}/begin
POST /api/videos/{vid}/fill
POST /api/videos/{vid}/script-file
POST /api/videos/{vid}/start
POST /api/videos/{vid}/use
PUT /api/brand
PUT /api/brand/doc
PUT /api/brand/logo
PUT /api/hub
PUT /api/posts/{vid}/image
PUT /api/posts/{vid}/picture
PUT /api/settings
PUT /api/speech
PUT /api/videos/{vid}/copy
PUT /api/videos/{vid}/covers
PUT /api/videos/{vid}/posts
PUT /api/videos/{vid}/recording
PUT /api/videos/{vid}/script
""".split("\n")[1:-1]

# runs app/server.py as usual, but prints the routes of the server it was about to start
DUMP = """
import runpy, sys, uvicorn
def run(self, *a, **k):
    def walk(routes):
        for r in routes:
            inner = getattr(r, 'original_router', None) or (r if hasattr(r, 'routes') else None)
            if inner is not None:
                walk(inner.routes)
            else:
                for m in r.methods - {'HEAD'}:
                    print('ROUTE', m, r.path)
    walk(self.config.app.routes)
uvicorn.Server.run = run
sys.path.insert(0, sys.argv[1])
runpy.run_path(sys.argv[2], run_name='__main__')
"""


def keys(words):
    return set(words.split())


class Shape(HubCase):
    """A move of code that loses a route or a field of an answer is noticed here. Change these lists only on purpose."""

    def test_every_route_is_there(self):
        hub = Hub()
        self.addCleanup(hub.close)
        r = subprocess.run([sys.executable, "-c", DUMP, APP, SERVER], env=hub.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(sorted(x[6:] for x in r.stdout.splitlines() if x.startswith("ROUTE ")), ROUTES)

    def has(self, got, words, what):
        self.assertEqual(set(got), keys(words), what)

    def test_the_answers_keep_their_fields(self):
        self.brand = self.new_brand("Shapes")
        basics = "id name handle language dialect youtube font colors archived accounts dir"
        h = self.get("/api/hub")
        self.has(h, "brands archived welcomed thanks agent repo", "hub")
        self.has(h["brands"][0], basics, "brand in hub")
        b = self.get("/api/brand")
        self.has(b, "basics logo folder docs skills", "brand")
        self.has(b["docs"][0], "path title", "doc link")
        self.has(b["skills"][0], "id on about files", "skill")
        doc = self.get("/api/brand/doc?path=BRAND.md")
        self.has(doc, "path title text v original history", "document")
        self.has(doc["history"][0], "v who created", "history")

        vid = self.new_video("A shape to search", note="fake:slow=shape")
        self.addCleanup(self.release, "shape")
        wait(lambda: self.beat("shape"), 30, "the agent to start")
        now = self.get("/api/now")
        self.has(now, "now jobs", "now")
        self.has(now["jobs"][0], "id video kind status request created started finished paused title stage brand usual", "job in now")
        running = self.video(vid)["jobs"][0]
        self.has(running, "id kind agent status request v note error created started finished paused grp activity talk usual", "running job")
        self.release("shape")
        clipped = clip(2)
        self.to_stage(vid, 5, clipped)
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "posted", "at": time.time()})

        d = self.video(vid)
        self.has(d, "id title kind stage status idea wide duration due note skip_script imported recording edit_note script_v preview_v full_v pack_v "
                    "lines jobs pieces files studio recordings next agent writer compare post before picks accounts posting preview full covers posts", "video")
        self.has(d["files"], "videos covers subs", "files of a video")
        self.has(d["recordings"][0], "file name label sec size", "recording")
        self.has(d["pieces"][0], "name copy", "piece")
        self.has(d["pieces"][0]["copy"]["youtube"], "title text hash pin tags", "copy")
        self.has(d["posts"][0], "piece platform status at url", "record")
        home = self.get(f"/api/home?since=0&until={time.time() + 9}&q=hook")
        self.has(home, "counts total rows bars yt yt_synced", "home")
        self.has(home["rows"][0], "id title kind status wide at late next platforms found", "row")
        self.has(home["rows"][0]["found"], "in text", "found")
        self.has(home["bars"][0], "at status platform", "bar")
        self.has(self.get(f"/api/calendar?since=0&until={time.time() + 9}")[0], "id title at s platforms", "calendar")
        self.has(self.get("/api/files")[0], "id title videos covers", "files")
        self.post("/api/videos", {"mode": "idea", "title": "Later"})
        plan = self.get("/api/plan")
        self.has(plan, "total agent rows", "plan")
        self.has(plan["rows"][0], "id title due note wide", "idea")

        post = self.post("/api/posts", {"text": "A post", "platforms": ["linkedin"], "image": "none"})["id"]
        pd = self.done(post)
        self.has(pd["post"], "platforms lang source kind card look picture error image stale making can", "post")
        ps = self.get("/api/posts")
        self.has(ps, "total rows trends agent can talk", "posts")
        self.has(ps["rows"][0], "id title kind status wide at late next platforms image", "post row")
        self.has(ps["trends"], "items at error focus busy", "trends")
        self.has(ps["talk"], "messages busy last", "post talk")
        self.has(self.get("/api/chat"), "target messages busy", "chat")

        s = self.get("/api/settings")
        self.has(s, "agent agents tools pictures", "settings")
        self.has(s["agents"]["codex"], "name ok msg", "agent")
        self.has(s["agents"]["opencode"], "name ok msg models model", "opencode")
        self.has(self.get("/api/tools")["codex"], "getting error here package size command", "tool")
        self.has(s["pictures"], "base model set codex", "pictures")
        sp = self.get("/api/speech")
        self.has(sp, "state part error choice langs size device", "speech")
        self.has(sp["device"], "memory cores disk no slow", "device")


if __name__ == "__main__":
    unittest.main()
