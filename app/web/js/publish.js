// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Publish step: the text for each platform and the record of where it was posted. Posts use it too.
   Gives: publishStep, FL, field, elsewhere, texts, left, post, record, copyNow. */
function publishStep() {
  return `<div class="body ${files() ? 'beside' : 'wide'}"><div>` +
    `${data.pieces.length
        ? `<h2>Post it</h2><p class="lead">Choose the version and platform, then press Autofill. <span id="saved" role="status"></span></p>${texts(true)}`
        : `<h2>Where it was posted</h2><p class="lead">This folder has no post texts.</p>${record('Main')}`}` +
    `</div>${files()}</div>`;
}

const FL = { title: 'title', text: 'caption', hash: 'hashtags', tags: 'tags', pin: 'pinned comment' };
let field = 'title';

function elsewhere(n) {
  const has = data.pieces.map((x, i) => [x, i]).filter(([x]) => x.copy[tab]);
  return has.length
    ? `<div class="empty"><p>This version has no ${n} text. You have one in:</p><p class="acts2" style="margin-top:12px">` +
      `${has.map(([x, i]) => `<button class="btn" data-act="version" data-k="${i}" dir="auto">${esc(x.name)}</button>`).join('')}</p></div>`
    : `<p class="empty">No ${n} text has been written for this video yet.</p>`;
}

function texts(posting) {
  const pc = data.pieces[piece] || data.pieces[0], plats = Object.keys(P).filter(k => pc.copy[k] || (posting && !data.post));
  if (!plats.includes(tab)) tab = plats[0];
  const c = pc.copy[tab], n = P[tab][0];
  const fl = k => `${n} ${k === 'text' && tab === 'youtube' ? 'description' : k === 'pin' && tab === 'linkedin' ? 'first comment' : FL[k]}`;
  const inp = k => k === 'text' || k === 'tags' || k === 'pin'
    ? `<textarea class="${k === 'text' ? 'cap' : ''}" data-c="${k}" dir="auto">${esc(c[k])}</textarea>`
    : `<input type="text" data-c="${k}" dir="auto" ${k === 'title' ? 'maxlength="100"' : ''} value="${esc(c[k])}">`;
  const show = k => k === 'text' || k === 'hash' || k === 'pin' || c[k] || (k === 'title' && tab === 'youtube');
  const all = c ? Object.keys(FL).filter(show) : [], at = all.includes(field) ? field : all[0];  // posting: one text at a time
  const short = k => ({ title: 'Title', text: tab === 'youtube' ? 'Description' : 'Caption', hash: 'Hashtags', tags: 'Tags', pin: 'Comment' })[k];
  const choose = posting && c
    ? `<div class="seg fields" role="group" aria-label="Text to show">` +
      `${all.map(k => `<button data-act="field" data-k="${k}" aria-pressed="${k === at}">${short(k)}</button>`).join('')}</div>`
    : '';
  return `${data.pieces.length > 1
      ? `<label class="f" style="max-width:420px"><span>Version</span><select id="piece">` +
        `${data.pieces.map((x, i) => `<option value="${i}" ${i === piece ? 'selected' : ''}>${esc(x.name)}</option>`).join('')}</select></label>`
      : ''}
  <div class="tabs" role="tablist" aria-label="Platform">${plats.map(k => {
        const p = post(pc.name, k);
        return `<button role="tab" aria-selected="${tab === k}" data-act="tab" data-k="${k}">` +
          `${P[k][0]}${posting && p ? (p.status === 'posted' ? ': posted' : ': scheduled') : ''}</button>`;
      }).join('')}</div>
  <div style="max-width:680px">` +
    `${choose}` +
    `${c
        ? (posting
            ? [at]
            : all).map(k => `<div class="fw"><label class="f"><span>${fl(k)}</span>` +
                `${inp(k)}${k === 'text' ? `<span class="small dim hint" id="left">${left(c)}</span>` : ''}</label>` +
                `${posting ? `<button class="btn" data-act="copy" data-k="${k}">Copy</button>` : ''}</div>`)
        .join('')
        : elsewhere(n)}
  ${posting
            ? `${autofill(n, c, pc)}<div class="acts2"><a class="btn" href="${data.post && tab === 'facebook' ? 'https://www.facebook.com/' : P[tab][2]}" ` +
              `target="_blank" rel="noopener">Open ${n}</a>${c ? '<button class="btn" data-act="copyall">Copy caption with hashtags</button>' : ''}</div>` +
              `${record(pc.name)}`
            : ''}` +
    `</div>`;
}

