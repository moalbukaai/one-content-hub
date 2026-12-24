# One Content Hub

**An agent workspace for content creators.** Make videos and social posts for every brand you have, from the first idea to the upload page. It runs on your own computer.

Describe a brand in a chat, in your own words. An AI agent then writes scripts, edits your recordings, renders the video and prepares captions and covers. It stops at every step and waits for your approval.

**What kind of software is it?** An orchestration app. The thinking is not done by the app itself: it leads an agent you already have (Codex, Claude Code or OpenCode) through the steps of making content, and gives it your brand, your style and your rules.

![The page of one video while the agent edits it: the live edit, the step it is on and the box for talking to the agent](docs/app.jpg)
<!-- VIDEO LINKS -->

**[Read the manual](docs/manual/README.md)**, with every page and button explained.

[Why use it](#why-use-it) · [How it works](#how-it-works) · [What it does](#what-it-does) · [Install](#install) · [How to use it](#how-to-use-it) · [Settings](#settings) · [Your data](#your-data) · [If something goes wrong](#if-something-goes-wrong) · [Contribute](#contribute) · [Roadmap](ROADMAP.md)

## Why use it

Making videos often means one tool for scripts, another for editing, another for captions, notes and brand files in different folders, and then the same upload form on every platform. With a second brand, all of it doubles.

One Content Hub is one central place for that work.

- **Everything together.** Ideas, scripts, recordings, videos, covers, post texts, the calendar and the brand's rules are in one app, for all your brands. You always see what is waiting for you and what is already posted.
- **Save time.** You record and decide. The agent does the work in between. In our test, a 45-second voice recording became a finished video, texts for five platforms and three covers in about 10 minutes of agent work. Your own checking time comes on top, and other videos can take longer.
- **Nothing to learn first.** Describe your brand in normal words, or answer a few questions. You don't need to write prompts or know how to edit.
- **Every brand stays itself.** Each one has its own voice, language, colours, rules and accounts, so they never mix.
- **You stay in control.** Nothing moves on without your approval, and only you press Post.
- **Your files stay with you.** Videos, brands and logins are kept on your computer. Only what the agent needs for its work goes to the AI service you chose.
- **Free and open.** No subscription to us and no locked features. Use the AI agent you already have, or start with OpenCode, which offers some free models. You can change anything in the code.

It is for creators, small businesses, and anyone who makes content for more than one brand.

## How it works

Yellow is you, green is your agent, black is the app.

### The workflow

From an idea to the upload page. After every step of the agent, the app stops and waits: you approve, or say what to change.

```mermaid
flowchart TB
  subgraph one[" "]
    direction LR
    idea(["Your idea"]):::you --> script["1. Script<br>the agent writes it"]:::agent --> rec["2. Recording<br>you speak or film"]:::you --> first["3. First 30 seconds<br>the agent edits"]:::agent
  end
  subgraph two[" "]
    direction LR
    full["4. Full video<br>the agent renders it"]:::agent --> pack["5. Captions, covers<br>the agent makes them"]:::agent --> up["6. Upload page<br>the app fills it in"]:::app --> post(["You press Post"]):::you
  end
  one --> two
  style one fill:none,stroke:none
  style two fill:none,stroke:none
  classDef you fill:#FFC83D,stroke:#8A6400,color:#17191C
  classDef agent fill:#0B7F76,stroke:#064F49,color:#FFFFFF
  classDef app fill:#17191C,stroke:#8B93B0,color:#FFFFFF
  classDef file fill:#EDEDEA,stroke:#8B8D87,color:#17191C
```

### The orchestration

The app leads and the agent works. Your brand's knowledge goes into every job, so the agent never starts from zero.

```mermaid
flowchart LR
  you(["You"]):::you <-->|"ask, check,<br>approve"| hub["One Content Hub<br>leads the steps"]:::app
  hub -->|"one step<br>at a time"| agent["Your agent<br>Codex, Claude Code<br>or OpenCode"]:::agent
  know["Your brand<br>guide, style, rules,<br>plan, products, skills"]:::file --> agent
  agent <-.->|"what it reads<br>for the job"| ai["The AI service<br>you chose"]:::file
  agent --> tools["Remotion, ffmpeg,<br>Whisper"]:::app
  tools --> files["New files<br>scripts, videos,<br>covers, texts"]:::file
  files -->|"to check"| hub
  hub --> chrome["Upload page<br>in Chrome"]:::app
  classDef you fill:#FFC83D,stroke:#8A6400,color:#17191C
  classDef agent fill:#0B7F76,stroke:#064F49,color:#FFFFFF
  classDef app fill:#17191C,stroke:#8B93B0,color:#FFFFFF
  classDef file fill:#EDEDEA,stroke:#8B8D87,color:#17191C
```

### One job of the agent

You can talk to it while it works, and nothing you had before is overwritten.

```mermaid
flowchart LR
  start(["You approve<br>or ask for<br>a change"]):::you --> read["Reads your rules,<br>your style and the<br>skill for this step"]:::agent
  read --> work["Does only<br>this step"]:::agent
  note(["Your notes<br>meanwhile"]):::you -.-> work
  work --> write["Saves a<br>new version"]:::agent
  write --> check["The app checks<br>the files"]:::app
  check --> ok(["You look<br>at the result"]):::you
  ok -->|"change it"| start
  ok -->|"approve"| next["Next step"]:::app
  classDef you fill:#FFC83D,stroke:#8A6400,color:#17191C
  classDef agent fill:#0B7F76,stroke:#064F49,color:#FFFFFF
  classDef app fill:#17191C,stroke:#8B93B0,color:#FFFFFF
  classDef file fill:#EDEDEA,stroke:#8B8D87,color:#17191C
```

Everything runs on your own computer, except the AI service your agent uses.

## What it does

- **Many brands.** Each has its own folder, language, voice, colours, rules, skills, content plan, products and logins.
- **Set up by chat.** Describe the brand or answer a short interview. You see a draft before anything is saved.
- **Your style, not ours.** Paste a script you like, name creators you like, or let the agent suggest a style for your brand. It is kept in the brand, and every script and edit follows it.
- **Six steps per video.** Script, recording, first 30 seconds, full video, captions and covers, publish.
- **A progress strip that follows you.** On every page you see which step each video is at, how long it has taken and about how long is left.
- **Talk to the agent while it works.** Add an idea or a change without stopping it, or ask how it is going.
- **Speak instead of typing.** Every text box has a microphone button that writes what you say.
- **A teleprompter that follows your voice.** Open it from the script, read aloud, and it moves to the next line when you finish one. You can record your voice at the same time.
- **Image and text posts.** From an idea, a topic or a trend: a different text for each platform, with an image in the brand's colours, an AI picture, your own photo, or no image.
- **Changes to a brand can be undone.** The brand guide, style, rules, skills, plan and products are plain text files with a history.
- **It never posts for you.** It fills in the page in Chrome. You check it and press Post.
- **The right account.** Each brand remembers its account on each platform. Autofill stops if another one is open.
- **Light and dark, in four languages.** The app is in English, Arabic (right to left), Thai and Malay. The videos can be in any language you choose for the brand.

## Install

**The easy way: let an agent do it.** Open Codex, Claude Code or OpenCode on your computer and paste this. It asks before it installs anything:

> Install One Content Hub on my computer. Follow INSTALL-WITH-AN-AGENT.md in https://github.com/moalbukaai/one-content-hub

[What the agent will do](INSTALL-WITH-AN-AGENT.md)

**By hand.** You need:

- Linux, or Windows 10 or 11. macOS may work but is not tested.
- Python 3.11 or newer, Node 20 or newer, ffmpeg and git.
- Google Chrome, for filling in the upload pages and drawing the images of posts.
- One AI agent: [Claude Code](https://code.claude.com/docs), [Codex CLI](https://github.com/openai/codex) or [OpenCode](https://github.com/anomalyco/opencode). If you have none, the app offers to download one. Their own prices, limits and terms apply.

On Ubuntu or Debian, `sudo apt install python3-venv ffmpeg git` adds the parts that are often missing. On Windows, `winget install Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg Git.Git Google.Chrome` does; open a new terminal afterwards.

**1. Get the project**

```bash
git clone https://github.com/moalbukaai/one-content-hub.git
cd one-content-hub
```

**2. Install what it uses**

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm install
```

On Windows, in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
npm.cmd install
```

More detail: [Getting started](docs/manual/getting-started.md).

For subtitles from your recordings, also run `.venv/bin/pip install faster-whisper` (Windows: `.venv\Scripts\pip install faster-whisper`).

**3. Start the app**

```bash
.venv/bin/python app/server.py
```

On Windows: `.venv\Scripts\python app\server.py`

Open http://127.0.0.1:8791. Press Ctrl+C in the terminal to stop it.

**4. Choose your agent.** The first screen shows which agents and which voice model are on this computer. Press **Download** next to one that is missing. Nothing is downloaded before you say yes: the agents come from the makers' official npm packages and go in your own user folder. Then sign in once, in a terminal, with the command the app shows:

| Agent | Command |
| --- | --- |
| Claude Code | `claude` |
| Codex CLI | `codex login` |
| OpenCode, version 2 | `opencode auth login` |

OpenCode works with models from many companies, and you choose the model in Settings. Models marked free may keep what you send, so read their terms first.

**To update later**, stop the app and run these, then start it again. Your brands and videos stay as they are.

```bash
git pull
.venv/bin/pip install -r requirements.txt
npm install
```

## How to use it

This is the short version. The [manual](docs/manual/README.md) has every step.

### 1. Create a brand

Describe it in the chat, in your own words and language, or press **Interview me** and answer a few questions. You see a draft and save it when it is right. Add more brands at any time and switch between them at the top left. See [Create a brand](docs/manual/create-a-brand.md).

![The chat that creates a brand](docs/chat.png)

### 2. Check what the agent follows

The **Brand** page holds the name, colours, guide, style, rules, plan, products and skills. Edit them by hand or press **Change it by chat**. Every text keeps its older versions. See [The Brand page](docs/manual/brand-page.md).

![The Brand page](docs/brand.png)

### 3. Make a video

Press **New video**, or start from an idea on the **Plan** page. Each video goes through six steps:

| Step | The agent | You |
| --- | --- | --- |
| Script | Writes it | Edit any line, ask for changes, approve |
| Recording | Waits | Record yourself and upload the files |
| First 30 seconds | Edits a short preview | Check the style, captions and pace |
| Full video | Renders the whole video | Watch it, ask for changes, approve |
| Caption and covers | Writes a text for each platform and makes three covers | Change what you like, approve |
| Publish | Fills in the upload page | Check the page and press Post |

You can go back to an earlier step, and you can work on another video while the agent is busy. See [Plan and new videos](docs/manual/plan.md) and the video chapters, starting with [the script](docs/manual/video-script.md).

**Teleprompter.** Press **Open teleprompter** on the script or recording step. Press **Follow my voice** and read: the next line lights up when you finish one, and it waits if you stop or say something else. Press **Record my voice** to record while you read. See [Recording and teleprompter](docs/manual/video-recording.md).

![The teleprompter](docs/teleprompter.png)

**Speak instead of typing.** Press the microphone in a text box, or Alt+V. The app uses its own voice model, which it downloads only after you say yes (about 360 MB). Where the computer is too weak for it, or the language is one it does not know, the browser's speech service is used, which may send the sound to its maker. See [Speaking instead of typing](docs/manual/speaking.md).

The model is [Cohere Transcribe 2 Nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) (Apache 2.0) run by [transcribe.cpp](https://github.com/handy-computer/transcribe.cpp) (MIT).

Browsers give the microphone only to a page opened from `localhost` or `https`. On the computer where the app runs, `http://localhost:8791` always works, also when `HUB_HOST` is set. From another device with a plain `http` address, the arrow keys still work, but the voice does not. With [Tailscale](https://tailscale.com/kb/1242/tailscale-serve), `tailscale serve --bg http://<HUB_HOST>:8791` gives your own devices a private `https` address; add its name to `HUB_NAMES`.

**While the agent works.** The last version of the video stays on the page. **Add to the work** gives the working agent your note, and **Ask how it is going** gets you an answer without disturbing it. See [Editing](docs/manual/video-editing.md).

### 4. Write a post

The **Posts** page makes image and text posts for Facebook, LinkedIn, Instagram and TikTok.

![A post: the text for each platform beside its image](docs/post.png)

1. Write or say an idea or a topic. Or press **Find trends**: the agent searches the web for recent news that fits the brand and shows each one with its source. Open the source before you post about it.
2. Choose the platforms, the language and the kind of image.
3. Press **Talk it through** to answer a few short questions first, or **Write it now**.
4. Edit the texts and the image, or ask the agent for a change. Then press **Approve post**.
5. Post it with **Autofill**, as described below.

| Image | What it is | Cost |
| --- | --- | --- |
| Designed image | A tip, quote, list or number in the brand's colours, font and logo. You can change every word | Free, made on your computer |
| AI picture | A photo or drawing. Made by Codex with its own sign-in, or by an image service with your own key (**Settings**) | Counts towards your Codex plan, or is charged by the service |
| My own image | A JPG, PNG or WebP that you upload | Free |
| No image | Text only, for Facebook and LinkedIn | Free |

See [Image and text posts](docs/manual/posts.md).

### 5. Post it

![The publish step: texts for each platform, the finished video and the Autofill button](docs/publish.png)

1. On the **Brand** page, under **Posting accounts**, press **Log in** once for each platform. A normal Chrome window opens, you log in on the platform's own page, then close it.
2. On the video's **Publish** step, or on an approved post, choose the platform and press **Autofill**.
3. The first time, confirm that the right account is open.
4. Check the page in Chrome and press Post yourself. The app then records the post.

Autofill works with YouTube, TikTok, Instagram, Facebook and LinkedIn. TikTok may accept only videos on its web page. The app then says so, and you post the image from your phone. These sites change their pages, so a field may need to be filled in by hand until the app is updated. You are responsible for following each platform's rules. See [Texts, covers and publishing](docs/manual/publishing.md).

### 6. See your numbers

Add your YouTube channel ID on the **Brand** page to see the views of your latest videos on the dashboard. See [Dashboard](docs/manual/dashboard.md).

## Settings

Set these as environment variables before you start the app, for example `HUB_PORT=9000 .venv/bin/python app/server.py`.

| Setting | What it does | Default |
| --- | --- | --- |
| `HUB_HOST` | Address to listen on. There is no login page, so never use a public address | `127.0.0.1` |
| `HUB_PORT` | Port | `8791` |
| `HUB_NAMES` | Other host names that may open the app, separated by commas | none |
| `HUB_HOME` | Where `brands/` and `data/` are kept | this folder |

See [all variables and how to open the app from another device](docs/manual/files-and-privacy.md#environment-variables), and [Settings](docs/manual/settings.md) for the choices inside the app.

## Your data

Brands and videos are folders in `brands/`. Settings, chats and Chrome logins are in `data/`. Git ignores both. There is no account and no tracking. What you type, and the files the agent reads for a job, go to the AI service you chose. If you add a key for an image service, it is kept in `data/image-service.json`, which only your user can read, and the description of each picture goes to that service. If you add a YouTube channel ID, the app reads that channel's public feed.

Each brand has its own Chrome logins. The first time you use Autofill on a platform, you confirm which account is right, and its name is kept in the brand's `brand.json`. After that, Autofill stops before filling anything in if another account is open. When the page does not show its account, the app asks you to check.

To make a backup, stop the app and copy the `brands/` and `data/` folders. Keep `data/` private, because it holds your Chrome logins and your image key. See [Files, privacy and other devices](docs/manual/files-and-privacy.md).

## If something goes wrong

| What you see | What to do |
| --- | --- |
| The agent is not found or not signed in | Run its command from step 4 of the installation, then press **Check again** in Settings |
| The page does not open | Check that the terminal still runs the app, and that no other program uses port 8791 |
| Autofill says you are not logged in | Log in in the window that opens, close it, then press **Autofill** again |
| Autofill says another account is open | Switch the account in Chrome, then press **Try again** |
| A field says **By hand** | Fill in that field yourself on the page. The rest is done |

All messages are in [Problems and solutions](docs/manual/troubleshooting.md). For anything else, open an issue and say what you did, what happened and what the terminal shows. Remove private details first.

## How it is built

A Python web server in `app/`, plain JavaScript pages in `app/web/` with no build step, and `app/template/` as the start of a new brand. `node --test` checks how the teleprompter follows a script. See [For developers](docs/manual/developer.md).

To add a language to the app, copy `app/web/lang/ms.json`, translate the right side of each line, and add the language to `UI` in `app/web/js/i18n.js`. A text that has no translation is shown in English.

## Contribute

Help is welcome. `main` holds the released version and `dev` holds the next one. Start your branch from `dev` and open the pull request into `dev`. [CONTRIBUTING.md](CONTRIBUTING.md) has the steps.

Found a security problem? See [Security](SECURITY.md).

Looking for something to work on? The [roadmap](ROADMAP.md) has ideas that nobody has built yet, such as views from every platform and a built-in agent for free models.

## Licences

One Content Hub is under the [MIT licence](LICENSE): free for private and business use, as long as the copyright line stays in copies.

Parts made by others keep their own licences:

- **Remotion** makes the videos. It is free for individuals and companies of up to three people. Larger companies need [their own Remotion licence](https://www.remotion.dev/license).
- **IBM Plex Sans** fonts are under the SIL Open Font License, included in `app/web/fonts/plex-LICENSE.txt`.

Claude Code is a product of Anthropic, Codex of OpenAI, and OpenCode of Anomaly. This project is not affiliated with any of them.

## Made by

© 2026 Mohamad Albukaai

[YouTube](https://youtube.com/@moalbukaai) · [TikTok](https://tiktok.com/@moalbukaai) · [Instagram](https://instagram.com/moalbukaai) · [Facebook](https://facebook.com/moalbukaai) · [LinkedIn](https://www.linkedin.com/in/mohamadalbukaai) · [Website](https://mohamadalbukaai.com)
