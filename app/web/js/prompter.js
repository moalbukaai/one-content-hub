// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The teleprompter: the script in large type, one line at a time. It can follow the speaker's voice (listen.js, with the
   engine of engine.js); follow.js finds the place in the script. Everything also works by hand: click, arrow keys, space.
   Gives: ACCENTS, accents, country, R, pbox, keepP, hadP, promptBtn, openPrompter, say2, awake, look, show, toLine, lineAt,
   askSecure, askEngine, shut. */
const ACCENTS = {  // the first one is used until another is chosen
  ar: ['ar-JO', 'ar-LB', 'ar-SA', 'ar-AE', 'ar-KW', 'ar-IQ', 'ar-EG', 'ar-MA', 'ar-DZ', 'ar-TN'], en: ['en-US', 'en-GB', 'en-AU', 'en-IN', 'en-CA', 'en-SG'],
  es: ['es-ES', 'es-MX', 'es-US', 'es-AR', 'es-CO'], fr: ['fr-FR', 'fr-CA', 'fr-BE', 'fr-CH'], pt: ['pt-BR', 'pt-PT'], de: ['de-DE', 'de-AT', 'de-CH'],
  zh: ['cmn-Hans-CN', 'cmn-Hant-TW', 'yue-Hant-HK'], th: ['th-TH'], ms: ['ms-MY'], id: ['id-ID'], tr: ['tr-TR'], hi: ['hi-IN'], ur: ['ur-PK', 'ur-IN'],
  fa: ['fa-IR'], ja: ['ja-JP'], ko: ['ko-KR'], ru: ['ru-RU'], it: ['it-IT'],
};

const accents = l => {
  const two = l.slice(0, 2).toLowerCase(), a = ACCENTS[two] || [l];
  return l.includes('-') && !a.includes(l) ? [l, ...a] : l.includes('-') ? [l, ...a.filter(x => x !== l)] : a;
};

const country = l => {
  const c = l.split('-').pop();
  try { return new Intl.DisplayNames(LOC, { type: 'region' }).of(c.toUpperCase()); } catch { return l; }
};

let R = null;  // the open teleprompter
const pbox = () => document.getElementById('prompter');
const keepP = (k, v) => localStorage.setItem('prompter-' + k, v);
const hadP = (k, d) => localStorage.getItem('prompter-' + k) ?? d;
const promptBtn = () => data.lines.some(t => t.trim()) ? '<button class="btn" data-act="prompter">Open teleprompter</button>' : '';

function openPrompter(start) {
  const lines = data.lines.filter(t => t.trim()), l = B.language, list = accents(l), saved = hadP('accent-' + B.id, '');
  const said = lines.map(t => Follow.words(t.replace(/<\/?u>/g, ''), l));
  R = {
    lines,
    said,
    total: said.flat().length,
    first: said.map((_, i) => said.slice(0, i).reduce((n, x) => n + x.length, 0)),
    line: 0,
    at: 0,
    base: 0,
    on: false,
    ear: null,
    size: +hadP('size', phone.matches ? 34 : 56),
    flip: hadP('flip', '') === '1',
    list,
    accent: list.includes(saved) ? saved : list[0],
    lock: null,
    quick: 0
  };
  pbox().innerHTML = `<div class="pr-bar"><button class="btn" data-act="prclose">Close</button><div class="pr-say"><p id="prsay" role="status"></p>` +
    `<p id="prheard" dir="auto" aria-hidden="true"></p></div><span class="pr-n" id="prn"></span></div>
  <div class="pr-ask" id="prask" hidden></div>
  <div class="pr-text" id="prtext" tabindex="0" aria-label="Script"><ol translate="no" dir="${B.dir}" lang="${esc(l)}">` +
    `${lines.map((t, i) => `<li><button data-act="prline" data-k="${i}">${marked(t)}</button></li>`).join('')}</ol></div>
  <div class="pr-bar pr-low"><button class="btn main" id="prvoice" data-act="prvoice" aria-pressed="false">Follow my voice</button>${recBtn()}` +
    `<span class="pr-mic" id="prmicbox" hidden><meter id="prlevel" min="0" max="1" value="0" aria-label="Sound level"></meter>` +
    `<select id="prmic" aria-label="Microphone"></select></span>` +
    `${list.length > 1
        ? `<label class="pr-acc"><span>Your accent</span><select id="praccent">` +
          `${list.map(x => `<option value="${x}" ${x === R.accent ? 'selected' : ''}>${esc(country(x))}</option>`).join('')}</select></label>`
        : ''}` +
    `<span class="pr-gap"></span><button class="btn pr-move" data-act="prstep" data-k="-1">Previous line</button>` +
    `<button class="btn pr-move" data-act="prstep" data-k="1">Next line</button>` +
    `<button class="btn" data-act="prsize" data-k="-4" aria-label="Smaller text" dir="ltr">A−</button>` +
    `<button class="btn" data-act="prsize" data-k="4" aria-label="Larger text" dir="ltr">A+</button>` +
    `<button class="btn" data-act="prflip" aria-pressed="${R.flip}">Mirror</button>` +
    `${document.fullscreenEnabled ? '<button class="btn" data-act="prfull">Full screen</button>' : ''}</div>`;
  pbox().showModal();
  look();
  toLine(start || 0, true);
  if (take?.file && take.vid === data.id) recPanel();  // a recording that could not be sent is still here
  $('#prtext').focus();
  api('GET', '/api/speech').then(s => {
    engine = s;
    if (R && !R.on) say2(hello());
  }).catch(() => {});
  awake();
}

