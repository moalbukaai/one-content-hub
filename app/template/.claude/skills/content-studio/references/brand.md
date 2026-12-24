# The look of the brand

`BRAND.md` is the source of truth in words. The colours and handle are in `remotion/src/brand.js`, written by the app: import them, never copy the values.

- Treat every rule in `BRAND.md` and `STYLE.md` as binding. If they are silent on something you need, choose something that fits, use it consistently, and say so in your final message.
- Unless the brand says otherwise, keep to one accent colour per frame.
- **Brand layer:** colours, font, handle, layout, tone. It stays the same in every video.
- **Signature layer:** two to four devices that come from this brand's own world and that a template could not copy. A chef may use recipe-card timers, a finance creator a ticker.
- Lines, panels and effects never cross text.
- Pick one font family that covers every language the brand uses.

## Right-to-left languages

- Set `dir="rtl"`, animate whole words and never split letters.
- Keep a Latin term as its own token beside Arabic or Hebrew, or the order gets scrambled.
- No text outlines on Arabic: overlapping letter shapes show as lines. Use a soft shadow.

## Languages without spaces

Thai, Chinese and Japanese need word segmentation before captions are split into chunks.
