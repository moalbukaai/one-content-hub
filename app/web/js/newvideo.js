// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Starting a video: the New video dialog, the choice of who writes, and writing the script of an idea.
   Gives: WRITERS, writers, shapeSel. */
const WRITERS = [
  ...Object.entries(WHO),
  ['codex+claude', 'Codex and Claude Code'],
  ['codex+opencode', 'Codex and OpenCode'],
  ['claude+opencode', 'Claude Code and OpenCode']
];

const writers = sel => `<label class="f"><span>Written by</span><select id="agent">` +
  `${WRITERS.map(([k, t]) => `<option value="${k}" ${k === sel ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`;

const shapeSel = '<label class="f"><span>Shape</span><select id="shape"><option value="">Choose by length (over 3 minutes is wide)</option><option ' +
  'value="vertical">Vertical, 9:16</option><option value="wide">Wide, 16:9</option></select></label>';

Object.assign(A, {
  new: () =>
    dlg(`<h2 id="dlgt">New video</h2><p class="dim">How do you want to start?</p><button class="choice" data-act="form" data-k="script">` +
        `<span>Write a script for me</span><span class="small dim">Choose an idea from your plan, type a topic, or let the agent suggest one</span></button>` +
        `<button class="choice" data-act="form" data-k="upload"><span>I already have a video</span>` +
        `<span class="small dim">Upload your files and go straight to editing</span></button><div class="acts">${cancelBtn}</div>`),
  form: async d => {
    const s = d.k === 'script', r = await api('GET', '/api/plan?limit=200');
    const from = (k, t) => `<button type="button" data-act="from" data-k="${k}" aria-pressed="false">${t}</button>`;
    dlg(`<h2 id="dlgt">${s ? 'What is the video about?' : 'Which video is this?'}</h2>` +
        `<div class="seg three" role="group" aria-label="Start from" style="margin-top:16px">` +
        `${from('plan', 'From my plan')}${from('new', s ? 'New topic' : 'New name')}${s ? from('suggest', 'Suggest one') : ''}</div>
    <div data-from="plan" hidden>` +
        `${r.rows.length
            ? `<label class="f" style="margin-top:16px"><span>Find an idea</span><input type="search" id="fi" dir="auto"></label>` +
              `<ul class="ideas" id="ideas" role="radiogroup" aria-label="Ideas">` +
              `${r.rows.map(v => `<li><label><input type="radio" name="idea" value="${esc(v.id)}"><span><span dir="auto">${esc(v.title)}</span>` +
                  `<span class="small dim">${v.due ? fday(when(v.due)) : 'No date'}</span></span></label></li>`)
                  .join('')}` +
              `</ul>`
            : '<p class="empty">Your plan is empty. Type a new topic instead.</p>'}` +
        `</div>
    <div data-from="new" hidden>${topic(s ? 'Topic' : 'Name')}</div><div data-from="suggest" hidden>` +
        `<p class="lead" style="margin-top:16px">The agent reads your content plan and past videos, picks a fresh topic and writes the script.</p></div>
    <p id="err2" class="small s-failed" role="alert"></p>${s ? writers(r.agent) : ''}` +
        `${shapeSel.replace('Choose by length (over 3 minutes is wide)', 'Choose for me')}<label class="f"><span>Notes for the agent (optional)</span>` +
        `<textarea id="note" dir="auto"></textarea></label><div class="acts">${cancelBtn}<button class="btn main" data-act="create" data-k="${d.k}">` +
        `${s ? 'Write script' : 'Continue to upload'}</button></div>`);
    A.from({ k: r.rows.length ? 'plan' : 'new' });
  },
  from: d => {
    $('#dlg').dataset.from = d.k;
    document.querySelectorAll('#dlg [data-act=from]').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === d.k));
    document.querySelectorAll('#dlg div[data-from]').forEach(x => { x.hidden = x.dataset.from !== d.k; });
    $('#err2').textContent = '';
    (d.k === 'new' ? $('#topic') : d.k === 'plan' ? $('#fi') : null)?.focus();
  },
  create: async d => {
    const from = $('#dlg').dataset.from, more = { shape: $('#shape').value, note: $('#note').value, agent: $('#agent')?.value || '' };
    let r;
    if (from === 'plan') {
      const p = $('#dlg [name=idea]:checked');
      if (!p) {
        $('#err2').textContent = 'Choose an idea first';
        return;
      }
      r = await api('POST', `/api/videos/${encodeURIComponent(p.value)}/begin`, { mode: d.k, ...more });
    } else {
      const t = from === 'new' ? need() : '';
      if (from === 'new' && !t) return;
      r = await api('POST', '/api/videos', { mode: from === 'suggest' ? 'suggest' : d.k, title: t, ...more });
    }
    $('#dlg').close();
    open('video/' + encodeURIComponent(r.id));
  },
  write: d =>
    dlg(`<h2 id="dlgt">Write the script</h2>${writers(data.agent)}<div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="begin" data-id="${esc(d.id)}">Write script</button></div>`),
  begin: async d => {
    const r = await api('POST', `/api/videos/${encodeURIComponent(d.id)}/begin`, { agent: $('#agent').value });
    $('#dlg').close();
    open('video/' + encodeURIComponent(r.id));
  },
});
