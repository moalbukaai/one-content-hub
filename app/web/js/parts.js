// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Small parts that several pages draw: the footer, links to other sites, a video frame in a brand's colours, the thank-you box.
   Gives: MAKER, LANGS, lang, out, footer, frame, thanks. */
const MAKER = [['YouTube', 'https://youtube.com/@moalbukaai'], ['TikTok', 'https://tiktok.com/@moalbukaai'], ['Instagram', 'https://instagram.com/moalbukaai'],
  ['Facebook', 'https://facebook.com/moalbukaai'], ['LinkedIn', 'https://www.linkedin.com/in/mohamadalbukaai'], ['GitHub', 'https://github.com/moalbukaai'],
  ['Website', 'https://mohamadalbukaai.com']];

const LANGS = { en: 'English', ar: 'Arabic', es: 'Spanish', fr: 'French', de: 'German', pt: 'Portuguese', it: 'Italian', tr: 'Turkish', id: 'Indonesian',
  ms: 'Malay', th: 'Thai', hi: 'Hindi', ur: 'Urdu', fa: 'Persian', he: 'Hebrew', ru: 'Russian', zh: 'Chinese', ja: 'Japanese', ko: 'Korean', vi: 'Vietnamese' };

const lang = c => LANGS[c] || c;
const out = (t, u, c = 'link small') => `<a class="${c}" href="${esc(u)}" target="_blank" rel="noopener">${t}</a>`;

const footer = () => `<footer><p><bdi>© 2026 Mohamad Albukaai</bdi> <span>Free and open source, MIT licence.</span></p><p>` +
  `${MAKER.map(([t, u]) => out(t, u)).join('')}${hub?.repo ? out('Star the project', hub.repo) : ''}</p></footer>`;

/* a small video frame in the brand's own colours */
const frame = (c, name, handle) => `<div class="frame" style="background:${esc(c.background)};color:${esc(c.text)}" aria-hidden="true"><small>` +
  `${esc(handle || '')}</small><b dir="auto">${esc(name || 'Your brand')}</b><i style="background:${esc(c.accent)}"></i>` +
  `<span>Your words <em style="color:${esc(c.accent)}">here</em></span></div>`;

/* once, after the first finished video; closing it is remembered for good */
const thanks = c => hub.thanks && (c.ready || c.scheduled || c.posted)
  ? `<section class="thanks"><div><h2>Your first video or post is finished</h2>` +
    `<p>One Content Hub is free. If it helps you, follow the person who makes it${hub.repo ? ', or give the project a star' : ''}.</p><p>` +
    `${MAKER.slice(0, 3).map(([t, u]) => out(t, u)).join('')}${hub.repo ? out('Star on GitHub', hub.repo) : ''}</p></div>` +
    `<button class="btn" data-act="nothanks">Close</button></section>`
  : '';

Object.assign(A, {
  nothanks: async () => {
    await api('PUT', '/api/hub', { thanks: true });
    hub.thanks = false;
    draw();
  },
});
