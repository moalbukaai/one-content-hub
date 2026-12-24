# Security

## Report a problem

Please do not open a public issue for a security problem. On this repository's page on GitHub, open **Security**, then **Report a vulnerability**. Say what you found and how to repeat it. Leave out passwords, keys and private files.

## How the app protects you

- It listens only on your own computer (`127.0.0.1`) and refuses other addresses and requests from other websites.
- It never asks for your passwords. You log in on the platforms' own pages, in a Chrome window of its own for each brand.
- It never presses Post. It fills in the page, and you check it.
- It downloads nothing before you say yes. The voice model is checked against a fixed fingerprint.
- Your brands, videos and logins stay in the folders `brands` and `data`. Both are left out of git.

## What you should know

- The agent (Claude Code, Codex or OpenCode) works with files and runs commands in the brand's folder. Only add skills and texts that you trust, because the agent follows them.
- What the agent reads for a job goes to the AI service you chose.
- `data` holds your logins. Keep it private, and do not share a copy of it.
- Do not open the app to a network or the internet. It has no login of its own.
