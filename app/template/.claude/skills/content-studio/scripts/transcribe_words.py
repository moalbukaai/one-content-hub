"""Word-level transcription with faster-whisper -> SRT + Remotion caption JSON.

Usage: python .claude/skills/content-studio/scripts/transcribe_words.py audio.wav out_basename [language] [prompt_file]
Writes out_basename.srt (segment lines) and out_basename.json (word list:
[{text, startMs, endMs, timestampMs, confidence}]).
"""
import json
import sys
from faster_whisper import WhisperModel


def ts(t):
    h, rem = divmod(int(t * 1000), 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    for stream in (sys.stdout, sys.stderr):  # a Windows console or pipe cannot print Arabic file names by default
        stream.reconfigure(encoding="utf-8", errors="replace")
    src, base = sys.argv[1], sys.argv[2]
    lang = sys.argv[3] if len(sys.argv) > 3 else None
    prompt = None
    if len(sys.argv) > 4:
        with open(sys.argv[4], encoding="utf-8-sig") as fh:
            prompt = fh.read().strip()
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        src, language=lang, word_timestamps=True, vad_filter=True,
        initial_prompt=prompt, beam_size=5,
    )
    words, srt = [], []
    for i, seg in enumerate(segments, 1):
        srt.append(f"{i}\n{ts(seg.start)} --> {ts(seg.end)}\n{seg.text.strip()}\n")
        for w in seg.words or []:
            words.append({
                "text": w.word,
                "startMs": round(w.start * 1000),
                "endMs": round(w.end * 1000),
                "timestampMs": round((w.start + w.end) * 500),
                "confidence": round(w.probability, 3),
            })
    with open(base + ".srt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(srt))
    with open(base + ".json", "w", encoding="utf-8") as fh:
        json.dump(words, fh, ensure_ascii=False, indent=1)
    print("wrote", base, len(words), "words")


if __name__ == "__main__":
    main()
