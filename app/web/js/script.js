// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Script step: the lines that can be edited, the marks where the face is on screen, and comparing two scripts.
   Gives: scriptStep, script, line, side2, compare, unmark, saveScript, lineOf, hidePop, faces. */
function scriptStep() {
  return data.idea
    ? `<div class="body wide"><div><h2>Planned for ${data.due ? fday(when(data.due)) : 'no date yet'}</h2><p class="lead" dir="auto">` +
      `${esc(data.note) || 'No script yet.'}</p><button class="btn main" data-act="write" data-id="${esc(data.id)}">Write the script</button></div></div>`
    : data.skip_script ? '<div class="body wide"><div><h2>No script for this one</h2><p class="lead">You started from a finished recording.</p></div></div>'
    : data.compare ? compare()
    : !data.lines.length ? `<div class="body wide"><div><h2>No script yet</h2><p class="lead">The agent has not written it yet.</p></div></div>`
    : `<div class="body"><section><h2>Script, version ${data.script_v}${data.writer ? ' · ' + data.writer : ''}</h2>` +
      `${data.stage === 0 || reopen === data.id
          ? `<p class="lead">Click any line to edit it. Press Enter for a new line. Select words, or use the button beside a line, to mark where your face ` +
            `is on screen. <span id="saved" role="status"></span></p><p class="pr-open">${promptBtn()}</p>${script(true)}`
          : `<p class="lead">Underlined words are the parts with your face on screen.</p><p class="pr-open">${promptBtn()}` +
            `<button class="btn" data-act="reopen">Edit script</button></p>${script(false)}`}` +
      `</section>${ask('For example: make the hook shorter')}</div>` +
      `${data.stage === 0
          ? bar('Next, you record it and upload the video.', approveBtn('Approve script'))
          : reopen === data.id
          ? bar('Your changes save as you type. The approved script file is updated when you finish.',
            '<button class="btn main" data-act="redone">Done editing</button>')
          : ''}`;
}

const script = edit => `<ol class="script ${B.dir} ${edit ? '' : 'read'}" id="script">${data.lines.map((t, i) => line(t, i, edit)).join('')}</ol>` +
  `${edit ? '<button class="link" data-act="addline">Add a line</button>' : ''}`;

const line = (t, i, edit) => `<li><div class="ln" dir="${B.dir}"><p translate="no" dir="${B.dir}" lang="${esc(B.language)}" ` +
  `${edit ? `contenteditable="true" role="textbox" aria-label="Line ${i + 1}"` : ''}>${marked(t)}</p>` +
  `${edit ? `<button class="face" data-act="face" aria-pressed="${t.includes('<u>')}">${t.includes('<u>') ? 'Face on' : 'Show face'}</button>` : ''}</div>` +
  `<span class="n">${i + 1}</span></li>`;

let side2 = 0;  // the script shown on a phone

/* the two scripts row by row: by hook, body and ending when both say where those are, else by line order */
function compare() {
  const c = data.compare, got = c.filter(x => x.lines.length);
  const cut = x => {
    const [h, e] = x.parts;
    return [x.lines.slice(0, h), x.lines.slice(h, x.lines.length - e), x.lines.slice(x.lines.length - e)];
  };
  const parts = got.every(x => x.parts);
  const groups = parts ? ['Hook', 'Body', 'Ending'].map((name, i) => [name, c.map(x => x.lines.length ? cut(x)[i] : [])]) : [['', c.map(x => x.lines)]];
  const rows = groups.map(([name, cols]) => `${name ? `<h3 class="part">${name}</h3>` : ''}` +
    `${Array.from({ length: Math.max(...cols.map(l => l.length)) },
      (_, r) => cols.map((l, i) => `<p translate="no" class="c${i}" dir="${B.dir}" lang="${esc(B.language)}">${l[r] ? marked(l[r]) : ''}</p>`).join(''))
      .join('')}`).join('');
  const head = c.map((x, i) => `<div class="c${i}"><h3>${esc(x.agent)}${x.lines.length ? `, version ${x.v}` : ''}</h3>` +
    `${x.title ? `<p dir="auto">${esc(x.title)}</p>` : ''}${x.lines.length
      ? `<p style="margin-top:8px"><button class="btn main" data-act="use" data-k="${x.v}">Use this one</button></p>` +
        `${x.note ? `<details class="small dim"><summary>Notes from the agent</summary><p class="note" dir="auto">${esc(x.note)}</p></details>` : ''}`
      : `<p class="s-failed small" dir="auto">No script: ${esc(x.error)}</p><p style="margin-top:8px">` +
        `<button class="btn" data-act="retry" data-k="${x.job}">Try again</button></p>`}` +
    `</div>`).join('');
  return `<div class="body wide"><div><h2>Compare the two scripts</h2><p class="lead">Use one to keep editing it. The other stays as an older version.</p>` +
    `<div class="seg swap" role="group" aria-label="Script to show">` +
    `${c.map((x, i) => `<button data-act="swap" data-k="${i}" aria-pressed="${side2 === i}">${esc(x.agent)}</button>`).join('')}</div>` +
    `<div class="cmp ${c.length > 1 ? 'show' + side2 : 'one'}">${head}${rows}</div></div></div>`;
}

