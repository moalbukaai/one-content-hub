// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The speech engine that the teleprompter and speaking instead of typing share: the browser's service or the downloaded model,
   which of them is in use, the panel that offers them, and the requests to the app's own engine.
   Gives: Heard, hollow, engine, newBrand, speaks, own, weak, byBrowser, browserNo, hello, voiceNo, ERR, oneMic, NOFIT, engineChoice,
   secureText, engineSettings, redrawEngine, watchEngine, earPost. */

const Heard = globalThis.SpeechRecognition || globalThis.webkitSpeechRecognition;

/* browsers built into other apps have the speech command but no service behind it; they name themselves only Chromium */
const hollow = () => {
  const b = navigator.userAgentData?.brands;
  return !!b?.length && b.every(x => /^Chromium$|Not/.test(x.brand));
};

let engine = null;  // the state of the engine that can be downloaded
const newBrand = () => page === 'talk' && !data?.target;  // the brand in use says nothing about the language of a new one
const speaks = () => newBrand() || (!!engine && engine.langs.includes((B?.language || 'en').slice(0, 2).toLowerCase()));

/* the app's own model is the voice wherever it is installed and knows the language. The browser's service is only for weak or
   unsupported computers whose owner chose it, and for the languages the model does not know. */
const own = () => engine?.state === 'ready' && speaks();
const weak = () => !!engine && engine.state !== 'ready' && !!(engine.device.no || engine.device.slow);
const byBrowser = () => !own() && (!speaks() || (weak() && engine.choice === 'browser'));
const browserNo = () => !Heard || hollow();

const hello = () => voiceNo() ||
  (own() ? 'Your voice stays on your own computer.' : engine && byBrowser() ? 'Your browser’s speech service hears you only while Follow my voice is on.' : '');

/* why voice cannot work here, or nothing */
const voiceNo = () => browserNo() && !speaks()
  ? 'This browser cannot follow your voice. Use Chrome, or move with the arrow keys.'
  : !isSecureContext ? 'The browser gives the microphone only to a page opened from localhost or https. Until then, move with the arrow keys.' : '';

const ERR = { 'not-allowed': 'The microphone is blocked. Allow it in the browser’s address bar, then try again.',
  'service-not-allowed': 'This browser cannot follow your voice. Use Chrome, or move with the arrow keys.', 'audio-capture': 'No microphone was found',
  network: 'The browser’s speech service did not answer. Check the internet connection, or use Chrome.',
  'language-not-supported': 'The browser’s speech service does not know this language' };

/* The microphone is opened here and handed to the speech service: left alone, the service may take another, silent input.
   Phones have one microphone and may not share it, so there the service opens it by itself. */
const oneMic = /Android|iPhone|iPad/.test(navigator.userAgent) || !navigator.mediaDevices?.getUserMedia;

const NOFIT = { system: 'This computer cannot run it.', disk: 'There is not enough free space for it on this computer.',
  memory: 'It may be too slow here: this computer has little free memory.', cores: 'It may be too slow here: this computer has a small processor.' };

/* the model to download, and the browser's service only where the model may not run well. Nothing is downloaded before the owner asks for it. */
const engineChoice = () => {
  const e = engine, d = e.device, no = d.no, b = browserNo(), getting = e.state === 'getting', kept = e.state === 'ready';
  return `<div class="pr-two ${weak() ? '' : 'one'}"><section><h3>Professional</h3>` +
    `<p>Better with dialects and English words. Your voice stays on your own computer.</p><p class="small dim">` +
    `${kept ? 'On this computer' : `Download of ${e.size} MB, once`}</p>
    ${getting
        ? `<progress max="1" ${e.part ? `value="${e.part}"` : ''} aria-label="Download"></progress><p class="small">` +
          `${e.part ? Math.round(e.part * 100) + '%' : 'Preparing'}</p><button class="btn" data-act="spstop">Cancel</button>`
        : `<p class="small ${no || (d.slow && !kept) ? 's-failed' : 'dim'}">` +
          `${kept ? '' : no ? NOFIT[no] : d.slow ? NOFIT[d.slow] : 'This computer looks strong enough.'}</p>` +
          `${e.error ? `<p class="small s-failed" role="alert">${esc(e.error)}</p>` : ''}` +
          `${kept ? '' : `<button class="btn main" data-act="spuse" data-k="nano" ${no ? 'disabled' : ''}>Download and use</button>`}`}` +
    `</section>
  ${weak()
        ? `<section><h3>Browser</h3><p>Nothing to download. The browser may send your voice to its maker, such as Google, to turn it into words.</p>` +
          `<p class="small ${b ? 's-failed' : 'dim'}">${b ? 'This browser has no speech service. Chrome has one.' : ''}</p>` +
          `<button class="btn" data-act="spuse" data-k="browser" ${b ? 'disabled' : ''}>Use this one</button></section>`
        : ''}` +
    `</div>`;
};

