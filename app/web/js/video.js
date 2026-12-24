// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The frame of the video page: the steps, the bar at the bottom, asking for a change, approving and going back.
   Gives: job, active, busy, bar, approveBtn, player, KS, ask, fileTools, VIEWS, old, short, NEXT, BACK, canBack, video. */
const job = () => data.jobs[0];
const active = j => ['queued', 'running'].includes(j.status);
const busy = () => data.jobs.some(active);
const bar = (t, b) => `<div class="bar"><p>${t}</p>${b}</div>`;
const approveBtn = t => `<button class="btn main" data-act="approve">${t}</button>`;
const player = (src, wide) => `<div class="play ${wide ? 'wide' : ''}"><video controls playsinline preload="metadata" src="${media(src)}"></video></div>`;
const KS = { post: 'post', 0: 'script', 2: 'preview', 3: 'full', 4: 'package' };

function ask(hint, time) {
  const done = data.jobs.filter(j => j.kind === KS[data.post ? 'post' : view]).slice(0, 6);
  return `<section class="ask"><h2>${data.post ? 'Talk to the agent' : 'Ask for a change'}</h2><ul>` +
    `${done.map(j => `<li>${j.request ? `<p dir="auto">${esc(j.request)}</p>` : ''}<p dir="auto" class="note">` +
        `${esc(j.status === 'failed' ? j.error : j.status === 'cancelled' ? 'Stopped' : j.note || 'Done')}</p></li>`)
        .join('')}` +
    `</ul>
  ${view === data.stage || (view === 0 && reopen === data.id)
        ? `<label><span class="small dim">${hint}</span><textarea id="askt" dir="auto"></textarea></label>` +
          `${time ? '<label class="chk small"><input type="checkbox" id="askat" checked>Attach the current video time</label>' : ''}` +
          `<button class="btn full" data-act="ask">Send to the agent</button>`
        : '<p class="small dim">This step is approved.</p>'}` +
    `</section>`;
}

const fileTools = (src, what) => `<p class="small" style="margin-top:12px"><a class="link" href="${media(src)}" download>Download ${what}</a></p>`;

const VIEWS = [
  () => scriptStep(),
  () => recordingStep(),
  () => previewStep(),
  () => fullStep(),
  () => packageStep(),
  () => publishStep(),
];

const old = () => '<div class="body wide"><div><h2>Nothing to show for this step</h2><p class="lead">There is no file for it in this video’s ' +
  'folder.</p></div></div>';

const short = f => f.split('/').pop();

// the job that runs after approving a step: stopping it leaves you on that step
const NEXT = { 1: 'preview', 2: 'full', 3: 'package' };

const BACK = { 0: ['the script', 'You can edit it and approve it again.'],
  1: ['the recording', 'You can add or remove files, then press Start editing again.'],
  2: ['the first 30 seconds', 'You can ask for changes, then approve again to render a new full video.'],
  3: ['the full video', 'You can ask for changes. Approving again makes new captions and covers.'],
  4: ['captions and covers', 'You can change them and approve them again.'] };

const canBack = () => view < data.stage && !data.idea && !busy() && !(view === 0 && reopen === data.id) &&
  !!({ 0: data.script_v, 1: data.recordings.length, 2: data.preview_v, 3: data.full_v, 4: data.pack_v })[view];

function video() {
  const d = data;
  if (d.post) return postPage();
  return `<header class="top">${menu}<div><a class="link dim" href="#/">Back to dashboard</a></div><h1 dir="auto">${esc(d.title)}</h1><p class="small dim">` +
    `${d.idea ? 'Not started' : `<bdi dir="ltr">${esc(d.id)}</bdi>`}</p><ol class="steps" aria-label="Progress">` +
    `${STEPS.map((s, i) => `<li class="${i < d.stage ? 'done' : i === d.stage ? 'now' : ''}">` +
        `<button data-act="step" data-k="${i}" ${i === view ? 'aria-current="step"' : ''} ${i > d.stage ? 'disabled' : ''}>${s}</button></li>`)
        .join('')}` +
    `</ol></header>` +
    `${failed()}` +
    `${up && up.id === d.id && up.brand === B.id
        ? uploading()
        : busy() && view === d.stage
        ? working()
        : VIEWS[view]() + (canBack() ? bar('This step is approved.', '<button class="btn" data-act="back">Go back to this step</button>') : '')}`;
}

Object.assign(A, {
  step: async d => {
    await flush();
    view = +d.k;
    draw();
  },
  approve: async () => {
    await flush();
    await api('POST', V() + '/approve', { stage: data.stage, v: [data.script_v, 0, data.preview_v, data.full_v, data.pack_v, 0][data.stage] });
    data = null;
    scrollTo(0, 0);
    await go();
  },
  ask: async () => {
    const t = $('#askt').value.trim();
    if (!t) {
      toast('Write the change you want first');
      $('#askt').focus();
      return;
    }
    await flush();
    if (data.post) {
      await api('POST', V() + '/ask', { text: `(Looking at the ${P[tab][0]} text.) ` + t });
      $('#askt').value = '';
      document.activeElement.blur();
      await go();
      return;
    }
    const v = $('#main video'), at = $('#askat')?.checked && v ? `At ${len(v.currentTime) || '0:00'}: ` : '';
    await api('POST', V() + '/ask', { step: view, text: (view === 4 ? `(Looking at the ${P[tab][0]} text.) ` : '') + at + t });
    $('#askt').value = '';
    document.activeElement.blur();
    await go();
  },
  redo: d => {
    const t = $('#askt');
    t.value = `Make another cover ${d.k}: `;
    t.focus();
  },
  back: () =>
    dlg(`<h2 id="dlgt">Go back to ${BACK[view][0]}?</h2><p>${BACK[view][1]} Everything made after this step is kept, nothing is deleted.</p>` +
        `<div class="acts">${cancelBtn}<button class="btn main" data-act="goback">Go back</button></div>`),
  goback: async () => {
    await flush();
    await api('POST', V() + '/back', { stage: view });
    $('#dlg').close();
    data = null;
    scrollTo(0, 0);
    await go();
  },
  stop: async d => {
    await api('POST', `/api/jobs/${d.k}/cancel`);
    await go();
  },
  hold: async d => {
    await api('POST', `/api/jobs/${d.k}/pause`);
    choice = { id: data.id, k: 'live' };  // to edit, the owner needs the timeline
    await go();
  },
  resume: async d => {
    await api('POST', `/api/jobs/${d.k}/continue`);
    await go();
  },
  retry: async d => {
    await api('POST', `/api/jobs/${d.k}/retry`);
    await go();
  },
  close: () => $('#dlg').close(),
});
