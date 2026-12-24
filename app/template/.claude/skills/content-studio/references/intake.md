# Stages 3–4 — Recording intake, audio cleanup, transcription & SRT

## Intake

1. Find the files (project `input/`, `inputs/raw/`, or what the user names). Probe each:
   `ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration -of compact "<file>"`
2. Copy/rename into the video folder's `raw/` with clear names (`voice_part1.wav`, `face_take2.mp4`, `screen_demo.mp4`). Never modify originals. Odd file names (spaces, double extensions like `reel1. m4a.wav`) are common — quote paths.
3. Write the user's editing instructions into `feedback.md` under `## Intake notes`: lines to keep/cut, facial moments to preserve, framing wishes, sections to shorten.

### Face-based content
- Note which takes are best, and timestamps of reactions/expressions the user wants kept.
- Framing: for 9:16 from 16:9 footage, track the face horizontally (manual keyframes of crop X are fine); keep eyes around the upper third.
- Camera-angle feel from one camera: alternate wide (100%) and close (115–130% scale) between sentences; punch-in on emphasis; never cut mid-word.

### Faceless content
- Voice-over + motion graphics (built in Remotion with the brand kit).
- Screen recordings: if the user doesn't provide them, record them with Playwright (see below).
- Stock/AI visuals: only from sources the user is licensed to use; note the source in `edit/assets.md`.

### Screen recording with Playwright
Write a small Node script (Playwright `chromium.launch()`, `browser.newContext({ viewport, recordVideo: { dir, size } })`), script the clicks/typing with human pacing (`page.waitForTimeout`), close the context to flush the video (`.webm`), then convert: `ffmpeg -i in.webm -c:v libx264 -crf 16 -pix_fmt yuv420p out.mp4`. Use 1920×1080 for desktop demos (crop/zoom in the edit for 9:16). Only use sites and accounts the user owns or that are public; never type the user's passwords.

## Audio cleanup

`python .claude/skills/content-studio/scripts/clean_voice.py "<in>" "<out.wav>"` does: high-pass 80 Hz → FFT denoise → de-ess → compressor → trim pauses over 0.45 s down to 0.3 s → two-pass loudnorm to −14 LUFS → limiter at −1.5 dBTP, mono 48 kHz. Add `--keep-pauses` to leave the timing as it is.

- Measure first (`ebur128`, `silencedetect`) and listen to what's wrong; skip steps the audio doesn't need. Already-processed exports (noise floor −inf, peaks at 0 dBFS) mostly need leveling, not denoising.
- For face video, don't trim silences in the audio alone (that desyncs lips): cut video and audio together from the transcript (see `editing.md`).
- Mono voice becomes +3 LU louder after it's duplicated into a stereo render. Either set the voice `<Audio volume={0.71}>` or run `python .claude/skills/content-studio/scripts/finalize_audio.py "<in.mp4>" "<out.mp4>"` on the final file.

## Transcription & SRT

`python .claude/skills/content-studio/scripts/transcribe_words.py "<clean.wav>" subs/<slug> <lang> [prompt_file]` → `subs/<slug>.srt` (segments) + `subs/<slug>.json` (word timings: text, startMs, endMs, confidence).

- Use the approved script as the prompt file and as the correction source: Whisper (especially small models on dialects) misspells words while the timings stay good. Correct the text line by line against the script; keep the timings.
- Name SRTs with the language: `<slug>.en.srt`. For translations, keep the same segment timings.
- The SRT stays a separate, editable file through the whole project, and ships next to the final video. Captions in the video are built from the corrected lines (one editable element per line), so changing text in the Studio or the SRT is easy to sync.
- Use the word timings to find: dead air (gaps > 0.6 s), restarts/mistakes (repeated phrases), and filler — list proposed cuts for the edit.
