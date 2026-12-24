// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Speaking instead of typing. Large text boxes always show a microphone, one-line boxes show it when you are in them; what you
   say is written at the cursor. It uses the same choice of speech engine as the teleprompter (engine.js). Addresses, handles, keys and
   dates are left out.
   Gives: speak, speakBtn. */
const BOX = 'textarea,input[type=text]:not([dir=ltr],#b-handle,#b-youtube,#b-font),input[type=search],.ln p[contenteditable]';
const micB = document.createElement('button'), micSay = document.createElement('div');
micB.type = 'button';
micB.className = 'micb';
micB.title = 'Speak instead of typing (Alt+V)';
micB.setAttribute('aria-label', 'Speak instead of typing');
micB.setAttribute('aria-pressed', 'false');

micB.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a3 3 0 0 0-3 3v5.500a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM18.500 11.500a6.500 6.500 0 ' +
  '0 1-13 0M12 18v3"/></svg>';

micSay.className = 'micsay';
micSay.innerHTML = '<button type="button" dir="auto"></button><span role="status" dir="auto"></span>';
const [micL, micT] = micSay.children;
micSay.hidden = true;  // shown only with words in it

/* the languages that may be spoken: the brand's, the app's and English; for a new brand also those of the browser.
   Auto lets the engine find out; the button fixes one. */
const tongues = () => [...new Set([
  ...(newBrand() ? [...(navigator.languages || []).slice(0, 3), B?.language || ui] : [B?.language || ui]),
  ui,
  'en',
].map(l => l.slice(0, 2).toLowerCase()))].filter(l => engine?.langs.includes(l)).slice(0, 5);

const tongue = () => {
  const l = hadP('tongue', '');
  return tongues().includes(l) ? l : '';
};

const spoken = () => tongue() || tongues().join();
const tongueName = l => { try { return new Intl.DisplayNames(l, { type: 'language' }).of(l); } catch { return l; } };

function tongueLabel() {
  micL.textContent = tongue() ? tongueName(tongue()) : T('Auto');
  micL.title = T('Language you speak');
  micL.hidden = !D || !own() || tongues().length < 2;
}

micL.addEventListener('mousedown', e => e.preventDefault());

micL.addEventListener('click', e => {
  e.preventDefault();
  e.stopPropagation();
  const all = ['', ...tongues()];
  keepP('tongue', all[(all.indexOf(tongue()) + 1) % all.length]);
  tongueLabel();
});

let mbox = null, D = null;  // the box in use, and what is being heard: {on, box, live, stop}

const boxNow = () => {  // a refresh of the page may have drawn it again
  if (mbox && !mbox.isConnected && mbox.id) mbox = document.getElementById(mbox.id);
  return mbox?.isConnected ? mbox : null;
};

function place() {
  const b = boxNow();
  if (!b || $('#prompter').open) {
    micB.remove();
    micSay.remove();
    return;
  }
  const home = b.closest('dialog') || document.body,
    r = b.getBoundingClientRect(),
    rtl = getComputedStyle(b).direction === 'rtl',
    tall = r.height > 60 && b.tagName === 'TEXTAREA';
  if (micB.parentElement !== home) home.append(micB, micSay);
  const x = rtl ? r.left + 5 : r.right - 39, y = b.tagName === 'P' ? r.top + 4 : tall ? r.bottom - 40 : r.top + (r.height - 34) / 2;
  micB.style.cssText = `left:${x}px;top:${y}px`;
  micB.hidden = b.tagName === 'TEXTAREA' || r.width < 90 || y < 0 || y > innerHeight - 20;
  micSay.style.cssText = `left:${Math.max(8, Math.min(innerWidth - 328, rtl ? r.left : r.right - 320))}px;top:${Math.max(48, r.top - 6)}px`;
}

setInterval(() => { if (mbox || micB.isConnected) place(); }, 200);
addEventListener('scroll', place, true);

document.addEventListener('focusin', e => {
  const b = e.target.closest?.(BOX);
  if (b && !b.readOnly && !b.disabled) {
    if (D && D.box !== b && !(b.id && b.id === D.box.id)) D.stop();
    mbox = b;
    place();
  } else if (e.target !== micB && !e.target.closest?.('.speak,.micin')) {
    D?.stop();
    mbox = null;
    place();
  }
});

function telling2(t, bad) {
  micT.textContent = T(t);
  tongueLabel();
  micSay.hidden = !t;
  micSay.classList.toggle('s-failed', !!bad);
  clearTimeout(telling2.t);
  if (bad) telling2.t = setTimeout(() => {
    micT.textContent = '';
    micSay.hidden = true;
  }, 6000);
}

