// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The strip that follows the owner on every page: what is uploading, waiting, being made, or ready to check, in all brands.
   Also the box for talking to an agent while it works.
   Gives: nowData, nowAt, nowOpen, AT, gone, mins, spent, portion, track, strip, nowSkew, pullNow, telling, SENT, tellAt, talkBox, moment. */
let nowData = { now: 0, jobs: [] }, nowAt = 0, nowOpen = localStorage.getItem('strip') !== 'small';
const AT = { script: 0, preview: 2, full: 3, package: 4 };  // the step each kind of work belongs to
const gone = JSON.parse(sessionStorage.getItem('strip-gone') || '[]');  // finished work the owner closed

const mins = s => {
  const m = Math.max(1, Math.round(s / 60));
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
};

/* how long, and how much is left by the usual time of this kind of work here */
function spent(j, now) {
  if (j.paused) return 'Paused: you are editing';
  if (j.status === 'queued') return 'Waiting its turn';
  const s = now - j.started, left = j.usual ? j.usual - s : null;
  return `${mins(s)} so far, ${left === null ? 'first time, so no estimate yet' : left > 45 ? `about ${mins(left)} left` : 'should finish soon'}`;
}

const portion = (j, now) => !j.usual || j.status === 'queued' ? 0 : Math.min(.95, (now - j.started) / j.usual);

const track = (step, part, done) => `<span class="nw-steps" aria-hidden="true">` +
  `${STEPS.map((s, i) => `<i class="${i < step || (done && i === step) ? 'done' : i === step ? 'now' : ''}">` +
      `${i === step && !done ? `<b style="width:${Math.round(part * 100)}%"></b>` : ''}</i>`)
      .join('')}` +
  `</span>`;

function strip() {
  const box = $('#now'), t = nowData.now + (Date.now() - nowAt) / 1000, here = page === 'video' ? vid : '';
  const items = [];
  if (up && !(here === up.id && B?.id === up.brand)) {
    const all = up.files.length,
      i = Math.max(0, up.files.findIndex(f => f.state === 'now')),
      f = up.files[i],
      part = (up.files.filter(x => x.state === 'done' || x.state === 'failed').length + f.pct / 100) / all;
    items.push(`<li><a href="#/video/${encodeURIComponent(up.id)}" data-brand="${esc(up.brand)}"><b dir="auto">${esc(up.title)}</b><span>` +
        `${f.pct < 100 ? `Uploading, ${Math.round(part * 100)}%${up.left ? `, about ${mins(up.left)} left` : ''}` : 'Checking the file'}</span>` +
        `<span class="dim">Keep this browser tab open</span>${track(1, part)}</a></li>`);
  }
  for (const j of nowData.jobs) {
    if (here === j.video && B?.id === j.brand) continue;  // its own page shows more
    const over = j.status === 'done' || j.status === 'failed', step = AT[j.kind] ?? -1;
    if (over && gone.includes(j.brand + j.id)) continue;
    const say = j.status === 'done' ? 'Ready to check' : j.status === 'failed' ? 'This did not finish' : KIND[j.kind];
    items.push(`<li class="${j.status}"><a href="#/video/${encodeURIComponent(j.video)}" data-brand="${esc(j.brand)}"><b dir="auto">${esc(j.title)}</b>` +
        `<span class="${j.status === 'failed' ? 's-failed' : ''}">${say}</span>` +
        `${over ? '' : `<span class="dim">${spent(j, t)}</span>`}${step < 0 ? '' : track(step, portion(j, t), j.status === 'done')}</a>` +
        `${over ? `<button class="link small" data-act="nwgone" data-k="${esc(j.brand + j.id)}">Close</button>` : ''}</li>`);
  }
  box.hidden = !items.length || page === 'welcome';
  const h = items.length
    ? `<button class="nw-head" data-act="nwopen" aria-expanded="${nowOpen}"><span>In progress</span><span>${items.length}</span></button>` +
      `${nowOpen ? `<ul>${items.join('')}</ul>` : ''}`
    : '';
  if (box.dataset.h !== h) {
    box.dataset.h = h;
    box.innerHTML = h;
  }
  document.querySelectorAll('[data-spent]').forEach(e => {
    const j = data?.jobs?.find(x => x.id === +e.dataset.spent);
    if (j) {
      const s = spent(j, Date.now() / 1000 + nowSkew);
      if (e.dataset.was !== s) {
        e.dataset.was = s;
        e.textContent = s;
      }
    }
  });
}

