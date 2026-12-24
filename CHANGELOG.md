# Changelog

What changed, newest first. Each entry says what is new and why. The pull requests hold the details.

## 2026-12-24

### Added

- **Three diagrams in the README**: the workflow, the orchestration and one job of the agent.
- **The README says what the project is**: an agent workspace and orchestration app, which leads the agent you already have.
- **The maker is named** in every code file, when the app starts and in `CITATION.cff`, and a test keeps it there. Your own brands and videos carry no name but yours.
- **A security page** (`SECURITY.md`): how to report a problem, how the app protects you and what to watch for.
- **Every brand has its own style.** The interview asks if you have a way of telling things that you like: a script of your own, creators you like, or a description. If not, the agent suggests one for your brand. It is kept in **Style** on the Brand page and wins over the agent's defaults. Before, every brand got the same habits.
- **An agent can install the app for you.** Paste one sentence in Codex, Claude Code or OpenCode, and it follows `INSTALL-WITH-AN-AGENT.md`. It asks before it installs anything. Before, you had to type the commands yourself.
- **The live edit is part of the video page.** Remotion Studio sits beside the part where you talk to the agent, and you switch between it and your last version. Before, it opened in a window over the page.
- **The part where you talk to the agent can be wider or narrower.** Drag the line between it and the video. The width is remembered. Before, long requests and answers had only a narrow column.
- **One Content Hub runs on Windows.** Agents, the live edit, Autofill, images, the voice model and the editing scripts work on Windows 10 and 11, with the same memory limit. Before, only Linux could run it, and many creators use Windows.
- **A user manual** in `docs/manual/` with every page and button, the messages the app shows, and a chapter for developers. Before, the README was the only description, and many features were not in it.
- **The app gets its own tools.** The first screen checks if Claude Code, Codex, OpenCode and the voice model are on the computer. What is missing gets a Download button, and nothing is downloaded before you say yes. Before, you had to install an agent in a terminal first. The same list is in Settings.
- **Speak instead of typing.** A microphone button in every text box writes what you say at the cursor, with the same speech engine as the teleprompter. Typing long ideas and notes was slow.
- **The microphone is always in view** in the chats and in every large text box, so everything can be done without typing.
- **The video stays on the page while the agent edits it again.** Before, it disappeared as soon as you asked for a change, so you could not look for the next one. Notes to the working agent can carry the time in the video.
- **Write a post by talking.** The agent asks a few short questions, says what it will write, and writes it when you agree. Before, a short topic gave a general post, because the agent could not ask anything.
- **The sidebar closes to a strip of icons**, for more room, and the app's name opens the home page.

### Changed

- **The pictures show an invented example brand**, a small bakery called Slow Oven. The old demo video is gone; new explainer videos follow. Before, they showed the maker's own brand.
- **The starting texts of a new brand are neutral.** They no longer decide the structure of a script, the look of the captions, the pace or the effects. What you leave open, the agent chooses for your brand and tells you. Brands you already have stay as they are.
- **The project is sorted into folders**, so a part is found quickly: `app/api`, `agents`, `content`, `publishing`, `voice` and `system`, and the page files in `app/web/js`, `css` and `fonts`. The big files are split, with one file for each page and each platform. The app works as before and starts with the same command. Before, all files were in one folder. If you update by copying files over the old ones, you may delete the old `app` folder first; your brands and data are not in it.
- **Every pull request is tested by itself**, on Linux and on Windows: brands, videos, posts, settings, safety rules and all pages. Before, only the teleprompter had tests.
- **A render can no longer freeze the computer.** On Linux, the agents and everything they start together get at most 60% of the memory, and other programs go first. If a render needs more, only that render is stopped and the agent tries again with less. Temporary files of renders are kept on the disk and cleaned up; before, they stayed in memory.
- **The app's own voice model is now the standard.** It understands dialects better and keeps the sound on your computer. The browser's service is offered only where the model cannot run well, and used for languages it does not know, such as Thai and Malay.

### Fixed

