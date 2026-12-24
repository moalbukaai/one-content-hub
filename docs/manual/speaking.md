# Speaking instead of typing

Every text box can be filled by voice, and the same voice model lets the teleprompter follow you.

[Contents](README.md) · Previous: [Posts](posts.md) · Next: [Settings](settings.md)

## Use the microphone

Large text boxes always show a microphone. One-line boxes and script lines show it when you click into them. In the chats it is beside **Send**.

![A request being spoken: the words appear above the box](images/speaking.jpg)

1. Click where the words should go.
2. Press the microphone, or Alt+V.
3. Allow the microphone if the browser asks, and speak. The words appear above the box while you speak, then at the cursor.
4. Press again to stop. The last words may take a moment (**Writing the last words**).

With the app's own model, listening stops by itself after a minute of silence. Boxes for addresses, handles, the YouTube channel ID, font names, keys and dates have no microphone.

## The language button

With the app's own model, a button beside the words says **Auto**: the model finds out whether you speak the brand's language, the app's language or English. If it takes the wrong one, press the button to fix a language. Each press moves to the next, then back to **Auto**. It appears only when at least two of those languages are known to the model.

## Languages the model does not know

The app's model knows Arabic, Chinese, Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese, Spanish and Vietnamese.

For a brand in another language, such as Thai or Malay, the app uses the browser's speech service. It needs a browser that has one, such as Chrome, which may send the sound to its maker. This also applies when you speak another language while such a brand is open, except while creating a new brand.

## The voice model

The first time you use the microphone or **Follow my voice**, the app may ask **Get the voice model first** or **How should it hear you?**

| Choice | Download | Good to know |
| --- | --- | --- |
| **Professional** | About 360 MB, once | Better with dialects and English words. The sound stays on the computer that runs the app and is not written to disk |
| **Browser** | Nothing | Offered only when the computer is too weak for the model or cannot run it. The browser may send your voice to its maker, such as Google |

- **Download and use** downloads and switches to it. **Cancel** stops the download.
- **Use this one** chooses the browser.
- **Not now** closes the question.

The app checks the computer first:

| It says | Meaning |
| --- | --- |
| "This computer looks strong enough." | Go ahead |
| "It may be too slow here: this computer has little free memory." | Less than about 5.5 GB of memory, or little free now |
| "It may be too slow here: this computer has a small processor." | Fewer than four processor cores |
| "There is not enough free space for it on this computer." | Less than 1.5 GB free |
| "This computer cannot run it." | Unsupported kind of computer |

The model is Cohere Transcribe 2 Nano, run by transcribe.cpp. It runs on the computer where One Content Hub is installed, also when you speak from another device. It leaves memory after 3 minutes without use. Remove it in [Settings](settings.md#voice).

## The microphone is blocked

Browsers allow the microphone only for `localhost` or `https` addresses. The app then shows **The microphone is blocked at this address** and the address to open. See [other devices](files-and-privacy.md#open-the-app-from-another-device).
