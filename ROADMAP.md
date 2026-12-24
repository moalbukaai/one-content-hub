# Roadmap

Ideas for what comes next. Nothing here is built yet, and there are no dates. Every item is open for help.

To take one, open an issue that names it and says how you would do it. When we agree, follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Views from every platform

The posts chart covers all five platforms, but the views chart shows only YouTube.

**First: one chart for all platforms**

- A menu to show all platforms or only one.
- YouTube keeps updating by itself. For the others, you type the views next to each post.
- The app keeps older numbers, so growth is visible.
- Each brand shows only its own numbers.

**Then: automatic numbers through the official APIs**

| Platform | What is known so far |
| --- | --- |
| Instagram | [Insights API](https://developers.facebook.com/docs/instagram-platform/insights) for professional accounts. Needs a Meta developer app |
| Facebook | [Video insights](https://developers.facebook.com/docs/video-api/guides/insights) for videos and Reels on a Page. Needs a Meta developer app |
| TikTok | The [Display API](https://developers.tiktok.com/docs/en/display-api-get-started) gives views of public videos. Needs TikTok's approval |
| LinkedIn | The API is [only for registered organizations](https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review), so typed numbers may have to stay |

To find out first: can people read the numbers of their own Instagram account and Facebook Page without an app review by Meta?

Please do not read the numbers from logged-in browser pages. It breaks often, and it can put people's accounts at risk.

## A built-in agent for free and open models

Today the app needs Claude Code, Codex or OpenCode. OpenCode already offers some free models. A small agent of our own would let people start without installing one of them.

- Works with open models on the user's own computer, for example through Ollama, and with any service that has an OpenAI-compatible API.
- Follows the same rules as the other agents: it works only inside the brand's folder, waits for approval at every step, and never posts.
- Says clearly which models are good enough for scripts, and which can also edit videos.
- Says clearly when a service keeps what people send.

## Easier to start

- **macOS.** Linux and Windows are supported. macOS needs somebody with a Mac to test it.
- **One command to install.** It checks what is missing and says how to get it.
- **Install by asking an agent.** Paste the project's link into Claude Code, Codex or OpenCode, and it sets up everything.

## Smaller ideas

- More languages for the app. See "How it is built" in the [README](README.md).
- Autofill for more platforms.
- Automatic tests that run on every pull request.