- **Remotion is updated to 4.0.551**, because libraries it uses had known security problems. After this update, run `npm install` once.
- The switches that turn a skill on or off were invisible.
- Short lines of your own script, such as "Done", were translated where the script is only shown.
- The live edit opened a second port that other devices in the network could reach. It is now open to this computer only.
- The README named a **Write the post** button that the app no longer has, and pointed to the wrong installation step for signing in.
- English spoken in a text box could come out as Arabic: the brand's language was always given to the model as a hint. It now finds out the language by itself, and a small button fixes one language while you speak.
- In the brand chat, the agent changed to the language of the videos as soon as the owner named it. It now keeps talking in the owner's language.
- An empty box appeared above a text box before speaking.
- A page sometimes did not open until it was refreshed, because it started before all parts of the app were loaded.
- While creating a new brand, the microphone followed the language of the brand that was open. With a Thai or Malay brand open, it did not use the voice model.
- In Arabic, the microphone of some text boxes was drawn outside the box.
- "Listening" was not translated beside the microphone.
- The voice buttons did nothing when the app was open at a plain `http` address, because browsers block the microphone there. The app now also opens at `localhost` on its own computer, and the buttons explain the problem and link to the right address.
- On the Brand page, unsaved basics were lost when the page reloaded after adding or removing a logo, adding or switching a skill, or pressing **Forget**. They now stay, and are saved when you leave the page.
- Changing the description of an AI picture gave no warning, so the old picture could be approved unnoticed. It now warns, and approving asks first. A request to the agent no longer makes a new picture just because you had changed the description.
- With thumbnail place A empty and B chosen, Autofill uploaded B as the main thumbnail without a word. It now asks you to fill A first.
- Removing the logo, removing a plan idea, **Start over** in the post chat and **Use this** on a trend during a chat destroyed something without a question. They ask first now.
- The calendar ignored the status tabs. It now follows them, and the **Date** filter, which had no effect there, is hidden in the calendar.
- A YouTube post recorded as scheduled stayed scheduled after it was public. It is now marked as posted, with the time and link from the channel's feed. For any scheduled post whose time is over, the dashboard list says **Time has passed**.
- The README in a video's output folder said the work files are deleted, but the app never deletes them. The text is corrected. Filling that folder again also removed files you had put there yourself; now only the app's own files are replaced.

## 2026-12-23

### Added

- **Progress strip on every page.** Shows each video that is uploading, being made or ready to check, with its step, the time so far and about how much is left. Before, you had to open the video's page to see this. The estimate comes from the brand's earlier videos.
- **Talk to the agent while it works.** "Add to the work" gives a working agent a new idea or change. If it finishes before it has done it, the app sends it back in the same conversation, so no note is lost. "Ask how it is going" is answered by a second agent that can only read.
- **Record your voice in the teleprompter.** Listen, then keep it, record again or delete it. Kept recordings go to the Recording step.
- **Teleprompter** that lights up the next line when you finish one ([#5](https://github.com/moalbukaai/one-content-hub/pull/5)).
- **Optional speech engine** for the teleprompter, for better results with dialects. It is downloaded only if you choose it, because it needs a stronger computer ([#8](https://github.com/moalbukaai/one-content-hub/pull/8)).
- **Image and text posts** from an idea, a topic or a trend ([#4](https://github.com/moalbukaai/one-content-hub/pull/4)).

### Fixed

- The teleprompter could listen to the wrong microphone and hear nothing. You now choose it, and see the sound level and the words it hears ([#7](https://github.com/moalbukaai/one-content-hub/pull/7)).
- The page's scrollbar covered the edge of the teleprompter ([#6](https://github.com/moalbukaai/one-content-hub/pull/6)).
- A voice recording in a WebM file was labelled as a face camera video.

## 2026-12-22

- First version: brands set up by chat, six steps per video, Autofill that never posts for you, four app languages, Claude Code, Codex and OpenCode.
- README with the benefits and a demo video, and a roadmap ([#1](https://github.com/moalbukaai/one-content-hub/pull/1), [#2](https://github.com/moalbukaai/one-content-hub/pull/2)).
