# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Headless Chrome opens every page in English and Arabic: no script error, no failed request, and every text has a translation."""
import json
import re
import time
import unittest
from urllib.parse import quote

from playwright.sync_api import sync_playwright

from hub import HubCase, clip, wait, in_parallel

load_tests = in_parallel(__name__)

# Texts that are not translated on purpose: names of products and people, and what comes from the computer or the owner's brand.
SAME_IN_EVERY_LANGUAGE = {"One Content Hub", "Mohamad Albukaai", "© 2026 Mohamad Albukaai", "YouTube", "TikTok", "Instagram", "Facebook",
                          "LinkedIn", "GitHub", "Codex", "Claude Code", "OpenCode", "OpenAI", "Anthropic", "Anomaly", "English", "Melayu",
                          "Page House", "@page", "fake/model-free",
                          "recipe videos"}  # an example of a name that has to be written in English letters
# written by the owner or the agent in this test (also where it is part of a sentence of the app)
THEIR_WORDS = {"Done", "A planned idea", "Hook of version 1", "The", "middle", "line", "Follow for more · تابعني", "Still working", "The fake agent was told to fail"}
# dates as the pages write them in English; in another language the browser writes them itself
DATE = re.compile(r"^((Mon|Tue|Wed|Thu|Fri|Sat|Sun),? )?(\d{1,2} )?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec|January|February|March|April|June|July|August|September|October|November|December)( \d{1,2})?( \d{4})?(,? (at )?\d\d:\d\d)?$|^\d\d:\d\d$")

# the texts a reader sees, with the same exceptions as i18n.js: what the owner or the agent wrote is never translated
COLLECT = """() => {
  const out = new Set(), add = s => { s = (s || '').trim().replace(/\\s+/g, ' '); if (/[A-Za-z]{2}/.test(s)) out.add(s); };
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) {
    const p = w.currentNode.parentElement, theirs = p.closest(THEIRS);
    if (theirs && !(theirs.dir === 'auto' && p.closest('.alert,.working,.s-failed'))) continue;
    add(w.currentNode.data);
  }
  document.querySelectorAll(ATTRS.map(a => '[' + a + ']').join()).forEach(e => ATTRS.forEach(a => add(e.getAttribute(a))));
  return [...out];
}"""

# looks each text up as T() in i18n.js does, and also checks the changing parts inside a sentence
MISSING = r"""async ([lang, texts, same, dates]) => {
  const d = await (await fetch(`/lang/${lang}.json`)).json(), date = new RegExp(dates);
  const plain = k => k.replace(/\{\d\}/g, '').length;
  const forms = Object.keys(d).filter(k => /\{\d\}/.test(k)).sort((a, b) => plain(b) - plain(a))
    .map(k => new RegExp('^' + k.split(/\{\d\}/).map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.+?)') + '$'));
  // needs no words: numbers, names, dates, sizes such as "1 MB"
  const free = s => !/[A-Za-z]{2}/.test(s) || same.includes(s) || date.test(s) || /^[\d.]+ [MG]B$/.test(s);
  const ok = s => {
    s = s.replace(/\u200e/g, '').trim();
    if (free(s) || Object.hasOwn(d, s)) return true;
    const m = forms.map(re => re.exec(s)).find(Boolean);
    return m ? m.slice(1).every(ok) : s.includes(', ') && s.split(', ').every(free);
  };
  return texts.filter(t => !ok(t));
}"""


