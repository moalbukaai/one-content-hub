# Video step 1: script

The agent writes what you will say. You change it until it is yours, then approve it.

[Contents](README.md) · Previous: [Plan and new videos](plan.md) · Next: [Recording and teleprompter](video-recording.md)

## The six steps

The bar at the top of a video shows where it is. Click an earlier step to look at it. Later steps cannot be opened yet.

| Step | The agent | You |
| --- | --- | --- |
| **Script** | Writes it | Edit, ask for changes, approve |
| **Recording** | Waits | Record and upload |
| **First 30 seconds** | Edits a short preview | Check and approve |
| **Full video** | Renders the whole video | Watch, ask for changes, approve |
| **Caption and covers** | Writes texts and makes three covers | Change, approve |
| **Publish** | Fills in the upload page | Check and press Post |

**Back to dashboard** is above the title. A planned idea that is not started shows **Planned for** with its date and the button **Write the script**. A video made from your own recording shows **No script for this one**. If nothing has been written yet, the step says **No script yet**.

## Edit the script

![The script step with numbered lines, Show face buttons, Ask for a change and Approve script](images/script-step.jpg)

Each numbered line is one spoken beat.

- Click a line and type. It saves by itself.
- Enter splits the line at the cursor.
- **Add a line** adds an empty line at the end.
- Pasted text becomes one line.
- To remove a line, delete its words. Empty lines are not saved.

Your own edits change the current version. They do not make a new one.

## Show face

Underlined words are the parts where your face is on screen.

- **Show face** beside a line marks the whole line. The button then says **Face on**; press it again to remove the marks.
- Select some words, then press **Show face here** to mark only those.

## Ask for a change

1. Write what you want in the box under **Ask for a change**, for example "make the hook shorter".
2. Press **Send to the agent**.

The agent writes a new version. The heading shows the number and who wrote it, such as "Script, version 2". The box keeps your last requests with the agent's answer. Changes are made by the agent chosen in [Settings](settings.md#agent).

The app shows only the newest script. Earlier ones written by the agent stay as files in the video's folder, in `content/<video>/dashboard/`.

## Two agents: compare two scripts

Choose a pair under **Written by**, such as **Codex and Claude Code**, **Codex and OpenCode** or **Claude Code and OpenCode**. Both agents must be ready.

While they work, **Two agents are writing the script** shows each one's progress, and **Stop both** stops them.

Then **Compare the two scripts** shows them side by side, split into **Hook**, **Body** and **Ending** when both agents say where those are.

- **Use this one** makes that script the current one. The other stays as an older version.
- **Notes from the agent** opens what it wants you to check.
- If one failed, it says **No script:** and why, with **Try again**.

On a narrow screen, use the buttons with the agents' names to switch. You must choose one before you can approve.

## Approve the script

Press **Approve script**. The script is written to `script.md` in the video's folder, and the video moves to **Recording**. An empty script cannot be approved. If the agent wrote a newer version while you were looking, the app asks you to look first.

## Edit an approved script

1. Open the **Script** step and press **Edit script**.
2. Change the lines. You can also ask the agent for a change here.
3. Press **Done editing**. This writes `script.md` again and keeps the old file as a copy (**Script saved**).

Press **Done editing** before you leave, or `script.md` keeps the old words. To go through approval again instead, use [Go back to this step](video-editing.md#go-back-to-an-earlier-step).

## Teleprompter

**Open teleprompter** shows the script in large type. See [the teleprompter](video-recording.md#teleprompter).