const say2 = t => {
  const p = $('#prsay');
  if (p && p.textContent !== t) p.textContent = t;
};

const awake = async () => {
  try {
    if (R && !R.lock) {
      const k = await navigator.wakeLock.request('screen');
      if (!R) k.release();
      else {
        R.lock = k;
        k.addEventListener('release', () => { if (R) R.lock = null; });
      }
    }
  } catch { /* the screen may dim */ }
};

document.addEventListener('visibilitychange', () => { if (!document.hidden && R) awake(); });

function look() {
  const t = $('#prtext');
  t.style.setProperty('--pr', R.size + 'px');
  t.classList.toggle('flip', R.flip);
}

function show(jump) {
  const list = pbox().querySelectorAll('.pr-text li');
  list.forEach((x, i) => {
    x.classList.toggle('past', i < R.line);
    if (i === R.line) x.setAttribute('aria-current', 'true');
    else x.removeAttribute('aria-current');
  });
  $('#prn').textContent = `${R.line + 1} / ${R.lines.length}`;
  const box = $('#prtext'), li = list[R.line];
  box.scrollTo({ top: li.offsetTop - box.clientHeight * .22, behavior: jump || matchMedia('(prefers-reduced-motion:reduce)').matches ? 'instant' : 'smooth' });
}

function toLine(i, jump) {  // moved by hand: listening goes on from there
  R.line = Math.max(0, Math.min(R.lines.length - 1, i));
  R.at = R.base = R.first[R.line];
  R.skip = R.count || 0;  // words already heard belong to the old place
  show(jump);
}

const lineAt = at => {
  let i = 0;
  while (i < R.lines.length - 1 && at >= R.first[i] + R.said[i].length) i++;
  return i;
};

function askSecure() {
  const p = $('#prask');
  p.hidden = false;
  $('#prtext').style.visibility = 'hidden';
  p.innerHTML = secureText('spshut');
  p.querySelector('a').focus();
}

function askEngine(on) {
  const p = $('#prask');
  if (!p) return;
  p.hidden = !on;
  p.innerHTML = on
    ? `<h2>${weak() ? 'How should it hear you?' : 'Get the voice model first'}</h2>${engineChoice()}<p class="small dim">You can remove it in Settings.</p>` +
      `<button class="link" data-act="spshut">Not now</button>`
    : '';
  $('#prtext').style.visibility = on ? 'hidden' : '';
  if (on) p.querySelector('button:not([disabled])')?.focus();
}

function shut() {
  if (!R) return;
  if (take?.on) recStop();
  quiet();
  R.lock?.release().catch(() => {});
  R = null;
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  pbox().innerHTML = '';
}

Object.assign(A, {
  prompter: async () => {
    await flush();
    openPrompter();
  },
  prclose: () => {
    if (take?.on) recStop();
    else if (take?.file) say2('Keep the recording or delete it first');
    else pbox().close();
  },
  prline: d => toLine(+d.k),
  prstep: d => toLine(R.line + +d.k),
  prsize: d => {
    R.size = Math.max(22, Math.min(120, R.size + +d.k));
    keepP('size', R.size);
    look();
    show(true);
  },
  prflip: (d, b) => {
    R.flip = !R.flip;
    keepP('flip', R.flip ? '1' : '');
    b.setAttribute('aria-pressed', R.flip);
    look();
  },
  prfull: () => document.fullscreenElement ? document.exitFullscreen() : pbox().requestFullscreen(),
  spshut: () => {
    askEngine(false);
    say2(hello());
  },
});

pbox().addEventListener('close', shut);

document.addEventListener('change', e => {
  if (!['praccent', 'prmic'].includes(e.target.id) || !R) return;
  if (e.target.id === 'prmic') keepP('mic', e.target.value);
  else {
    R.accent = e.target.value;
    keepP('accent-' + B.id, R.accent);
  }
  if (R.on) {
    quiet();
    A.prvoice();
  }
});

pbox().addEventListener('keydown', e => {
  if (!R || e.ctrlKey || e.metaKey || e.altKey || e.target.tagName === 'SELECT') return;
  const step = { ArrowDown: 1, PageDown: 1, ArrowUp: -1, PageUp: -1 }[e.key] || (e.key === ' ' && !e.target.closest('.pr-bar') ? 1 : 0);
  if (!step) return;
  e.preventDefault();
  toLine(R.line + step);
});

addEventListener('hashchange', () => { if (pbox().open) pbox().close(); });