class Pages(HubCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.brand = cls.new_brand("Page House", handle="@page")
        cls.pages = cls.seed()
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(channel="chrome")
        cls.addClassCleanup(cls.browser.close)

    @classmethod
    def seed(cls):
        """Something to show on every page: a video at each step, ideas, posts, a failed and a running job."""
        self, recording, pages = cls(), clip(2), {}
        self.put("/api/hub", {"welcomed": True})
        for stage in range(6):
            vid = self.new_video(f"Video at step {stage}")
            self.to_stage(vid, stage, recording)
            pages[f"video step {stage}"] = "video/" + vid
        self.put(f"/api/videos/{vid}/posts", {"platform": "youtube", "status": "posted", "at": time.time()})
        idea = self.post("/api/videos", {"mode": "idea", "title": "A planned idea", "due": time.time() + 3 * 86400})["id"]
        pages["idea"] = "video/" + quote(idea)
        post = self.post("/api/posts", {"text": "A post to check", "platforms": ["facebook", "linkedin"], "image": "design"})["id"]
        self.done(post)
        pages["post"] = "video/" + post
        ready = self.post("/api/posts", {"text": "A post to publish", "platforms": ["linkedin"], "image": "none"})["id"]
        self.done(ready)
        self.post(f"/api/videos/{ready}/approve", {"stage": 0, "v": 1})
        pages["approved post"] = "video/" + ready
        own = self.new_video("A script with a word the app also uses")
        self.done(own)
        self.put(f"/api/videos/{own}/script", {"lines": ["Done"]})
        self.approve(own)
        pages["approved script"] = "video/" + own
        failed = self.new_video("This one failed", note="fake:fail")
        self.done(failed, "failed")
        pages["failed"] = "video/" + failed
        working = self.new_video("Still being written", note="fake:slow=pages")
        cls.addClassCleanup(self.release, "pages")
        wait(lambda: self.beat("pages"), 30, "the agent to start")
        pages["working"] = "video/" + working
        return {"first screen": "welcome", "dashboard": "", "plan": "plan", "posts": "posts", "brand": "brand",
                "document": "brand/file/BRAND.md", "settings": "settings", "new brand": "new", "change by chat": "chat", **pages}

    def open(self, lang):
        context = self.browser.new_context(locale="en-GB", viewport={"width": 1280, "height": 900})
        self.addCleanup(context.close)
        context.add_init_script(f"if (location.protocol !== 'about:') {{ localStorage.setItem('ui', '{lang}'); localStorage.setItem('brand', '{self.brand}'); }}")
        page = context.new_page()
        page.set_default_timeout(15000)
        self.loading = set()
        page.on("request", lambda r: "/media/" in r.url or self.loading.add(r))
        for end in ("requestfinished", "requestfailed"):
            page.on(end, self.loading.discard)
        self.problems, self.where = [], ""
        note = lambda what: self.problems.append(f"{lang} {self.where}: {what}")
        page.on("pageerror", lambda e: note(f"script error: {e}"))
        page.on("console", lambda m: m.type == "error" and note(f"console: {m.text}"))
        page.on("response", lambda r: r.status >= 400 and note(f"{r.status} {r.url}"))
        # a browser drops a video it was still loading when the page goes: not a failure
        page.on("requestfailed", lambda r: "/media/" in r.url and "ERR_ABORTED" in (r.failure or "") or note(f"failed: {r.url} {r.failure}"))
        return page

    def show(self, page, name):
        self.where = name
        page.goto("about:blank")
        page.goto(f"http://127.0.0.1:{self.hub.port}/#/{self.pages[name]}")
        page.wait_for_function("() => typeof data !== 'undefined' && data && document.querySelector('#main h1')")
        quiet = 0
        while quiet < 3:  # nothing loading for a moment; Playwright's own "networkidle" waits half a second each time
            page.wait_for_timeout(30)
            quiet = 0 if self.loading else quiet + 1

    def walk(self, page, visit):
        """Every page, the other views of some pages, and their dialogs."""
        def click(selector, then="#main h1"):
            page.locator(selector).first.click()
            page.wait_for_selector(then)
            visit()
        def dialog(selector):
            click(selector, "#dlg[open] h2")
            page.evaluate("() => document.querySelector('#dlg').close()")
        for name in self.pages:
            self.show(page, name)
            visit()
            if name == "dashboard":
                dialog("#side [data-act=new]")
                click("#main [data-act=mode][data-k=cal]", "#main .cal")
            elif name == "plan":
                dialog("#main [data-act=idea]")
                dialog("#main [data-act=write]")
            elif name == "brand":
                dialog("#main [data-act=skillform]")
                dialog("#main [data-act=archive]")
            elif name == "new brand":
                dialog("#main [data-act=byhand]")
            elif name == "video step 5":
                dialog("#main [data-act=mark][data-p]")
                for step in range(5):
                    click(f"#main [data-act=step][data-k='{step}']")

    def test_english_and_that_every_text_has_a_translation(self):
        page, texts = self.open("en"), {}

        def visit():
            for t in page.evaluate(COLLECT):
                texts.setdefault(t, self.where)
        self.walk(page, visit)
        self.assertEqual(self.problems, [])
        self.assertGreater(len(texts), 200)
        # names of files, folders and videos of this run are the computer's, not the app's
        mine = {t.replace("\u200e", "") for t in texts if re.fullmatch(r"(\d{3}[-_][\w.-]+|[\w./\\:~-]*[/\\_][\w./\\:~-]+|[\w-]+\.(md|mp4|jpg|srt))", t.replace("\u200e", ""))}
        brand = self.get("/api/brand")
        theirs = THEIR_WORDS | {x for s in brand["skills"] for x in (s["id"], s["id"].replace("-", " "))} | {brand["folder"]} | {t["command"] for t in self.get("/api/tools").values()}
        self.show(page, "settings")
        for lang in ("ar", "th", "ms"):
            with self.subTest(language=lang):
                missing = page.evaluate(MISSING, [lang, sorted({t for t in texts if t.replace("\u200e", "") not in mine} - theirs), sorted(SAME_IN_EVERY_LANGUAGE | THEIR_WORDS), DATE.pattern])
                self.assertEqual({t: texts[t] for t in missing}, {}, f"texts without a translation in {lang}.json")

    def test_the_owners_words_are_never_translated(self):
        page = self.open("ar")
        self.show(page, "approved script")
        page.locator("#main [data-act=step][data-k='0']").click()
        self.assertEqual(page.inner_text("#script p").strip(), "Done")

    def test_the_agents_part_can_be_made_wider(self):
        for ui, side in (("en", -1), ("ar", 1)):  # in Arabic that part is on the left
            page = self.open(ui)
            page.set_viewport_size({"width": 1440, "height": 900})
            self.show(page, "video step 2")
            width = lambda: round(page.locator("#main .ask").bounding_box()["width"])
            before, grip = width(), page.locator("#main .grip").bounding_box()
            x, y = grip["x"] + grip["width"] / 2, 400
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + side * 60, y)
            page.mouse.move(x + side * 150, y)
            page.mouse.up()
            self.assertAlmostEqual(width(), before + 150, delta=3)
            page.reload()  # it is remembered
            page.wait_for_selector("#main .grip")
            self.assertAlmostEqual(width(), before + 150, delta=3)
            page.locator("#main .grip").press("Home")
            self.assertEqual(width(), before)

    def test_the_live_edit_is_inside_the_page(self):
        vid = self.pages["video step 3"].split("/")[1]
        self.post(f"/api/videos/{vid}/ask", {"text": "fake:slow=live"})
        self.addCleanup(self.done, vid)
        self.addCleanup(self.release, "live")
        wait(lambda: self.beat("live"), 30, "the agent to start")
        page, loads = self.open("en"), []
        allowed = []  # the only address the app lets into a frame
        page.on("response", lambda r: allowed.extend(re.findall(r"frame-src (http\S+?);?(?:\s|$)", r.headers.get("content-security-policy", ""))))
        page.goto(f"http://127.0.0.1:{self.hub.port}/")
        address = allowed[0].rstrip(";")
        page.set_viewport_size({"width": 1440, "height": 900})

        def studio(route):
            answer = route.fetch()
            route.fulfill(response=answer, json={**answer.json(), "studio": {"url": address + "/Edit", "up": True}})
        page.route(f"**/api/videos/{vid}", studio)
        page.route(address + "/**", lambda r: (loads.append(r.request.url), r.fulfill(content_type="text/html", body="<h1>Timeline</h1>")))
        self.show(page, "video step 3")
        page.wait_for_selector("#main video")  # first the last version, beside the agent
        self.assertTrue(page.locator("#studio").is_hidden())
        page.click("#main [data-act=seeing][data-k=live]")
        page.frame_locator("#studio iframe").locator("h1").wait_for()
        place, frame = page.locator("#main .livebox").bounding_box(), page.locator("#studio").bounding_box()
        self.assertEqual({k: round(v) for k, v in place.items()}, {k: round(v) for k, v in frame.items()})
        self.assertLess(place["x"] + place["width"], page.locator("#main .working").bounding_box()["x"])
        page.wait_for_timeout(5000)  # the page has drawn itself again meanwhile
        self.assertEqual(len(loads), 1, "Studio was loaded again")
        page.click("#main [data-act=seeing][data-k=video]")
        self.assertTrue(page.locator("#studio").is_hidden())
        page.click("#side [data-act=nav], #side a[href='#/plan']")
        page.wait_for_selector("#studio iframe", state="detached")  # it does not go on in the background

    def test_a_skill_can_be_switched_off(self):
        self.post("/api/brand/skills", {"name": "Recipe videos", "about": "For recipes", "text": "Show the pan."})
        page = self.open("en")
        self.show(page, "brand")
        switch = page.locator("#main [role=switch][aria-label='recipe-videos']")
        self.assertEqual(switch.get_attribute("aria-checked"), "true")
        switch.click(timeout=5000)  # as a person does: it must be visible
        page.wait_for_selector("#main [role=switch][aria-label='recipe-videos'][aria-checked=false]")

    def test_arabic(self):
        page, seen = self.open("ar"), []

        def visit():
            self.assertEqual(page.evaluate("() => [document.documentElement.lang, document.documentElement.dir]"), ["ar", "rtl"])
            seen.append(bool(re.search("[\u0600-\u06ff]", page.inner_text("body"))))
        self.walk(page, visit)
        self.assertEqual(self.problems, [])
        self.assertTrue(all(seen) and len(seen) > len(self.pages))


if __name__ == "__main__":
    unittest.main()
