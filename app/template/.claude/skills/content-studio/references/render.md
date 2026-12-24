# Stage 8 — Final render & export (after explicit approval only)

## Formats

| Format | Size | Use | Layout notes |
|---|---|---|---|
| 9:16 | 1080×1920 | Reels, TikTok, Shorts, FB Reels | captions ~60–70% height; keep top 200 px and bottom 400 px free of key info |
| 16:9 | 1920×1080 | YouTube, Facebook video | captions lower third; title/logo top corner; safe margins 5% |
| 1:1 | 1080×1080 | feed posts | captions lower quarter |
| 4:5 | 1080×1350 | Instagram/Facebook feed | like 1:1 with more vertical room |

Platforms downscale vertical video to 1080×1920, so rendering 4K vertical only costs time and size. A new format needs its own layout zones: pilot one video, get approval, then add the zones to `BRAND.md`.

## Settings (top quality, universally accepted)

H.264 MP4, CRF 14–16, x264 preset `slow`, PNG intermediate frames (sharp text), `yuv420p`, `bt709`, AAC 320 kbps 48 kHz, 30 fps (or the source frame rate), `+faststart`.

Put them in the Remotion config so the CLI and the Studio Render button share them:

```js
// remotion.config.js
import { Config } from "@remotion/cli/config";
Config.setEntryPoint("src/index.jsx");
Config.setCodec("h264");
Config.setCrf(14);
Config.setX264Preset("slow");
Config.setPixelFormat("yuv420p");
Config.setColorSpace("bt709");
Config.setVideoImageFormat("png");
Config.setAudioCodec("aac");
Config.setAudioBitrate("320k");
Config.setOverwriteOutput(true);
```

The Studio Render dialog doesn't pick up the CRF from the config (it shows 18): tell the user to set it in Encoding → CRF.

If the user wants to render themselves, explain: Studio → Render → Encoding (CRF) → Render video → Jobs tab; files land in `out/`.

## Render & verify

```text
npx remotion render <Comp> final/<slug>_9x16.mp4
python .claude/skills/content-studio/scripts/finalize_audio.py final/<slug>_9x16.mp4 final/<slug>_9x16.final.mp4   # if loudness is off
```

Verify every file and report the numbers:
- `ffprobe` → codec h264/aac, size, fps, duration, `yuv420p`.
- `ffmpeg -i f.mp4 -af ebur128=peak=true -f null -` → integrated ≈ −14 LUFS, true peak ≤ −1 dBTP. (Mono voice rendered to stereo reads ~+3 LU hot.)
- The final SRT (corrected, same timings as the cut) next to the video: `final/<slug>.<lang>.srt`. If you cut the timeline after transcription, re-time the SRT from the final edit.

Deliver: list each file with its path, length, size and loudness; send the files to the user if a file tool is available. Keep the editable project and raw assets; never delete source material.