/* puts words at the cursor, as if they were typed: saving, counting and undo keep working */
function type(words) {
  const b = boxNow(), t = words.trim();
  if (!b || !t) return;
  if (document.activeElement !== b) b.focus({ preventScroll: true });
  let before = '', after = '';
  if (b.isContentEditable) {
    const s = getSelection(), r = s.rangeCount ? s.getRangeAt(0) : null;
    if (!r || !b.contains(r.startContainer)) {
      s.selectAllChildren(b);
      s.collapseToEnd();
    }
    const a = getSelection().getRangeAt(0).cloneRange();
    a.setStart(b, 0);
    before = a.toString().slice(-1);
  } else {
    before = b.value.slice(0, b.selectionStart).slice(-1);
    after = b.value.slice(b.selectionEnd, b.selectionEnd + 1);
  }
  const put = (before && !/[\s([«"]/.test(before) && !/^[.,!?؟،]/.test(t) ? ' ' : '') + t + (after && !/[\s.,!?؟،)]/.test(after) ? ' ' : '');
  if (!document.execCommand('insertText', false, put) && !b.isContentEditable) {
    b.setRangeText(put, b.selectionStart, b.selectionEnd, 'end');
    b.dispatchEvent(new Event('input', { bubbles: true }));
  }
}

/* the question which engine to use, or why the microphone is blocked, in a window of its own: the text box may be in one already */
const vbox = document.getElementById('voice');

function voiceWindow() {
  vbox.innerHTML = !isSecureContext
    ? secureText('vclose')
    : `<h2>${weak() ? 'How should it hear you?' : 'Get the voice model first'}</h2>${engineChoice()}` +
      `<p class="small dim" style="margin-top:14px">Used for the teleprompter too. You can remove it in Settings.</p><p style="margin-top:8px">` +
      `<button class="link" data-act="vclose">Not now</button></p>`;
  if (!vbox.open) vbox.showModal();
}

async function speak() {
  if (D) {
    D.stop();
    return;
  }
  if (!boxNow()) return;
  if (!isSecureContext) {
    voiceWindow();
    return;
  }
  if (!engine) engine = await api('GET', '/api/speech');
  const mine = own();
  if (!mine && (browserNo() || !byBrowser())) {
    voiceWindow();
    watchEngine();
    return;
  }
  const id = hadP('mic', ''), me = D = { on: true, box: mbox, live: '', stop: null };
  let s = null, ctx = null, ear = null, done = false;
  const end = (words, error) => {
    if (done) return;
    done = true;
    me.on = false;
    s?.getTracks().forEach(t => t.stop());
    ctx?.close();
    try { ear?.abort(); } catch { /* already stopped */ }
    if (words) type(words);
    if (D === me) D = null;
    micB.setAttribute('aria-pressed', 'false');
    telling2(error || '', !!error);
  };
  me.stop = () => {
    me.on = false;
    if (!mine || !me.finish) end(me.live);
    else telling2('Writing the last words');
  };
  micB.setAttribute('aria-pressed', 'true');
  telling2('Allow the microphone if the browser asks');
  try {
    if (mine || !oneMic) {
      try {
        s = await navigator.mediaDevices.getUserMedia({ audio: id ? { deviceId: { exact: id } } : true });
      }
      catch (e) {
        if (!id || e.name !== 'OverconstrainedError') throw e;
        s = await navigator.mediaDevices.getUserMedia({ audio: true });
      }
    }
  } catch (e) {
    end('', ERR[e.name === 'NotAllowedError' ? 'not-allowed' : 'audio-capture']);
    return;
  }
  if (!me.on) {
    end('');
    return;
  }
  const got = (finals, live) => {
    finals.forEach(type);
    me.live = live;
    telling2(live ? live.split(/\s+/).slice(-9).join(' ') : 'Listening');
    place();
  };
  if (!mine) {
    const run = () => {
      ear = new Heard();
      Object.assign(ear,
        { lang: B && !newBrand() ? hadP('accent-' + B.id, '') || accents(B.language)[0] : navigator.language, continuous: true, interimResults: true });
      ear.onresult = e => {
        if (!me.on) return;
        const f = [], l = [];
        for (let i = e.resultIndex; i < e.results.length; i++) (e.results[i].isFinal ? f : l).push(e.results[i][0].transcript);
        got(f, l.join(' '));
      };
      ear.onerror = e => { if (ERR[e.error]) end(me.live, ERR[e.error]); };
      ear.onend = () => {
        if (!me.on || done) return;
        const l = me.live;
        me.live = '';
        if (l) type(l);
        setTimeout(() => { if (me.on && !done) run(); }, 300);
      };
      if (s) ear.start(s.getAudioTracks()[0]);
      else ear.start();
    };
    telling2('Listening');
    try { run(); } catch { end('', 'That did not work. Try again'); }
    return;
  }
  me.finish = true;  // the last words are still on their way when the button is pressed
  const bag = [];
  let sid = '';
  try {
    ctx = new AudioContext({ sampleRate: 16000 });
    await ctx.audioWorklet.addModule('/js/mic.js');
    const node = new AudioWorkletNode(ctx, 'pcm', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' });
    node.port.onmessage = e => { if (me.on) bag.push(e.data); };
    ctx.createMediaStreamSource(s).connect(node);
    telling2('Listening');  // what is said while the engine starts is kept
    sid = (await earPost('listen', JSON.stringify({ lang: spoken() }))).id;
    const quietSince = () => Date.now() - me.heard > 60000;
    me.heard = Date.now();
    while (me.on || bag.length) {
      if (me.on && bag.length < 3) {
        await new Promise(r => setTimeout(r, 40));
        continue;
      }
      const r = await earPost(sid + '/hear?lang=' + spoken(), new Blob(bag.splice(0)));
      if (r.live || r.done.length) me.heard = Date.now();
      if (!boxNow()) {
        me.live = '';
        break;
      }
      if (r.live !== me.live || r.done.length) got(r.done, r.live);
      if (me.on && quietSince()) me.on = false;  // forgotten: do not listen for ever
    }
    end(me.live);
  } catch (e) {
    end(me.live, e.name === 'TimeoutError' ? 'The speech engine took too long to answer' : e.message);
  }
  finally {
    if (sid) earPost(sid + '/end', '{}').catch(() => {});
  }
}

micB.addEventListener('mousedown', e => e.preventDefault());  // the cursor stays in the text box

micB.addEventListener('click', e => {
  e.preventDefault();
  e.stopPropagation();
  speak().catch(x => toast(x.message));
});

document.addEventListener('keydown', e => {
  if (e.altKey && !e.ctrlKey && !e.metaKey && e.code === 'KeyV' && boxNow()) {
    e.preventDefault();
    speak().catch(x => toast(x.message));
  }
});

/* the microphone that stays in every large text box */
const hearing = b => !!D && (D.box === b || (!!b.id && D.box.id === b.id));

function micIn() {
  document.querySelectorAll('textarea:not(#say)').forEach(b => {
    let m = b.nextElementSibling;
    if (!m?.classList.contains('micin')) {
      m = document.createElement('button');
      m.type = 'button';
      m.className = 'micb micin';
      m.innerHTML = micB.innerHTML;
      m.title = T('Speak instead of typing (Alt+V)');
      m.setAttribute('aria-label', T('Speak instead of typing'));
      m.addEventListener('mousedown', e => e.preventDefault());
      m.addEventListener('click', e => {
        e.preventDefault();
        e.stopPropagation();
        if (!hearing(b)) b.focus({ preventScroll: true });
        speak().catch(x => toast(x.message));
      });
      b.after(m);
    }
    const p = m.offsetParent, r = b.getBoundingClientRect();
    m.hidden = !r.width || b.disabled || b.readOnly;
    if (!p || m.hidden) return;
    const q = p.getBoundingClientRect(), rtl = getComputedStyle(b).direction === 'rtl';
    m.style.left = `${(rtl ? r.left + 5 : r.right - 39) - q.left - p.clientLeft + p.scrollLeft}px`;
    m.style.top = `${r.bottom - 39 - q.top - p.clientTop + p.scrollTop}px`;
    m.setAttribute('aria-pressed', hearing(b));
  });
}

setInterval(micIn, 200);

/* the chats show it beside Send */
const speakBtn = () => `<button type="button" class="micb speak" data-act="speaknow" aria-pressed="${!!D}" title="Speak instead of typing (Alt+V)" ` +
  `aria-label="Speak instead of typing">${micB.innerHTML}</button>`;

const speakLabel = () => document.querySelectorAll('.speak').forEach(b => b.setAttribute('aria-pressed', !!D));
setInterval(speakLabel, 200);
document.addEventListener('mousedown', e => { if (e.target.closest('.speak')) e.preventDefault(); });

Object.assign(A, {
  speaknow: () => {
    if (!D) $('#say').focus();
    speak().catch(x => toast(x.message));
  },
  vclose: () => vbox.close(),
});
