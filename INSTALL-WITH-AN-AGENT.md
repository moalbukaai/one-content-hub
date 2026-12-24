# Install with an agent

You don't have to type the commands yourself. Open an AI agent that can work on your computer, such as Codex, Claude Code or OpenCode, and paste this:

> Install One Content Hub on my computer. Follow INSTALL-WITH-AN-AGENT.md in https://github.com/moalbukaai/one-content-hub

It tells you what it wants to install, asks before it does, and gives you the address to open at the end. You sign in to your accounts yourself. If you prefer to do it by hand, see [Getting started](docs/manual/getting-started.md).

What your computer needs: Linux, or Windows 10 or 11, and some power, because it renders videos. 16 GB of memory and 10 GB of free disk space are a comfortable start. macOS may work but is not tested.

---

## Steps for the agent

You are installing this app for the person you are talking with. They may never have used a terminal, so explain in short, simple sentences, in their language.

**Rules**

- Before you install a program on the system, name it, say why it is needed, and wait for a yes. Install only from the sources named here.
- If a step needs an administrator password, give the person the command and let them run it. Never ask for a password, a key or a code, and never type one.
- Never sign in to an account, and never open or copy files that have nothing to do with this installation.
- Leave the app on its normal address, `127.0.0.1`. Do not open it to the network or the internet.
- If the folder `one-content-hub` already exists, do not delete or replace it: it may hold the person's brands and videos. Follow **To update** at the end.
- If a step fails, stop, show the error and what you suggest. Do not work around it silently.

**1. Look at the computer.** Find the system, the free disk space and the memory. Check these versions: Python 3.11 or newer, Node 20 or newer, ffmpeg, git, and Google Chrome. Tell the person what is there and what is missing.

**2. Install what is missing,** after their yes.

- Ubuntu or Debian: `sudo apt install python3-venv ffmpeg git`. If Node is older than 20, use the instructions on https://nodejs.org. Chrome is at https://www.google.com/chrome.
- Windows, in PowerShell, only the missing ones: `winget install Python.Python.3.12 OpenJS.NodeJS.LTS Gyan.FFmpeg Git.Git Google.Chrome`. New programs are found only in a new terminal.

**3. Get the project.** Ask where it should go; the home folder is a good default.

```bash
git clone https://github.com/moalbukaai/one-content-hub.git
cd one-content-hub
```

**4. Install its parts.** They stay inside the project folder.

Linux:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt faster-whisper
npm install
```

Windows, in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt faster-whisper
npm.cmd install
```

**5. Start it** as a program that keeps running after your command ends, and tell the person how they start it next time.

- Linux: `.venv/bin/python app/server.py`
- Windows: `.venv\Scripts\python app\server.py`

**6. Check it.** `http://127.0.0.1:8791/api/hub` answers with JSON. If the port is taken by another program, set `HUB_PORT` to a free one.

**7. Hand over.** Tell the person:

- Open http://127.0.0.1:8791 in the browser.
- The first screen shows which agents and which voice model are on the computer, with a **Download** button for a missing one. Nothing is downloaded before they say yes.
- If their agent is not signed in, the app shows the command. They run it themselves.
- Then press **Create your first brand** and describe it, or press **Interview me**.
- Their brands and videos are in the `brands` folder. Copying the `brands` and `data` folders is a full backup; `data` holds their logins, so it should be kept private.
- To stop the app, and the exact command to start it again.

**To update** an app that is already there: check in the app that nothing is being made, stop it, run `git pull` in its folder, repeat step 4 without making `.venv` again, and start it. Brands and videos stay as they are.