const left = c => {
  const u = (c.text || '').length + (c.hash ? c.hash.length + 2 : 0);
  return u > LIMIT[tab] ? `<b class="s-failed">${u - LIMIT[tab]} characters over the limit</b>` : `${u} of ${LIMIT[tab]} characters, with hashtags`;
};

const post = (pn, k) => data.posts.find(p => p.piece === pn && p.platform === k);

function record(pn) {
  const row = k => {
    const p = post(pn, k);
    return `<li class="acct">${ico(k)}<div>${P[k][0]}<br><span class="small s-${p ? p.status : 'none'}">` +
      `${p ? `${p.status === 'posted' ? 'Posted' : 'Scheduled for'} ${fmt(when(p.at))}` : 'Not posted yet'}</span></div>` +
      `${p && p.url ? `<a class="btn" href="${esc(p.url)}" target="_blank" rel="noopener">Open post</a>` : ''}` +
      `<button class="btn" data-act="mark" data-k="${k}" data-p="${esc(pn)}">${p ? 'Change' : 'Record post'}</button></li>`;
  };
  return `<section class="sec posts"><h3>Where it is posted</h3><ul>${(data.post ? data.post.platforms : Object.keys(P)).map(row).join('')}</ul></section>`;
}

const copyNow = () => data.pieces[piece].copy[tab];

Object.assign(A, {
  tab: async d => {
    await flush();
    tab = d.k;
    draw();
    refocus(d);
  },
  version: async d => {
    await flush();
    piece = +d.k;
    draw();
    $('#piece')?.focus({ preventScroll: true });
  },
  field: async d => {
    await flush();
    field = d.k;
    draw();
    refocus(d);
  },
  copy: d => copyText(copyNow()[d.k] || '').then(() => toast('Copied')),
  copyall: () => {
    const c = copyNow();
    return copyText([c.text, c.hash].filter(Boolean).join('\n\n')).then(() => toast('Copied'));
  },
  save: async d => {
    const w = $('#when').value;
    if (!w) {
      $('#when').focus();
      return;
    }
    await api('PUT', V() + '/posts', { piece: d.p, platform: d.k, status: $('#pst').value, at: new Date(w) / 1000, url: $('#url').value.trim() });
    $('#dlg').close();
    toast('Saved');
    await go();
  },
  unpost: async d => {
    await api('PUT', V() + '/posts', { piece: d.p, platform: d.k, status: 'none' });
    $('#dlg').close();
    toast('Removed');
    await go();
  },
  record: d => {
    const p = post(d.p, d.k);
    dlg(`<h2 id="dlgt">${P[d.k][0]} post</h2><p class="dim">This only records it here. It does not post anything.</p>` +
        `<label class="f" style="margin-top:16px"><span>Status</span><select id="pst"><option value="posted">Posted</option>` +
        `<option value="scheduled" ${p?.status === 'scheduled' ? 'selected' : ''}>Scheduled on ${P[d.k][0]}</option></select></label><label class="f">` +
        `<span>Date and time</span><input type="datetime-local" id="when" value="${local(p ? when(p.at) : new Date())}"></label><label class="f">` +
        `<span>Link to the post (optional)</span><input type="text" id="url" dir="ltr" value="${esc(p?.url || '')}" placeholder="https://"></label>` +
        `<div class="acts">${p ? `<button class="btn" data-act="unpost" data-k="${d.k}" data-p="${esc(d.p)}">Remove</button>` : ''}${cancelBtn}` +
        `<button class="btn main" data-act="save" data-k="${d.k}" data-p="${esc(d.p)}">Save</button></div>`);
  },
});
