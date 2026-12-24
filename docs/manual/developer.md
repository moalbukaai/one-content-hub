# For developers

One Content Hub is an orchestration app, or agent workspace: it does not contain an agent, it runs an existing one step by step, with the owner's approval between the steps. How the parts of One Content Hub fit together. To contribute, read [CONTRIBUTING.md](../../CONTRIBUTING.md).

[Contents](README.md) · Previous: [Problems and solutions](troubleshooting.md)

## The parts

```mermaid
flowchart LR
  pages["Pages<br>app/web"] -->|HTTP| server["Web server<br>server.py, api/"]
  server --> content["Brands, posts, library<br>content/"]
  content --> files[("Brand folders<br>and SQLite")]
  server --> queue["Job queue<br>agents/"]
  queue --> agent["Agent program<br>Codex, Claude Code, OpenCode"]
  agent --> render["Remotion, ffmpeg"]
  agent --> files
  server --> autofill["Autofill<br>publishing/"]
  autofill --> chrome["Chrome<br>you press Post"]
  server --> voice["Voice model<br>voice/"]
  queue --> system["Linux and Windows<br>system/"]
```

- The pages are plain JavaScript with no build step. They ask the server for data and redraw.
- A job is a row in the brand's database. A prompt goes to the agent, named files come out, and the server checks them (`agents/results.py`). The agent never approves anything.
- There are two queues, one for writing (script, post, captions) and one for editing (preview, full). Each runs one job at a time across all brands; two agents on one script run side by side.
- Each video or post is a row in `videos` with a stage from 0 to 5.
- The server answers only requests for an allowed host name, and changes need the header `X-Hub`, which other websites cannot send. The header `X-Brand` says which brand is meant.

## Server files (app/)

`app/` is the root for imports: `import db`, `from agents import queue`.

| File | What it does |
| --- | --- |
| `server.py` | Starts the app: safety checks, start and stop, joins the routes |
| `db.py` | SQLite schema, the brand in use, video status |
| **`api/`** | **The web routes, one file for each area** |
| `api/hub.py` | The app, brands, brand documents and skills, the set-up chat |
| `api/home.py` | Dashboard, search, calendar, plan, the progress strip |
| `api/videos.py` | New video, the video page, script, approving and going back, jobs |
| `api/recordings.py` | Uploading, naming and removing recordings, starting the edit |
| `api/publishing.py` | Platform texts, thumbnails, marking as posted, Autofill |
| `api/posts.py` | Image and text posts, the post chat, trends |
| `api/settings.py`, `api/voice.py`, `api/pages.py` | Settings and agent downloads, the speech engine, page files and media |
| `api/common.py`, `api/life.py`, `api/approval.py` | Shared by the routes: helpers, creating and the next step, what approving writes |
| **`agents/`** | **Everything an agent does** |
| `agents/queue.py` | Adding jobs, the working threads, pause and stop |
| `agents/prompts.py` | Every text given to an agent |
| `agents/commands.py` | How each agent is started, its limits and status, reading what it reports |
| `agents/results.py` | Names of the output files, checking and saving a job's work |
| `agents/notes.py`, `agents/chat.py` | Notes to a working agent and questions; the brand chat and the post chat |
| `agents/download.py` | Download of the agents from npm |
| **`content/`** | **Brands and what they hold** |
| `content/brands.py` | Brand folders, basics, documents with versions, skills, accounts, archiving |
| `content/library.py` | Reading brand files: content plan, recordings, subtitles, finished videos, YouTube feed |
| `content/search.py` | Search across Arabic and English |
| `content/posts.py`, `content/images.py`, `content/trends.py` | A post and its texts; designed, own and AI images; trends |
| `content/output.py` | Fills `output/<video>/`; runs as its own program |
| **`publishing/`** | **Autofill** |
| `publishing/autofill.py` | One page at a time: login, account check, pause, waiting for the owner to post, recording |
| `publishing/page.py` | The only file that clicks on a platform's page. It refuses every publishing button |
| `publishing/platforms/` | One file for each platform: addresses, account, what is filled in, what confirms a post |
| `publishing/chrome.py` | Finds, opens and closes the Chrome window of a brand |
| **`voice/`**, **`system/`** | **The voice model; the computer** |
| `voice/speech.py` | Download and use of the voice model |
| `system/processes.py` | What differs between Linux and Windows: starting, pausing and stopping programs, files in use |
| `system/memory.py` | Memory limit and temporary files |
| `system/studio.py`, `system/studio_bind.js` | Remotion Studio during an edit |
| `template/` | What a new brand starts from: texts, the content-studio skill, a Remotion project |

