# Video step 2: recording and teleprompter

Record yourself, give the files to the app, then start the editing.

[Contents](README.md) · Previous: [Script](video-script.md) · Next: [Editing](video-editing.md)

![The recording step: one file with its type, the drop area, notes, the script and Start editing](images/recording-step.jpg)

## Teleprompter

A teleprompter shows your text while you speak, so you can look at the camera. Press **Open teleprompter** on the script or recording step. The number at the top shows the current line, such as 3 / 7.

![The teleprompter with large text and its controls at the bottom](images/teleprompter.jpg)

| Control | What it does |
| --- | --- |
| **Follow my voice** / **Stop listening** | The next line lights up when you finish one |
| **Record my voice** | [Records your voice](#record-your-voice) |
| The level bar and the microphone list | Shown while listening. Shows sound and lets you choose the microphone |
| **Your accent** | The accent of the brand's language, for the browser's speech service. Shown when there is more than one |
| **Previous line**, **Next line** | Move by one line. Hidden on narrow screens |
| **A−**, **A+** | Smaller or larger text |
| **Mirror** | Mirrors the text, for teleprompter glass |
| **Full screen** | Fills the screen, where the browser allows it |
| **Close** | Leaves the teleprompter |
| A click on a line | Jumps to it |

| Key | What it does |
| --- | --- |
| Down arrow, Page Down, space bar | Next line |
| Up arrow, Page Up | Previous line |
| Esc | Close |

The app remembers text size, mirroring, microphone and accent. It tries to keep the screen from switching off.

### Follow my voice

1. Press **Follow my voice** and allow the microphone if the browser asks.
2. Read. When you finish a line, the next one lights up. It waits if you stop or say something else.
3. Read a line again and it goes back with you.

The words it hears are shown under the status at the top. At the end it says "End of the script".

The first time, the app may ask which [voice model](speaking.md#the-voice-model) to use. If it does not move, look at the level bar and the words. "No sound from this microphone. Choose another one below." means the wrong microphone is chosen.

Browsers give the microphone only to a page opened from `localhost` or `https`. Otherwise the app shows **The microphone is blocked at this address** with the address to open. The arrow keys still work.

## Record your voice

Available on the script and recording steps, for a video that has a script.

1. In the teleprompter press **Record my voice**. It goes to the first line and also follows your voice when it can.
2. Press **Stop recording** when you are done. The button shows the time.
3. Listen, then choose.

![The recording panel with Approve script and keep it, Record again and Delete it](images/keep-recording.jpg)

| Button | What it does |
| --- | --- |
| **Keep it** | Sends the file to the recording step |
| **Approve script and keep it** | The same, shown when the script is not approved yet |
| **Record again** | Throws this take away and starts a new one |
| **Delete it** | Throws it away |
| **Download a copy** | Saves the file to your device |

The sound is kept without echo or noise filters; the edit cleans it later. The file is named like `voice 2026-12-31 14-05.wav`. Until you keep it, it lives only in the open page. The teleprompter does not close until you keep or delete it.

## Upload your files

1. Drag files onto **Drop your videos here**, or press **Choose files**. Later the same area says **Drop more files here** and **Add files**.
2. Wait for the upload. You may visit other pages of the app, but keep the browser tab open. **Cancel upload** stops it.
3. For each file, choose [what it is](#what-each-file-is).
4. Add **Notes for the agent (optional)** if you like.
5. Press **Start editing**.

- Video files: MP4, MOV, MKV, WebM or M4V. Voice files: WAV, MP3, M4A, AAC or OGG.
- The computer needs the size of the file plus 5 GB free.
- Files are copied to the brand's `input` folder. An earlier recording is never replaced.
- One upload runs at a time.

## What each file is

| Choice | Meaning |
| --- | --- |
| **Face camera** | You, speaking. Normally the main picture and voice |
| **Screen recording** | What was on your screen |
| **Another take** | The same words again. The last take of a repeated line is kept |
| **Other** | Anything else |

The app guesses: a name containing "screen" is a screen recording, the first video with a picture is the face camera, everything else is **Other**. Check the guesses.

Each row shows the length and size, **Open** to play the file, and **Remove**. **Remove** takes the file off the list only; it stays on the disk.

## Notes for the agent

Instructions for the edit, such as "cut the first minute". They save by themselves, up to 4,000 characters.

## Start editing

**Start editing** asks the agent for the [first 30 seconds](video-editing.md#first-30-seconds).
