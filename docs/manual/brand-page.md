# The Brand page

Everything the agent follows for one brand, and the accounts it posts with. Open it with **Brand** in the sidebar.

[Contents](README.md) · Previous: [Create a brand](create-a-brand.md) · Next: [Dashboard](dashboard.md)

## Basics

![The basics of a brand: name, handle, language, YouTube channel ID, font, colours and logo](images/brand-basics.jpg)

| Field | What it does |
| --- | --- |
| **Name** | Shown in the brand list and on images that have no logo |
| **Handle** | Shown on images of posts and in the video frame |
| **Language of the videos** | The language the agent writes in |
| **Dialect or accent (optional)** | How people really speak it |
| **YouTube channel ID (optional)** | See [below](#youtube-channel-id) |
| **Font for images (optional)** | See [below](#font-and-logo) |
| **Background**, **Text**, **Accent** | The three colours of videos and images |

The small frame beside the form shows name, handle and colours while you type. It is hidden on narrower screens.

Press **Save basics** to keep your changes. These basics win over anything different in the brand guide. Arabic, Persian, Hebrew, Urdu and a few other languages make the script and images run right to left.

Until you save, the line beside the button says **Not saved yet**. What you typed stays while you add a logo or a skill, turn a skill on or off, or press **Forget**. The app also saves it when you move to another page of the app. If a value is not accepted, such as a wrong YouTube channel ID, the app says why and saves nothing; your typing is still there when you come back to the page.

## YouTube channel ID

The ID starts with `UC` and has 24 characters. On YouTube, open Settings, then Advanced settings, and copy it. It does two things: the [Dashboard](dashboard.md#youtube-views) shows your views, and [Autofill](publishing.md#the-account-check) stops if another channel is open. If you change it, the old channel's numbers are removed. Posts you recorded stay.

## Font and logo

**Font for images (optional)** is the name of a font installed on the computer that runs the app. Leave it empty to use IBM Plex Sans.

**Logo for images (optional)**:

1. Press **Add a logo** and choose a PNG, JPG or WebP file of up to 25 MB. It is saved at once.
2. **Change logo** replaces it.
3. **Remove** asks **Remove the logo?** first. Confirming deletes the file, and this cannot be undone in the app.

The logo is used on designed images of posts. Without one, they show the brand's name.

## Guide, style, rules, plan and products

Five plain text files. Press **Edit** beside one.

| Name | File | What it holds |
| --- | --- | --- |
| **Brand guide** | `BRAND.md` | What the brand is about, who it is for, voice and look |
| **Style** | `STYLE.md` | How you tell things: openings, structure, words, pace, examples, creators you like. It wins over the agent's defaults |
| **Rules** | `CLAUDE.md` | Short sentences the agent must always obey |
| **Content plan** | `CONTENT_PLAN.md` | Topics and ideas. Ideas appear in [Plan](plan.md#ideas-from-the-content-plan) |
| **Products** | `PRODUCTS.md` | What you sell or offer, with the facts the agent may use |

To edit:

1. Change the text. The bar says **Not saved yet**.
2. Press **Save**. The change is used from the next job on.

The app also saves your text when you move to another page of the app. **Back to brand** returns. A text can be up to 200,000 characters. If the file changed since you opened it, the app says so: copy your text, reload the page and try again.

A part in [brackets] is not decided yet. The agent then chooses something that fits and tells you what it chose. A brand made before the app had **Style** opens it empty: press **Back to the original** for the headings, or ask in the chat for a style.

## Earlier versions

Every saved change of these texts, and of skill files, is kept as a version. The list on the right shows the last 50, with who made each one: **You**, **The chat**, **First version** or **Changed outside the app** (the file was edited with another program).

![The Rules text with the list of earlier versions beside it](images/earlier-versions.jpg)

| Button | What it does |
| --- | --- |
| **Go back to this** | Makes that version the current text again |
| **Back to the original** | Returns to the template's text. Shown only when the current text differs from it |

Going back makes a new version, so nothing is lost.

## Skills

A skill is a set of instructions for one kind of work, for example "how we make recipe videos".

- **content studio** holds the instructions for making videos. It is **Always on**, and you can edit its text.
- Any other skill has a switch. When it is off, the agent does not see it, and its text cannot be opened until you turn it on again.
- **View and edit its text** (or its parts) opens the files. They work like the texts above, with versions.

To add one:

1. Press **Add a skill**.
2. Fill in **Name, in English letters**, **When to use it** and **Instructions**.
3. Press **Add skill**.

Only add skills you trust, because the agent follows them. The app has no button to delete a skill; turn it off instead.

## Change it by chat

1. Press **Change it by chat**.
2. Say what should change, or press **Make the voice warmer**, **Add ten new ideas** or **Add a product**.
3. Read the **Suggested changes**.
4. Press **Save these changes**.

![A chat that changes a brand, with the suggested change and the button Save these changes](images/change-brand-by-chat.jpg)

Nothing is saved before you press the button. Changed texts keep their earlier versions. The chat can change the basics, the five texts and skill files. **Start over** removes the messages; the brand stays as it is.

## Posting accounts

Each brand has its own logins for the five platforms, so brands never post to each other's accounts.

1. Press **Log in** beside a platform. A normal Chrome window opens on the computer that runs the app.
2. Log in on the platform's own page.
3. Close that window.

The app never sees your password. Nothing is read from that window.

The first time you use [Autofill](publishing.md#the-account-check), you confirm the account. Until then the row says **No account confirmed yet**. **Forget** removes the remembered account, so the next Autofill asks again; it does not log you out. YouTube has no **Forget**: its account is the channel ID in the basics.

## Folder

The full path of the brand's folder on the computer. See [where the files are](files-and-privacy.md#where-the-files-are).

## Archive this brand

1. Press **Archive this brand**.
2. Press **Archive**.

The brand leaves the list. Its folder and videos stay where they are. Bring it back in [Settings](settings.md#archived-brands) with **Bring back**. A brand cannot be archived while the agent is working for it.

The app has no button that deletes a brand.
