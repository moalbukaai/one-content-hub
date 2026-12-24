# Video steps 5 and 6: texts, covers and publishing

The agent writes a text for each platform and makes three covers. Then the app fills in the upload page, and you press Post.

[Contents](README.md) · Previous: [Editing](video-editing.md) · Next: [Image and text posts](posts.md)

## Covers

![Three covers for one video, with Ask for a change and Approve captions and covers](images/covers.jpg)

**Cover A**, **Cover B** and **Cover C** are three different pictures. For a wide video they are meant for YouTube's A/B test (YouTube shows different thumbnails and keeps the best).

- **Make another** puts "Make another cover A:" in the request box. Finish the sentence and press **Send to the agent**.
- After approval, each cover has **Download**.

## Text for each platform

Each platform has its own tab and its own text. Changing one does not change the others. Changes save by themselves.

| Field | Where it appears | Limit shown |
| --- | --- | --- |
| Title | YouTube, and others that have one | 100 characters |
| Caption (on YouTube, description) | All | With hashtags: YouTube 5000, TikTok 2200, Instagram 2200, Facebook 5000, LinkedIn 3000 |
| Hashtags | All | Counted with the caption |
| Tags | YouTube | |
| Pinned comment (on LinkedIn, first comment) | All | |

Under the caption the app counts the characters and warns in red when over the limit. It does not cut the text.

A **Version** list appears only when a video has more than one set of texts. If a version has no text for a platform, the app offers the versions that do.

To have the agent change a text, open its tab, write under **Ask for a change** and press **Send to the agent**. The request carries the name of the open platform.

## Approve captions and covers

Press **Approve captions and covers**. The covers and a file named `publish.md` with the texts go to the video's `output` folder, and the step **Publish** opens. Texts you change after this are used by Autofill but are not written into `publish.md` again.

## The publish step

![The publish step: platform tabs, one text at a time, Autofill, and the video with its thumbnails](images/publish-step.jpg)

Choose the platform tab. The buttons **Title**, **Description** or **Caption**, **Hashtags**, **Tags** and **Comment** show one text at a time. A tab says when it is already posted or scheduled.

| Button | What it does |
| --- | --- |
| **Copy** | Copies the text shown |
| **Copy caption with hashtags** | Copies both together |
| **Open YouTube** and the like | Opens the platform in a new tab of your own browser |
| **Autofill on YouTube** and the like | [Fills in the page](#autofill) in Chrome |

## Choose the video and thumbnails

Under **Video**, a list holds the video files of this video. The app picks the one that fits the platform by its file name. If you pick another, it says **You chose this file.**; **Use the one for this version** goes back. **Download the video** saves the chosen file.

YouTube has three places, **Thumbnails for the A/B test** A, B and C. Other platforms have one **Thumbnail**.

1. Click a place, or **Choose**.
2. Pick a picture, or press **Leave empty**.
3. **Enlarge** shows it large, with **Download** and **Close**.

Place A is the main thumbnail. If A is empty and B or C is not, Autofill does not start and says **Thumbnail A is empty. Choose one for A first**. YouTube does not offer the A/B test for Shorts. Autofill uploads thumbnails only on YouTube; on other platforms add the cover yourself.

## Autofill

Autofill opens the platform in Google Chrome on the computer that runs the app and fills in the page with the video and texts. It never presses Post, Publish, Share or Schedule.

1. [Log in](brand-page.md#posting-accounts) once for the platform.
2. Choose the platform tab and check the video and texts.
3. Press **Autofill**.
4. Look at the Chrome window. [Confirm the account](#the-account-check) if asked.
5. Wait for **Ready for you to check**.
6. Check the page in Chrome, finish what is marked **By hand**, then press the platform's own publish button.

Someone must be signed in to the computer's desktop, at the computer or by remote desktop, because Chrome needs a screen.

### What each platform gets

| Platform | Filled in | Left to you |
| --- | --- | --- |
| YouTube | Video, title, description with hashtags, thumbnails, "not made for kids", tags | Press Next, choose who can watch, publish |
| TikTok | Video, caption with hashtags | Cover, settings, post |
| Instagram | Video, shape, caption | Cover, check the shape and text, share |
| Facebook | Video, description | Check the right page or profile, publish |
| LinkedIn | Video, text | Who can see it, post |

The pinned or first comment is never filled in. Write it yourself after posting.

"Not made for kids" is chosen for you on YouTube. Change it on the page if it is wrong.

### The account check

Before anything is filled in, the app looks at which account is open.

- The first time it asks: **Is this the right account for this brand?** Press **Yes, use this account**. It is remembered.
- If the page does not show its account, look at the Chrome window and press **It is right, go on**.
- If another account is open, it stops and names both. Switch the account in Chrome and press **Try again**.

The question waits up to 30 minutes.

### If you are not logged in

A normal Chrome window opens with the login page. Log in, close that window, then press **Autofill** again.

### Pause, continue and stop

| Button | What it does |
| --- | --- |
| **Pause** | Waits. You can change texts in the app or on the page |
| **Continue** | Goes on |
| **Stop** | Ends the filling. The Chrome window stays open |
| **Stop it** | Shown on another video or platform while Autofill is busy there |
| **Try again** | Starts over in a new tab |
| **Close Chrome** | Closes the window when you are done |
| **Record by hand** | [Records the post](#where-it-is-posted) yourself |

One page is filled at a time. It stops by itself after 5 minutes if it gets stuck; time waiting for you does not count.

### What the states mean

| State | Meaning |
| --- | --- |
| **Opening Chrome on your computer** | Starting |
| "Filling in" and the platform | Working. Each part is marked **Working**, **Done** or **By hand** |
| **Open the Chrome window on your computer** | The window is hidden; click it |
| **Check the account** | Answer the account question |
| **Paused**, **Stopping**, **Stopped by you** | Your choice |
| **Log in first** | Log in, then try again |
| **Ready for you to check** | Look at the page and post |
| **Posted and recorded** | The platform confirmed it and the app saved it |
| **Did it post?** | You pressed the button but no confirmation appeared. If it did post, record it by hand |
| **Scheduled** | You scheduled it. Record it by hand with the date |
| **Stopped: needs your attention** | Read the message and press **Try again** |

The panel also shows a small picture of the page. Click it to see it larger.

After you press Post, keep the Chrome window open until the app says it is recorded. It watches for up to 3 hours. For a video it also saves the link when it can find it.

Platforms change their pages, so a part may be **By hand** until the app is updated. You are responsible for following each platform's rules.

## Where it is posted

A list of platforms with **Not posted yet**, **Posted** or **Scheduled for** and the time. **Open post** opens a saved link.

To record or change a post:

1. Press **Record post** (or **Change**).
2. Choose **Status**: **Posted** or **Scheduled** on that platform.
3. Set **Date and time**.
4. Add **Link to the post (optional)**, starting with `https://`.
5. Press **Save**.

**Remove** deletes the record. None of this posts or deletes anything on the platform.