const unmark = p =>
  [...p.childNodes].map(n => n.nodeName === 'MARK' ? (n.textContent.trim() ? `<u>${n.textContent}</u>` : n.textContent) : n.textContent).join('');

function saveScript() {
  data.lines = [...document.querySelectorAll('#script .ln p')].map(unmark);
  const id = data.id, lines = data.lines;
  later(() => api('PUT', `/api/videos/${encodeURIComponent(id)}/script`, { lines }));
}

const lineOf = n => (n.nodeType === 3 ? n.parentElement : n)?.closest?.('.ln p[contenteditable]');
const hidePop = () => document.querySelector('.pop')?.remove();

const faces = () => document.querySelectorAll('#script .face').forEach(b => {
  const on = !!b.parentElement.querySelector('mark');
  b.setAttribute('aria-pressed', on);
  b.textContent = on ? 'Face on' : 'Show face';
});

Object.assign(A, {
  use: async d => {
    await api('POST', V() + '/use', { v: +d.k });
    side2 = 0;
    await go();
  },
  swap: d => {
    side2 = +d.k;
    draw();
  },
  face: (d, b) => {
    const p = b.parentElement.querySelector('p'), on = p.querySelector('mark');
    if (on) p.textContent = p.textContent;
    else {
      const m = document.createElement('mark');
      m.textContent = p.textContent;
      p.replaceChildren(m);
    }
    faces();
    saveScript();
  },
  mark: async () => {
    const s = getSelection();
    if (!s.rangeCount) return;
    const r = s.getRangeAt(0), p = lineOf(r.startContainer), a = document.createRange();
    a.setStart(p, 0);
    a.setEnd(r.startContainer, r.startOffset);
    const i = a.toString().length, t = p.textContent, j = i + r.toString().length, on = [];
    let x = 0;
    p.childNodes.forEach(n => { for (let k = 0; k < n.textContent.length; k++) on[x++] = n.nodeName === 'MARK'; });
    for (let k = i; k < j; k++) on[k] = true;
    const out = [];
    for (let k = 0; k < t.length;) {
      let e = k;
      while (e < t.length && !!on[e] === !!on[k]) e++;
      if (on[k]) {
        const m = document.createElement('mark');
        m.textContent = t.slice(k, e);
        out.push(m);
      } else out.push(t.slice(k, e));
      k = e;
    }
    p.replaceChildren(...out);
    s.removeAllRanges();
    hidePop();
    faces();
    saveScript();
  },
  reopen: () => {
    reopen = data.id;
    draw();
    $('#script .ln p')?.focus();
  },
  redone: async () => {
    await flush();
    await api('POST', V() + '/script-file');
    reopen = '';
    toast('Script saved');
    draw();
  },
  addline: () => {
    const l = document.createElement('template');
    l.innerHTML = line('', $('#script').children.length, true);
    $('#script').append(l.content);
    $('#script li:last-child p').focus();
  },
});

document.addEventListener('paste', e => {
  if (e.target.closest?.('.ln p')) {
    e.preventDefault();
    document.execCommand('insertText', false, e.clipboardData.getData('text/plain').replace(/\s+/g, ' '));
  }
});

// Enter splits the line at the cursor: the words after it move to a new line just below
document.addEventListener('keydown', e => {
  if (e.key !== 'Enter' || e.isComposing || !e.target.matches('.ln p')) return;
  e.preventDefault();
  const p = e.target, s = getSelection();
  if (!s.rangeCount) return;
  const r = s.getRangeAt(0);
  r.deleteContents();
  r.setEnd(p, p.childNodes.length);
  const rest = r.extractContents(), t = document.createElement('template');
  t.innerHTML = line('', 0, true);
  const li = t.content.firstElementChild, q = li.querySelector('p');
  q.replaceChildren(rest);
  p.closest('li').after(li);
  $('#script').querySelectorAll(':scope > li').forEach((x, i) => {
    x.querySelector('.n').textContent = i + 1;
    x.querySelector('.ln p').setAttribute('aria-label', 'Line ' + (i + 1));
  });
  q.focus();
  const c = document.createRange();
  c.setStart(q, 0);
  c.collapse(true);
  s.removeAllRanges();
  s.addRange(c);
  faces();
  saveScript();
});

document.addEventListener('selectionchange', () => {
  hidePop();
  const s = getSelection();
  if (!s.rangeCount || s.isCollapsed || !s.toString().trim()) return;
  const r = s.getRangeAt(0), p = lineOf(r.startContainer);
  if (!p || p !== lineOf(r.endContainer)) return;
  const b = r.getBoundingClientRect(), n = document.createElement('button');
  n.className = 'pop';
  n.dataset.act = 'mark';
  n.textContent = 'Show face here';
  n.style.left = b.left + b.width / 2 + 'px';
  n.style.top = b.top - 6 + 'px';
  document.body.append(n);
});
