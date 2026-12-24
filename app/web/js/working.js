// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* What the video page shows while an agent works or after it failed, and watching the edit live: Remotion Studio inside the page.
   Gives: together, lastCut, seeing, watched, working, WAIT, placeStudio, watchPanel, failed. */
function together(list) {  // two agents writing the same script
  return `<div class="body wide"><div class="working"><h2>Two agents are writing the script</h2><progress aria-label="Writing the script"></progress>` +
    `${list.map(j => `<p style="margin-top:14px"><b>${esc(j.agent)}</b>: ` +
        `${j.status === 'queued'
            ? 'waiting its turn'
            : j.status === 'running' ? 'writing' : j.status === 'done' ? 'finished' : `did not finish. ${esc(j.error)}`}` +
        `</p>${j.activity ? `<p class="dim note" dir="auto">${esc(j.activity)}</p>` : ''}`)
        .join('')}` +
    `<p style="margin-top:22px"><button class="btn" data-act="stop" data-k="${list.find(active).id}">Stop both</button></p>${talkBox(list.find(active))}` +
    `</div>` +
    `</div>`;
}

/* the version to watch while the agent makes the next one */
function lastCut(j) {
  if (data.post || !['preview', 'full', 'package'].includes(j.kind)) return null;
  const full = j.kind !== 'preview' && data.full;
  return full
    ? [data.full, `Full video, version ${data.full_v}`, data.full_v]
    : data.preview ? [data.preview, `First 30 seconds, version ${data.preview_v}`, data.preview_v] : null;
}

function working() {
  const j = data.jobs.find(active);
  const pair = j.grp ? data.jobs.filter(x => x.grp === j.grp).reverse() : [];
  if (pair.length > 1) return together([...new Map(pair.map(x => [x.agent, x])).values()]);
  const live = j.status === 'running' && (j.kind === 'preview' || j.kind === 'full') && data.studio;
  const cut = lastCut(j), left = watched(live, cut);
  return `<div class="body ${left ? 'again' : 'wide'}">${left}` +
    `<div class="working"><h2>${j.paused ? 'Paused: your turn to edit' : KIND[j.kind]}</h2>` +
    `${j.paused ? '' : `<progress aria-label="${KIND[j.kind]}"></progress>`}<p class="dim">` +
    `${j.paused
        ? 'The agent is frozen. Make your changes, save, then continue.'
        : j.status === 'queued'
        ? 'Waiting for the work before it to finish.'
        : `${esc(j.agent)} started at ${ftime(when(j.started))}. You can leave this page and work on another video.`}` +
    `</p>${j.status === 'running' && !j.paused ? `<p class="dim" data-spent="${j.id}">${spent(j, Date.now() / 1000 + nowSkew)}</p>` : ''}` +
    `${j.request ? `<p dir="auto" style="margin-top:14px">${esc(j.request)}</p>` : ''}` +
    `${j.activity ? `<p class="dim note" dir="auto" style="margin-top:14px">${esc(j.activity)}</p>` : ''}<p class="acts2" style="margin-top:22px">` +
    `${live
        ? `${phone.matches ? ownWindow(live, 'btn') : ''}<button class="btn${j.paused ? ' main' : ''}" data-act="${j.paused ? 'resume' : 'hold'}" data-k="${j.id}">` +
          `${j.paused ? 'Done, continue' : 'I’m editing'}</button>`
        : ''}` +
    `<button class="btn" data-act="stop" data-k="${j.id}">${j.kind === NEXT[data.stage] && !j.request ? 'Stop and go back' : 'Stop'}</button></p>` +
    `${talkBox(j, live && !phone.matches && seeing(cut) === 'live' ? null : cut)}</div></div>`;
}

/* what is beside the agent: the last version, or the live edit. Without a version there is only the live edit. */
let choice = { id: '', k: '' };
const seeing = cut => !cut ? 'live' : choice.id === data.id && choice.k ? choice.k : 'video';

