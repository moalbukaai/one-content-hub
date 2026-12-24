# Getting started

This chapter takes you from an empty computer to the first brand.

[Contents](README.md) · Next: [Around the app](around-the-app.md)

## What you need

- Linux, or Windows 10 or 11. macOS may work but is not tested.
- Python 3.11 or newer, Node 20 or newer, ffmpeg and git.
- Google Chrome, for [Autofill](publishing.md#autofill) and for drawing [the images of posts](posts.md#designed-image).
- One agent: Claude Code, Codex CLI or OpenCode. The app can [download one](#download-an-agent). Each has its own prices, limits and terms.

On Ubuntu or Debian, `sudo apt install python3-venv ffmpeg git` adds the parts that are often missing.

On Windows, type this in PowerShell, answer its questions, then open a new PowerShell window:

```powershell
winget install Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg Git.Git Google.Chrome
```

## Install

The easy way is to let an agent do it: see [Install with an agent](../../INSTALL-WITH-AN-AGENT.md). To do it yourself, follow these steps.

The commands below are typed in a terminal (the window where you give the computer text commands).

1. Get the project:

   ```bash
   git clone https://github.com/moalbukaai/one-content-hub.git
   cd one-content-hub
   ```

2. Install what it uses:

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

3. So that the agent can write down what you say in your recordings, for subtitles, also run:

   ```bash
   .venv/bin/pip install faster-whisper
   ```

   On Windows: `.venv\Scripts\pip install faster-whisper`.

## Start and stop

1. In the project folder, run `.venv/bin/python app/server.py`. On Windows: `.venv\Scripts\python app\server.py`.
2. Open `http://127.0.0.1:8791` in your browser.
3. To stop the app, press Ctrl+C in the terminal.

Stopping the app also stops any work the agent is doing. After the next start, that work shows as stopped with the message "The app restarted while this was running". Press **Try again** on the video.

To start with other settings, such as another port, see [environment variables](files-and-privacy.md#environment-variables).

## Update

1. Stop the app.
2. Run:

   ```bash
   git pull
   .venv/bin/pip install -r requirements.txt
   npm install
   ```

   On Windows, use the two commands with `.venv\Scripts\pip` and `npm.cmd` from [Install](#install).

3. Start the app again.

Your brands and videos stay as they are. A page that is still open in the browser reloads by itself once the app has new page files, but not while you are typing, uploading or watching.

## The first screen

The first time you open the app you see the welcome screen.

![The welcome screen with the six steps, the list of agents with Download buttons and the Voice box](images/first-screen.jpg)

| On the screen | What it does |
| --- | --- |
| **Language** | The [language of the app](around-the-app.md#language-of-the-app) |
| **Dark theme** | Switches between light and dark |
| **Create your first brand** | Goes to the [brand chat](create-a-brand.md). The button says **Continue** when a brand already exists |
| The six steps | A short picture of how a video is made |
| **What stays with you** | What is kept on your computer and what goes to the AI service |
| **Choose your agent** | The three agents, whether they are on this computer, and **Download** for a missing one |
| **Voice** | The [voice model](speaking.md#the-voice-model) for the teleprompter and the microphone |

If you press **Create your first brand** and no agent is ready, a box says **No agent is ready yet**. Press **Show me the agents** to go to the list, or **Continue without it** to carry on. Without a ready agent the chat cannot answer, but you can still [set up a brand by hand](create-a-brand.md#set-it-up-by-hand).

You can see this screen again from [Settings](settings.md#about).

## Download an agent

The app looks for Codex, Claude Code and OpenCode on the computer. A missing one says **Not on this computer yet**.

1. Press **Download** beside it.
2. Read the question. It says who makes the agent, the name of its official package on npm (the download service that comes with Node) and about how much space it takes.
3. Press **Yes, download**, or **Cancel**.

While it downloads you see **Downloading. You can go on meanwhile.** Only one download runs at a time, and there is no button to stop it.

| Agent | About this much space |
| --- | --- |
| Codex | 420 MB |
| Claude Code | 620 MB |
| OpenCode | 1100 MB |

The agent is installed in `~/.local` (on Windows in npm's folder, `%APPDATA%\npm`), so no administrator password is needed. The download needs Node, and at least 1 GB of free space more than the agent takes. Nothing is downloaded before you say yes.

## Sign in to an agent

An agent that is installed but not ready is shown with a message in red, such as "Installed, but not signed in". Below the list, the app shows the command to type. You sign in once, in a terminal on the computer that runs the app. The app never sees your password.

| Agent | Command |
| --- | --- |
| Codex | `codex login` |
| Claude Code | `claude` |
| OpenCode | `opencode auth login` |

When your terminal does not know the short command, the app shows it with the full path of the program. On Windows the command is made for PowerShell, for example `codex.cmd login`.

Then press **Check again**. A ready agent says "Signed in, ready" (OpenCode says "Installed, ready").

OpenCode needs version 2 and at least one model. Otherwise it says "Installed, but it needs version 2 and a model".

## Choose an agent

Click the round button beside an agent. The app answers, for example, "Codex will do the next work". The choice is for all brands and can be changed at any time, here or in [Settings](settings.md#agent). A new installation starts with Codex selected.

## Model for OpenCode

OpenCode can use models from many companies. A model is the part that does the thinking. When OpenCode is the chosen agent, a list called **Model for OpenCode** appears.

- **OpenCode’s own choice** leaves the choice to OpenCode.
- Any other line is one model. The choice is saved at once.

Models marked free may keep what you send. Check their terms first.