/* a page opened from a plain http address gets no microphone: say so clearly and show the address that works */
const secureText = shut => {
  const here = `http://localhost:${location.port || 80}/${location.hash}`;
  return `<h2>The microphone is blocked at this address</h2><p>Browsers allow the microphone only at localhost or https.</p>` +
    `<p>On the computer where One Content Hub runs, open this address instead:</p><p><a class="btn main" href="${esc(here)}" dir="ltr">` +
    `${esc(here.split('#')[0])}</a></p><p class="small dim">On another device you need an https address. The README explains how.</p>` +
    `<button class="link" data-act="${shut}">Not now</button>`;
};

const engineSettings = () => engine
  ? `<section class="sec" id="spset"><h2>Voice</h2><p class="lead">How the app hears you: in the teleprompter, and when you speak instead of typing.</p><p>` +
    `${own() ? 'Now: Professional' : byBrowser() ? 'Now: Browser' : 'It asks you the first time.'}</p>` +
    `${engineChoice()}` +
    `${engine.state === 'ready' ? '<button class="link" data-act="spremove">Remove the Professional engine from this computer</button>' : ''}` +
    `</section>`
  : '<section class="sec" id="spset"></section>';

const redrawEngine = () => {
  const p = $('#prask');
  if (p && !p.hidden) askEngine(true);
  const s = $('#spset');
  if (s) s.outerHTML = engineSettings();
  if (vbox.open) voiceWindow();
};

async function watchEngine() {  // while it downloads
  while (engine?.state === 'getting') {
    await new Promise(r => setTimeout(r, 1000));
    try { engine = await api('GET', '/api/speech'); } catch { continue; }
    redrawEngine();
  }
  if (engine?.state === 'ready' && engine.choice === 'nano' && vbox.open) {
    vbox.close();
    toast('Ready. Press the microphone and speak');
  }
  if (engine?.state === 'ready' && engine.choice === 'nano' && R && !$('#prask').hidden) {
    askEngine(false);
    A.prvoice();
  }
}

const earPost = (u, body) =>
  fetch('/api/speech/' + u,
    {
      method: 'POST',
      body,
      headers: { 'X-Hub': '1', ...(typeof body === 'string' ? { 'Content-Type': 'application/json' } : {}) },
      signal: AbortSignal.timeout(60000)
    }).then(async r => {
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw Error(d.detail || 'That did not work. Try again');
      return d;
    });

Object.assign(A, {
  spuse: async d => {
    engine = await api('PUT', '/api/speech', { choice: d.k });
    if (d.k === 'nano' && engine.state !== 'ready') {
      engine = await api('POST', '/api/speech/get');
      redrawEngine();
      watchEngine();
      return;
    }
    if (R) {
      askEngine(false);
      A.prvoice();
    } else if (vbox.open) {
      vbox.close();
      toast('Ready. Press the microphone and speak');
    } else {
      redrawEngine();
      toast('Saved');
    }
  },
  spstop: async () => { engine = await api('DELETE', '/api/speech'); },
  spremove: async () => {
    engine = await api('DELETE', '/api/speech');
    redrawEngine();
    toast('Removed');
  },
});
