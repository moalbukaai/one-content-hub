# Files, privacy and other devices

Where your work is kept, what leaves your computer, and settings for people who want to change how the app runs.

[Contents](README.md) · Previous: [Settings](settings.md) · Next: [Problems and solutions](troubleshooting.md)

## Where the files are

Everything is in two folders inside the project folder, for example `~/one-content-hub`. `HUB_HOME` can [move them](#environment-variables).

| Folder | What is in it |
| --- | --- |
| `brands/<brand>/` | One brand |
| `brands/<brand>/brand.json` | Name, handle, language, colours, confirmed accounts |
| `brands/<brand>/BRAND.md`, `STYLE.md`, `CLAUDE.md`, `CONTENT_PLAN.md`, `PRODUCTS.md` | The texts the agent follows |
| `brands/<brand>/.claude/skills/` | Skills that are on |
| `brands/<brand>/input/` | Your recordings |
| `brands/<brand>/content/<video>/` | Work files: script versions, previews, edit notes, images of posts |
| `brands/<brand>/output/<video>/` | Finished files: `video`, `captions`, `thumbnail`, `script.md` |
| `brands/<brand>/remotion/` | The code that builds the videos |
| `brands/<brand>/logo.png` | The logo (or `.jpg`, `.webp`) |
| `brands/<brand>/.hub/` | The brand's database, job logs, skills that are off |
| `data/hub.db` | App settings and the brand chats |
| `data/browsers/<brand>/` | Chrome logins of each brand |
| `data/image-service.json` | Your image key |
| `data/speech/` | The voice model |
| `data/tmp/` | Temporary files of the agents |
| `data/chat/` | Working files of the chats |

The app fills `output/<video>/` again each time you approve the full video or the captions. It replaces only the files it made there before, and leaves files you added yourself. A file of yours with the same name as one of the app's files is replaced. The work files in `content/` are not deleted by the app; delete them yourself when you no longer need them.

## Backups

1. Stop the app.
2. Copy the `brands/` and `data/` folders.

To restore, put them back and start the app. Keep `data/` private, because it holds your logins and your image key. You can leave out `data/tmp/` and `data/speech/` (the model can be downloaded again).

## Privacy: what goes where

There is no account and the app sends no usage data. This is what goes to others:

| What | Goes to | When |
| --- | --- | --- |
| Your messages, the brand's texts, scripts and other files the agent reads | The AI service of your agent | Every job and chat |
| Web searches and pages the agent opens | The web | Trends, post writing, and whenever the agent looks something up |
| The picture description | Your image service, or Codex | When an AI picture is made |
| Your voice | Nowhere, with the Professional model. The browser's maker, with the browser's service | While listening |
| The channel ID | YouTube's public feed | If you add an ID |
| Video, texts and images | The platform | When you use Autofill |
| Download requests | npm, Python's package service and Hugging Face | Only after you press a download button |

Programs that an agent runs during a job may also use the network. Each agent has its own terms for what it keeps. Models marked free may keep what you send.

## What the agents may do

The agents run on your computer with limits set by the app. Chats may read but not change files. For jobs, the instructions say to work only on the one video, not to post anything and not to change the original recording. How strictly this is enforced depends on the agent: Codex runs in a sandbox that may write in the brand's folder and use the network, Claude Code and OpenCode are given a list of allowed tools and commands.

## Memory and temporary files

Rendering video can use all the memory and freeze a computer. On Linux with systemd (the part of the system that manages running programs), all agents and what they start get together at most 60% of the memory, and never less than 3 GB. If a render needs more, only that program is stopped, and the agent is told to try again with less. Other programs go first for the processor. Windows has the same limit. On Linux without systemd, and on macOS, there is none.

Temporary files of renders are kept in `data/tmp/` on the disk. Files older than a day are removed, and the folder is emptied when the app starts and stops.

## Open the app from another device

The app listens only on your own computer unless you change it. It has no login page: anyone who can reach it can use it. Never put it on a public address.

On your own private network:

```bash
HUB_HOST=192.0.2.10 .venv/bin/python app/server.py
```

Then open `http://192.0.2.10:8791` from the other device. Replace the example address with your computer's address on the private network. To use a name instead of an address, add it to `HUB_NAMES`. On the computer itself, `http://localhost:8791` still works.

Over plain `http`, everything works except the microphone, because browsers block it there. For an `https` address, one way is [Tailscale](https://tailscale.com/kb/1242/tailscale-serve): `tailscale serve --bg http://<HUB_HOST>:8791` gives your own devices a private `https` address. Add its name to `HUB_NAMES`.

Autofill and **Log in** always open Chrome on the computer that runs the app, not on your other device. Watching the edit uses a second port, 3015, at the same address; over `https` the browser may refuse to show it.

## Environment variables

An environment variable is a setting given to a program when it starts, like `HUB_PORT=9000 .venv/bin/python app/server.py`.

| Variable | What it does | Default |
| --- | --- | --- |
| `HUB_HOST` | Address to listen on | `127.0.0.1` |
| `HUB_PORT` | Port of the app | `8791` |
| `HUB_NAMES` | Other host names that may open the app, separated by commas | none |
| `HUB_HOME` | Folder where `brands/` and `data/` are kept | the project folder |
| `HUB_REMOTION_PORT` | Port of Remotion Studio, for watching the edit | `3015` |
| `HUB_CHROME_ARGS` | Extra options for Chrome. When set, the app does not look for the desktop's display settings itself | none |

For automated tests only. Do not set these in normal use.

| Variable | What it does |
| --- | --- |
| `HUB_FAKE_AGENT`, `HUB_FAKE_CHAT`, `HUB_FAKE_TRENDS`, `HUB_FAKE_PICTURE` | Run a stand-in program instead of an agent |
| `HUB_TEST_YOUTUBE`, `HUB_TEST_TIKTOK`, `HUB_TEST_INSTAGRAM`, `HUB_TEST_FACEBOOK`, `HUB_TEST_LINKEDIN` | Use a test page instead of the platform |
| `HUB_TEST_LIMIT`, `HUB_TEST_SHOW`, `HUB_TEST_UNSURE`, `HUB_TEST_WHO` | Shorter waiting times in Autofill, in seconds |

The app sets `HUB_BIND` and `HUB_BIND_PORT` itself when it starts Remotion Studio.
