// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The set-up chat that creates a brand or changes it, and setting one up by hand.
   Gives: say, draftCard, talk, tell. */
let say = '';

function draftCard(m) {
  const d = m.data.draft, now = data.target ? hub.brands.find(b => b.id === data.target) : null;
  const c = { ...(now?.colors || { background: '#101418', text: '#FFFFFF', accent: '#2FB9AC' }), ...(d.colors || {}) };
  const l = d.language || now?.language, facts = [l && lang(l), d.dialect].filter(Boolean).join(', ');
  return `<section class="draft" aria-label="Draft"><h2>${now ? 'Suggested changes' : 'Your brand so far'}</h2>` +
    `${frame(c, d.name || now?.name, d.handle ?? now?.handle)}<h3 dir="auto">${esc(d.name || now?.name)}</h3>` +
    `${facts ? `<p class="small dim">${esc(facts)}</p>` : ''}
  <ul class="points">${d.summary.map(x => `<li dir="auto">${esc(x)}</li>`).join('')}</ul>
  ${Object.entries(d.files)
        .map(([p, t]) => `<details><summary>` +
            `${esc({ 'BRAND.md': 'Brand guide', 'STYLE.md': 'Style', 'CLAUDE.md': 'Rules', 'CONTENT_PLAN.md': 'Content plan', 'PRODUCTS.md': 'Products' }[p] ||
                p.split('/').slice(2).join('/'))}` +
            `</summary><pre dir="auto">${esc(t)}</pre></details>`)
        .join('')}
  ${m.data.saved
            ? '<p class="ok">Saved</p>'
            : `<button class="btn main full" data-act="accept" data-k="${m.id}">${now ? 'Save these changes' : 'Create this brand'}</button>` +
              `<p class="small dim">Not right yet? Say what to change in the chat. You can also edit everything later.</p>`}` +
    `</section>`;
}

function talk() {
  const ms = data.messages, last = ms[ms.length - 1], draft = [...ms].reverse().find(m => m.data.draft), t = data.target;
  const first = t
    ? [['Make the voice warmer', 'Make the voice warmer and more personal'], ['Add ten new ideas', 'Add ten new ideas to the content plan'],
      ['Add a product', 'I want to add a product']]
    : [['Interview me', 'Interview me, one question at a time'], ['I have a website', 'I already have a brand and a website. Ask me for the address first']];
  const chips = data.busy
    ? ''
    : !ms.length
    ? first.map(([l, s]) => `<button class="btn" data-act="quick" data-k="${esc(s)}">${l}</button>`).join('')
    : (last.data.choices || []).map(c => `<button class="btn" dir="auto" data-act="quick" data-k="${esc(c)}">${esc(c)}</button>`).join('');
  return `<div class="top">${t ? '<div><a class="link dim" href="#/brand">Back to brand</a></div>' : ''}<h1>` +
    `${t ? `Change <bdi>${esc(B?.name)}</bdi> by chat` : 'Create a brand'}</h1></div>
  <div class="talk ${draft ? 'has' : ''}"><section class="chat" aria-label="Chat"><div class="msgs" id="msgs" role="log">
  ${ms.length
        ? ''
        : `<p class="lead big">` +
          `${t
              ? 'Say what should change. You see every change before it is saved.'
              : 'Describe it in your own words and language, by speaking or writing: what it is about, who it is for, how it should sound and look. Or let ' +
                'me interview you.'}` +
          `</p>`}
  ${ms.map(m => m.role === 'error'
              ? `<p class="m s-failed" role="alert">${esc(m.text)} <button class="link" data-act="resend">Try again</button></p>`
              : `<p class="m ${m.role}" dir="auto">${esc(m.text)}</p>`)
              .join('')}
  ${data.busy ? '<div class="m wait"><progress aria-label="Thinking"></progress><button class="link small" data-act="hush">Stop</button></div>' : ''}</div>
  ${chips ? `<div class="chips">${chips}</div>` : ''}
  <form class="say" id="sayform"><label class="sr" for="say">Your message</label>` +
    `<textarea id="say" dir="auto" rows="2" maxlength="12000" ` +
    `placeholder="${t ? 'For example: use shorter hooks' : 'For example: I run a small bakery in Lyon and want short videos in French'}">${esc(say)}` +
    `</textarea>${speakBtn()}<button class="btn main" ${data.busy ? 'disabled' : ''}>Send</button></form>
  <p class="small dim">${t ? '' : '<button class="link small" data-act="byhand">Set it up by hand instead</button> &nbsp; '}` +
    `${ms.length ? '<button class="link small" data-act="fresh">Start over</button>' : ''}</p></section>${draft ? draftCard(draft) : ''}</div>`;
}