let nowSkew = 0;  // the hub's clock against this device's

async function pullNow() {
  if (document.hidden || !hub) return;
  try {
    nowData = await api('GET', '/api/now');
    nowAt = Date.now();
    nowSkew = nowData.now - nowAt / 1000;
  } catch {
    return;
  }
  strip();
}

setInterval(pullNow, 5000);
setInterval(strip, 1000);
addEventListener('hashchange', () => setTimeout(pullNow, 300));

$('#now').addEventListener('click', e => {  // a video of another brand: change to that brand first
  const a = e.target.closest('a[data-brand]');
  if (!a || a.dataset.brand === B?.id) return;
  e.preventDefault();
  setBrand(a.dataset.brand);
  open(a.getAttribute('href').slice(2));
});

/* ---------- talking to the agent while it works */
let telling = '';
const SENT = { sent: 'Sent to the agent', done: 'Done', missed: 'The work stopped before this was done', failed: '' };
let tellAt = true;

function talkBox(j, cut) {
  const t = j.talk || [], asking = t.some(x => x.kind === 'ask' && x.state === 'sent');
  return `<section class="tell"><h3>Talk to the agent</h3><p class="dim small">Add an idea or a change without stopping the work, or ask how it is going.</p>
  ${t.length
      ? `<ul>` +
        `${t.map(x => `<li><p dir="auto">${esc(x.text) || 'How is it going?'}</p>` +
            `${x.kind === 'add'
                ? `<p class="small dim">${SENT[x.state]}</p>`
                : x.state === 'sent'
                ? '<p class="small dim">Looking at the work</p>'
                : `<p class="note ${x.state === 'failed' ? 's-failed' : ''}" dir="auto">${esc(x.reply)}</p>`}` +
            `</li>`)
            .join('')}` +
        `</ul>`
      : ''}
  <label><span class="sr">Your message</span><textarea id="tell" class="low" dir="auto" maxlength="2000" placeholder="For example: make the captions bigger">` +
    `${esc(telling)}</textarea></label>` +
    `${cut
        ? `<label class="chk small"><input type="checkbox" id="tellat" data-cut="${cut[2]}" ${tellAt ? 'checked' : ''}>Attach the current video time</label>`
        : ''}
  <p class="acts2"><button class="btn main" data-act="telladd" data-k="${j.id}">Add to the work</button>` +
    `<button class="btn" data-act="tellask" data-k="${j.id}" ${asking ? 'disabled' : ''}>Ask how it is going</button></p></section>`;
}

document.addEventListener('input', e => {
  if (e.target.id === 'tell') telling = e.target.value;
  if (e.target.id === 'tellat') tellAt = e.target.checked;
});

const moment = () => {
  const c = $('#tellat'), v = $('#files video');
  return c?.checked && v && v.currentTime > 0 ? `At ${len(v.currentTime) || '0:00'} in version ${c.dataset.cut}: ` : '';
};

Object.assign(A, {
  nwopen: () => {
    nowOpen = !nowOpen;
    localStorage.setItem('strip', nowOpen ? 'open' : 'small');
    strip();
  },
  nwgone: d => {
    gone.push(d.k);
    sessionStorage.setItem('strip-gone', JSON.stringify(gone.slice(-60)));
    strip();
  },
  telladd: async d => {
    const text = $('#tell').value.trim();
    if (!text) {
      $('#tell').focus();
      toast('Write your idea first');
      return;
    }
    await api('POST', `/api/jobs/${d.k}/talk`, { kind: 'add', text: moment() + text });
    telling = '';
    $('#tell').value = '';
    $('#tell').blur();
    toast('Sent to the agent');
    await go();
  },
  tellask: async d => {
    const text = $('#tell').value.trim();
    await api('POST', `/api/jobs/${d.k}/talk`, { kind: 'ask', text });
    telling = '';
    $('#tell').value = '';
    $('#tell').blur();
    await go();
  },
});
