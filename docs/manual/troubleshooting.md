# Problems and solutions

The messages the app shows, and what to do. The app's messages are quoted as written.

[Contents](README.md) · Previous: [Files and privacy](files-and-privacy.md) · Next: [For developers](developer.md)

For more detail, look at the terminal where the app runs. Job logs are in `brands/<brand>/.hub/logs/`.

## Opening the app

| Message or problem | What to do |
| --- | --- |
| The page does not open | Check that the terminal still runs the app and that no other program uses port 8791 |
| "One Content Hub is not answering. Check that it is still running on your computer" | Start the app again |
| "One Content Hub took too long to answer. Try again" | Try again. Check that the computer is not overloaded |
| "Unknown address" | Open `http://localhost:8791`, or add the name you used to `HUB_NAMES` |
| "Open the app to do this" | Use the app's own pages |
| "This brand is not here any more" | The folder was moved or removed. Choose another brand |

## Agents

| Message | What to do |
| --- | --- |
| "Not installed on this computer", or an agent "is not installed on this computer" | [Download it](getting-started.md#download-an-agent) |
| "Installed, but not signed in" | [Sign in](getting-started.md#sign-in-to-an-agent), then press **Check again** |
| "Installed, but it needs version 2 and a model" | Update OpenCode and sign in to a model provider |
| "npm was not found. Install Node first" | Install Node 20 or newer |
| "There is not enough free space on this computer" | Free some space |
| "The download did not finish. Check the internet connection and try again" | Try again; the terminal shows the reason |
| An agent "stopped with an error" | Read the rest of the message. Often it is a sign-in or a plan limit of that service |
| "This took too long. Try again" | Ask again |

## Videos and jobs

| Message | What to do |
| --- | --- |
| "The app restarted while this was running" | Press **Try again** |
| "Stopped: the agent took too long" | Try again, or ask for a smaller change |
| "The agent finished without writing a usable script", "without a playable video", "without texts for all platforms", "without three covers" | Press **Try again**, or choose another agent |
| "The full video came out much shorter than the recording" | Press **Try again** |
| "This video already has work in progress" | Wait, or press **Stop** |
| "The agent is working on this video. Wait for it or stop it first" | The same |
| "There is a newer version. Look at it, then approve" | Read the new version first |
| "Choose one of the two scripts first" | Press **Use this one** |
| "The output folder could not be updated" | Check free space and that no program holds files in `output` |
| "The agent has just finished. Ask for the change on the finished work" | Use **Ask for a change** |
| "That is a lot of notes. Let the agent finish first" | Wait |

## Uploads

| Message | What to do |
| --- | --- |
| "Use a video (MP4, MOV, MKV, WebM) or a voice file (WAV, MP3, M4A)" | Convert the file |
| "This file could not be read as a video or voice recording" | The file is damaged or incomplete |
| "Not enough free space on this computer for this file" | Keep the file size plus 5 GB free |
| "The upload was cut off. Try again" | Upload again |
| "Wait for the upload that is running to finish" | Wait |
| "This picture is too big. Use one under 25 MB" | Make it smaller |
| "This file could not be read as a picture" | Use a JPG, PNG or WebP picture |

## Images of posts

| Message | What to do |
| --- | --- |
| "Google Chrome is needed to make this image" | Install Google Chrome |
| "There are too many words for one image. Make them shorter" | Shorten the words |
| "Write the title of the image first", "Describe the picture first" | Fill the field |
| "No picture came back. Try again, or change the description" | Change the description |
| "The image service said:" and a reason | Fix what the service reports, such as the key or the model |
| "The image service did not answer. Check its address in Settings" | Check **Address** |
| "The image does not show your last changes. Press Update image first" | Press **Update image** |
| "Instagram and TikTok need an image" | Make one, or leave those two out |

## Autofill

| Message | What to do |
| --- | --- |
| "Nobody is logged in to this computer's desktop" | Sign in to the desktop, or by remote desktop |
| "Google Chrome was not found. Install it on this computer, then try again" | Install Google Chrome |
| "This file is open in another program. Close it and try again" | Windows does not change a file that is in use. Close the program that shows it, or reload the page of the app when the video plays there |
| "Chrome did not open on your computer. Try again" | Check that Google Chrome is installed; close its other windows for this brand |
| "You are not logged in here yet" | Log in in the window that opens, close it, press **Autofill** again |
| "This brand uses ..., but Chrome is logged in as ..." | Switch the account in Chrome, then **Try again** |
| "Nobody confirmed the account, so it stopped" | Press **Try again** and answer |
| "The account in Chrome changed. Press Try again" | Press **Try again** |
| "The Chrome window stayed hidden" | Open the window, then **Try again** |
| "Not found on the page. Do this one by hand", "The page did not react. Do this one by hand" | Fill that part yourself |
| "A message on the page is covering it" | Close the message, then **Try again** |
| "The text on the page is different. Check it, or copy it from the app" | Use **Copy** and paste |
| "The upload page did not open as expected" | Look at the window: the platform may be asking you something |
| "This took longer than 5 minutes, so it stopped" | Check the window, then **Try again** |
| "Chrome stopped answering" | Press **Close Chrome**, then **Try again** |
| "Another page is being filled in right now. Wait for it to finish" | Wait, or press **Stop it** |
| "TikTok takes only videos on this page for your account" | Download the image and post it from your phone |
| "Stopped before the ... button" | The app refused a button that would publish. Press it yourself if the page is right |

## Voice

| Message | What to do |
| --- | --- |
| "The microphone is blocked. Allow it in the browser’s address bar, then try again." | Allow it |
| "No microphone was found" | Connect one |
| "No sound from this microphone. Choose another one below." | Choose another in the list |
| "This browser cannot follow your voice. Use Chrome, or move with the arrow keys." | Use Chrome, or the Professional model |
| "The browser’s speech service did not answer" | Check the internet connection |
| "The browser’s speech service does not know this language" | Use the arrow keys |
| "Another teleprompter is listening now" | Stop the other one |
| "The speech engine did not start on this computer", "The speech engine stopped. Try again", "The speech engine took too long to answer" | Try again; remove and download the model again in Settings |

## Texts and trends

| Message | What to do |
| --- | --- |
| "This file changed since you opened it" | Copy your text, reload the page, try again |
| "The YouTube channel ID starts with UC and has 24 characters" | Check the ID |
| "Wait for the answer first" | The chat is still thinking |
| "The answer could not be read. Try again" | Try again |
| "Nothing with a source was found. Try again, or write a topic first" | Write a topic |

## Forms and buttons

| Message | What to do |
| --- | --- |
| "Give the brand a name first", "Write a name or topic first", "Write an idea or topic first" | Fill the field |
| "Choose an idea first" | Pick an idea in the list |
| "Write the change you want first", "Write your idea first" | Type your request |
| "Give the skill a name in English letters, when to use it, and its instructions" | Fill all three fields |
| "There is already a skill with this name" | Use another name |
| "This draft was already saved" | Nothing more to do |
| "The script is empty" | Add at least one line |
| "Upload a recording first" | Add a file, then start |
| "Choose at least one platform" | Tick a platform |
| "Instagram and TikTok need an image. Choose one, or leave these two out" | Choose an image kind, or untick them |
| "The link must start with https://" | Paste the full address |
| "The address must start with https://, or be on this computer" | Correct **Address** in the image service settings |
| "Check the model name and the key" | Remove spaces and check both |
| "This post is already recorded as posted or scheduled, so it stays" | It cannot be removed |

## Anything else

Open an issue on the project's GitHub page. Say what you did, what happened and what the terminal shows. Remove private details first.