async function tell(text) {
  if (page === 'posts') {
    if (!data.talk.busy) await tellPost(text);
    return;
  }
  if (data.busy) return;
  await api('POST', '/api/chat', { target: data.target, text });
  say = '';
  await go();
}

Object.assign(A, {
  quick: d => tell(T(d.k)),
  resend: () => tell(''),
  hush: async () => {
    await api('POST', '/api/chat/stop', { target: data.target });
    await go();
  },
  fresh: () =>
    dlg(`<h2 id="dlgt">Start the chat over?</h2><p>The messages are removed. ` +
        `${data.target ? 'Your brand stays as it is.' : 'A draft that you have not created yet is removed too.'}</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="fresh2">Start over</button></div>`),
  fresh2: async () => {
    await api('POST', '/api/chat/clear', { target: data.target });
    $('#dlg').close();
    await go();
  },
  accept: async d => {
    const t = data.target, r = await api('POST', '/api/chat/accept', { target: t, message: +d.k });
    await loadHub(r.id);
    toast(t ? 'Saved. Earlier texts are kept in each file’s versions' : `${B.name} is ready`);
    open(t ? 'brand' : '');
  },
  byhand: () =>
    dlg(`<h2 id="dlgt">Set up a brand</h2><p class="dim">Only the name is needed. You can change everything later.</p><div style="margin-top:16px">` +
        `${row('name', 'Name', '')}${row('handle', 'Handle (optional)', '')}${langSel('en')}${row('dialect', 'Dialect or accent (optional)', '')}
    <label class="f"><span>What it is about (optional)</span><textarea id="b-what" dir="auto"></textarea></label><label class="f">` +
        `<span>Who it is for (optional)</span><textarea id="b-audience" dir="auto"></textarea></label><label class="f">` +
        `<span>How it should sound (optional)</span><textarea id="b-voice" dir="auto"></textarea></label><label class="f">` +
        `<span>Your style (optional)</span><textarea id="b-style" dir="auto" maxlength="20000"></textarea><span class="small dim hint">` +
        `Paste a script you like, or name creators and what you like about them. Empty: the agent chooses what fits.</span></label>` +
        `${colors({ background: '#101418', text: '#FFFFFF', accent: '#2FB9AC' })}</div><p id="err2" class="small s-failed" role="alert"></p>` +
        `<div class="acts">` +
        `${cancelBtn}<button class="btn main" data-act="makebrand">Create brand</button></div>`),
  makebrand: async () => {
    if (!$('#b-name').value.trim()) {
      $('#err2').textContent = 'Give the brand a name first';
      $('#b-name').focus();
      return;
    }
    const r = await api('POST', '/api/brands', { ...basics(), what: $('#b-what').value, audience: $('#b-audience').value, voice: $('#b-voice').value, style: $('#b-style').value });
    $('#dlg').close();
    await loadHub(r.id);
    toast(`${B.name} is ready`);
    open('');
  },
});

document.addEventListener('submit', async e => {
  if (e.target.id !== 'sayform') return;
  e.preventDefault();
  const t = $('#say').value.trim();
  try { if (t) await tell(t); } catch (x) { toast(x.message); }
});

document.addEventListener('keydown', e => {
  if (e.target.id === 'say' && e.key === 'Enter' && !e.shiftKey && !e.isComposing && !phone.matches) {
    e.preventDefault();
    $('#sayform').requestSubmit();
  }
});

document.addEventListener('input', e => {
  const t = e.target;
  if (t.id === 'say') say = t.value;
});