### Repair or add a platform

Platforms change their pages. Everything about one platform is in `publishing/platforms/<name>.py`. What such a file must hold is written at the top of `publishing/platforms/__init__.py`. A platform file works only through `page.py`, never with the browser directly; a test checks that.

## Page files (app/web/)

Plain scripts that share their names. `index.html` loads them in order, and each starts with a comment that says what it gives to the others.

| Files in `js/` | What they show or do |
| --- | --- |
| `core.js`, `router.js`, `events.js` | State, server calls, dialogs; loading, drawing and refreshing; clicks and typing |
| `i18n.js`, `parts.js`, `sidebar.js` | Translations; small shared pieces; the side menu |
| `welcome.js`, `settings.js` | The first screen; Settings and the agents |
| `brands.js`, `newbrand.js`, `brand.js` | Switching brand; the set-up chat; the Brand page and its texts |
| `dashboard.js`, `calendar.js`, `plan.js`, `newvideo.js` | Dashboard, calendar, plan, the New video box |
| `video.js` | The frame of the video page: steps, asking for a change, approving |
| `script.js`, `recording.js`, `preview.js`, `package.js`, `publish.js` | One file for each step |
| `working.js`, `now.js`, `resize.js` | The page while an agent works, with the live edit; the progress strip and notes; the line you can drag |
| `autofill.js`, `videofiles.js` | The Autofill panel; the video file and thumbnails |
| `posts.js`, `post.js` | The Posts page; one post |
| `prompter.js`, `follow.js`, `recorder.js` | Teleprompter; finding the place from heard words; recording |
| `engine.js`, `listen.js`, `dictate.js`, `mic.js` | Voice model choice; listening; speaking instead of typing; microphone sound in small pieces |

`css/` holds the look. The order in `index.html` matters, because later files correct earlier ones. `fonts/` has the fonts with their licence, and `lang/` one translation file for each language.

The server serves the `.js` files of `js/`, the `.css` files of `css/` and the `.woff2` files of `fonts/`, so a new file there needs no change in the server.

Buttons carry a `data-act` name. One click handler in `events.js` looks the name up in the object `A`, to which every file adds its own actions.

## Where data is kept

See [where the files are](files-and-privacy.md#where-the-files-are). `data/hub.db` holds app settings and chat messages. `brands/<brand>/.hub/studio.db` holds videos, scripts, texts, post records, jobs, notes, search words and document versions.

## Translations

The pages are written in English. `app/web/lang/<code>.json` maps an English text to another language; a key may hold `{0}`, `{1}` for parts that change. `i18n.js` translates text as it appears on the page, and leaves alone anything inside `dir="auto"` or `translate="no"` elements and text boxes, which is the user's or agent's own words.

To add a language: copy `app/web/lang/ms.json`, translate the right side of each line, and add the language to `UI` in `app/web/js/i18n.js`. A text without a translation is shown in English.

## Tests

```bash
.venv/bin/python -m unittest discover tests
node --test tests/prompter.test.js
```

On Windows, use `.venv\Scripts\python`. The first command takes about a minute and needs ffmpeg and Google Chrome.

| File | What it checks |
| --- | --- |
| `test_app.py` | Brands, documents, plan, settings, the set-up chat, safety rules, the list of routes and the fields of the main answers |
| `test_videos.py` | A video from idea to approved package, notes, pause, stop, failures, restart |
| `test_posts.py` | A post from idea to approval, images, trends, the post chat |
| `test_pages.py` | Every page in English and Arabic without an error, and a translation for every text |
| `prompter.test.js` | How the teleprompter follows a script |

They start the real app with an empty folder and a stand-in agent (`fake_agent.py`), so they cost nothing and touch no brand. They know nothing about the inside of the app: files can move without changing a test. GitHub runs them on Linux and Windows for every pull request.

A changed list of routes or fields fails on purpose. If the change is meant, update the list in the test.

The `HUB_FAKE_*` and `HUB_TEST_*` [variables](files-and-privacy.md#environment-variables) let a test run the app without real agents or platforms.

## When you change a feature

Update its chapter in this manual in the same change, with the exact label the app shows.