function watched(live, cut) {
  if (phone.matches || !live)
    return cut
      ? `<section id="files" data-key="${esc('cut' + cut[0])}"><h2>${cut[1]}</h2>` +
        `<p class="lead">Watch it while the agent works. The new version replaces it here when it is ready.</p>${player(cut[0], data.wide)}</section>`
      : '';
  const now = seeing(cut);
  const pick = (k, text) => `<button data-act="seeing" data-k="${k}" aria-pressed="${now === k}">${text}</button>`;
  const head = `<div class="cuthead"><h2>${now === 'live' ? 'The edit, live' : cut[1]}</h2>${now === 'live' ? ownWindow(live, 'link small') : ''}` +
    `${cut ? `<div class="seg" role="group" aria-label="What to watch">${pick('video', 'Video')}${pick('live', 'Live edit')}</div>` : ''}</div>`;
  return now === 'live'
    ? `<section class="live">${head}<div class="livebox"></div></section>`
    : `<section><div>${head}</div><div id="files" data-key="${esc('cut' + cut[0])}">${player(cut[0], data.wide)}</div></section>`;
}

const WAIT = 'The agent has not made this video’s timeline yet. It opens here as soon as it does.';

/* the same in another window: the only way on a phone */
function ownWindow(live, cls) {
  if (live.url && live.up)
    return `<a class="${cls}" href="${esc(live.url)}" target="_blank" rel="noopener">${phone.matches ? 'Watch the edit' : 'Open in its own window'}</a>`;
  return phone.matches ? `<span class="small dim">${live.url ? 'Studio is starting' : WAIT}</span>` : '';
}

/* Studio lies over its place on the page but is not part of it: the page draws itself again while the agent works,
   and Studio would load again each time */
function placeStudio() {
  const p = $('#studio'), spot = $('#main .livebox');
  p.hidden = !spot;
  if (!spot) return;
  const r = spot.getBoundingClientRect();
  p.style.cssText = `left:${r.left + scrollX}px;top:${r.top + scrollY}px;width:${r.width}px;height:${r.height}px`;
}

function watchPanel() {
  const p = $('#studio'), live = page === 'video' && busy() && data?.studio;
  if (!live || (p.dataset.id && p.dataset.id !== data.id)) {  // the edit is over, or this is another video
    p.innerHTML = '';
    p.dataset.show = p.dataset.id = '';
  }
  placeStudio();
  if (!live || p.hidden) return;
  const src = live.url && live.up ? live.url : '', say = live.url ? 'Studio is starting' : WAIT;
  if (p.dataset.show === (src || say)) return;
  p.dataset.show = src || say;
  p.dataset.id = data.id;
  p.innerHTML = src ? `<iframe src="${esc(src)}" title="Remotion Studio"></iframe>` : `<p class="dim" role="status">${say}</p>`;
}

addEventListener('resize', placeStudio);
new ResizeObserver(placeStudio).observe($('#main'));
document.addEventListener('pointermove', () => pulling && placeStudio());
setInterval(() => $('#studio').hidden || placeStudio(), 300);  // anything above it may have changed its height

function failed() {
  const j = job();
  if (!j || view !== data.stage || busy() || (j.grp && data.compare) || (j.status === 'cancelled' && j.kind === NEXT[data.stage]))
    return '';  // the compare view says why one is missing
  if (j.grp && data.stage === 0 && !data.script_v) {  // neither agent wrote one
    const last = [...new Map(data.jobs.filter(x => x.grp === j.grp).reverse().map(x => [x.agent, x])).values()];
    return last.map(x => `<div class="alert" role="alert"><div><b>${esc(x.agent)}: ${x.status === 'failed' ? 'this did not finish' : 'stopped'}</b>` +
        `<p dir="auto">${esc(x.error)}</p></div><button class="btn" data-act="retry" data-k="${x.id}">Try again</button></div>`)
      .join('');
  }
  if (j.grp && data.script_v) return '';
  return j.status === 'failed' || j.status === 'cancelled'
    ? `<div class="alert" role="alert"><div><b>${KIND[j.kind]}: ${j.status === 'failed' ? 'this did not finish' : 'stopped'}</b><p dir="auto">${esc(j.error)}` +
      `</p></div><button class="btn" data-act="retry" data-k="${j.id}">Try again</button></div>`
    : '';
}

Object.assign(A, {
  seeing: d => {
    choice = { id: data.id, k: d.k };
    draw();
  },
});
