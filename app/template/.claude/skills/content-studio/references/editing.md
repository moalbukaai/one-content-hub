# Stages 5–6 — Editing, motion graphics & brand application

Default engine: **Remotion** (React video) for anything with motion graphics, captions or branding; **ffmpeg** for simple cuts, crops and format changes. If the project already has an editor pipeline (e.g. `editor/` with `edit.json`), use it and extend it rather than starting a parallel one.

If a `remotion-best-practices` skill is in this folder, load it before writing Remotion code.

The numbers in this file are starting points. What `STYLE.md` and `BRAND.md` say about pace, captions, music, effects and framing wins.

## Structure

- One composition per video and format (`<Slug>-9x16`, `<Slug>-16x9`, `<Slug>-1x1`). Register them next to existing compositions; never delete or rewrite the user's other compositions.
- Import all colors, fonts, captions, chrome (handle, part number, title, progress bar), transitions and sounds from the brand kit. New reusable pieces go into the brand kit, not into one video.
- Scenes: one component per beat of the script, timed from the corrected transcript (segment start/end), wrapped in the brand's scene motion.
- Captions: one editable element per spoken line (e.g. an `Interactive.create` component with a `text` field), grouped in a named track, so the user can click a line in Studio and edit it, or drag it to retime. Split long lines into chunks that are easy to read at a glance.
- Sound effects: a list of `[seconds, name]` cues placed on real speech moments (word timings), from the brand's sound palette, at low volume under the voice.
- Keep the voice as its own `<Audio>`; music (if used) on its own track with ducking under speech (−18 to −22 dB under voice).

## Editing checklist

- Cut dead air, restarts, mistakes and repeated sentences (from transcript gaps/repeats). For face video cut picture and audio together; add a short punch-in on jump cuts to hide them.
- Pacing: calm or fast, as the style says. If it says nothing, change the picture when the thought changes.
- Framing: close and wide shots, slow push-ins and zooms are tools, not a must; crop-zoom to the relevant part of a screen recording; pans to follow the cursor.
- Motion graphics that explain, not decorate: counters, bar/line charts, timelines, before/after, labeled diagrams, keyword chips, lower thirds (name + role on first appearance).
- B-roll: screen recordings, diagrams, licensed stock, generated visuals; each must support the sentence it covers.
- Transitions: use the brand's set, and do not stack effects.
- Face moments the user marked are sacred: keep them full-frame and uncovered.
- Captions in sync with speech, inside the safe zone, never covering the mouth/eyes or key visuals.
- Audio: voice at −14 LUFS, SFX 0.2–0.35, music well under the voice; check that nothing clips.

## Previews

- The app runs Studio while you edit, so the owner can watch. Do not start a second one.
- Don't render stills of every scene to self-check: it costs render time and image tokens, and the user reviews in Studio anyway. Get layouts right in code (explicit sizes, content zones, nothing crossing text). Render a single frame only when there is a specific real risk (a new layout that may overflow), and say why.
- Fast review render: `npx remotion render <Comp> previews/v00N.mp4 --scale=0.5 --crf=28` (label it as a preview).
- Tell the user what changed in this version and what you could not verify (e.g. you can't hear the audio).

## Practical gotchas

- Remotion projects without TypeScript need `remotion.config.js` (a `.ts` config demands a `tsconfig.json`).
- A Studio restarted from a background task may leave the old node process holding the port: find it by port and stop it, then start again.
- Fonts from Google Fonts and remote SFX need internet at render time; copy SFX into `public/sfx/` for offline reliability when allowed.
- Interactive components need inline literal props (`from={177}`, `text="…"`) to stay editable in Studio.
