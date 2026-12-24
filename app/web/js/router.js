// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Which page is open: its address, loading its data, drawing it, and keeping it fresh. Starts the app.
   Gives: load, go, typing, beat, calm, route, open, lastSeen, draw. */
async function load() {
  if (page === 'home') {
    const date = F.mode === 'cal' ? '' : F.date;  // the calendar shows its own month
    const q = new URLSearchParams({
      q: F.q,
      platform: F.platform,
      shape: F.shape,
      date,
      status: F.status,
      limit: F.n,
      since: week0(-5) / 1000,
      until: week0(3) / 1000
    });
    const r = range(date);
    if (r) {
      q.set('lo', r[0]);
      q.set('hi', r[1]);
    }
    if (F.week) {
      const e = new Date(F.week);
      e.setDate(e.getDate() + 7);
      q.set('plo', F.week / 1000);
      q.set('phi', e / 1000);
    }
    const jobs = [api('GET', '/api/home?' + q)];
    if (F.mode === 'cal') {
      const c = monthRange();
      jobs.push(api('GET',
        '/api/calendar?' + new URLSearchParams({ since: c.s / 1000, until: c.e / 1000, q: F.q, platform: F.platform, shape: F.shape, status: F.status })));
    }
    const [home, cal] = await Promise.all(jobs);
    return { ...home, cal };
  }
  if (page === 'plan') return api('GET', '/api/plan?limit=' + planN);
  if (page === 'settings' || page === 'welcome') {
    api('GET', '/api/speech').then(s => {
      engine = s;
      redrawEngine();
      if (s.state === 'getting') watchEngine();
    }).catch(() => {});
    return api('GET', '/api/settings');
  }
  if (page === 'posts') return api('GET', '/api/posts?limit=' + postN);
  if (page === 'brand') return api('GET', '/api/brand');
  if (page === 'file') return api('GET', '/api/brand/doc?path=' + encodeURIComponent(vid));
  if (page === 'talk') return api('GET', '/api/chat?target=' + encodeURIComponent(vid));
  return api('GET', '/api/videos/' + encodeURIComponent(vid));
}

async function go(quiet) {
  const t = ++token;
  try {
    const d = await load();
    if (t !== token) return;
    offline = false;
    if (quiet && JSON.stringify(d) === JSON.stringify(data)) return;
    const moved = page === 'video' && data && data.id === d.id && data.stage !== d.stage && view === data.stage;
    if (page === 'video' && (!data || data.id !== d.id || moved)) view = d.stage;
    if (quiet && typing()) return;
    data = d;
    draw();
  } catch (e) {
    if (t !== token) return;
    if (quiet) {
      if (!offline) toast(e.message);
      offline = true;
      return;
    }
    data = null;
    side();
    $('#main').innerHTML = `<div class="top">${menu}<h1>Could not open this page</h1></div><div class="body wide"><div><p class="lead">${esc(e.message)}</p>` +
      `<button class="btn" data-act="again">Try again</button></div></div>`;
  }
}

const typing = () => {
  const a = document.activeElement;
  if (a?.id === 'say') return false;
  return !!up || $('#dlg').open || !!a && a.closest('#main') && (/^(TEXTAREA|INPUT|SELECT)$/.test(a.tagName) || a.isContentEditable);
};

let beat = 0;

/* a new version of the app: reload by itself, but never in the middle of something */
const calm = () => !D && !say && !typing() && !saving && !up && $('#studio').hidden && !$('#prompter').open &&
  ![...document.querySelectorAll('video')].some(v => !v.paused) && !document.querySelector('#main textarea:focus');

setInterval(() => { if (outdated && calm()) location.reload(); }, 1500);

setInterval(() => {
  const fast = (page === 'video' && data?.posting?.active) || (page === 'talk' && data?.busy) || (page === 'posts' && data?.talk?.busy) || data?.post?.making;
  if (++beat % (fast ? 1 : 3) === 0 && !document.hidden && !['settings', 'welcome', 'brand', 'file'].includes(page) && data && !saving) go(true);
}, 1400);

async function route() {
  const h = decodeURIComponent(location.hash.slice(2));
  if (!hub) {
    try {
      await loadHub();
    } catch (e) {
      page = 'home';
      $('#main').innerHTML = `<div class="top"><h1>Could not open One Content Hub</h1></div><div class="body wide"><div><p class="lead">${esc(e.message)}</p>` +
        `<button class="btn" data-act="again">Try again</button></div></div>`;
      return;
    }
  }
  if (!hub.welcomed && h !== 'welcome') {
    location.replace('#/welcome');
    return;
  }
  if (!B && !['welcome', 'new', 'settings'].includes(h)) {
    location.replace('#/new');
    return;
  }
  const np = h.startsWith('video/')
    ? 'video'
    : h.startsWith('brand/file/') ? 'file' : h === 'new' || h === 'chat' ? 'talk' : ['plan', 'posts', 'settings', 'brand', 'welcome'].includes(h) ? h : 'home';
  page = np;
  vid = np === 'video' ? h.slice(6) : np === 'file' ? h.slice(11) : h === 'chat' ? B.id : '';
  data = null;
  piece = 0;
  tab = 'youtube';
  field = 'title';
  document.body.classList.toggle('bare', np === 'welcome');
  side();
  $('#main').innerHTML = '<p class="empty" style="padding:36px" role="status">Loading</p>';
  scrollTo(0, 0);
  await go();
}

const open = h => {
  if (location.hash === '#/' + h) route();
  else location.hash = '#/' + h;
};

let lastSeen = '';

function draw() {
  side();
  if (!data || !hub) return;
  const old = $('#files'), was = old?.querySelector('video'), on = was && !was.paused;
  const mine = document.activeElement?.id === 'say' ? $('#say').selectionStart : -1, seen = page === 'talk' ? data.messages.length + '|' + data.busy : '';
  $('#main').innerHTML = { home, plan, posts: postsPage, settings: settingsPage, video, welcome, brand: brandPage, file: filePage, talk }[page]() + footer();
  if (page === 'posts' && $('#say')) {
    if (mine >= 0) {
      $('#say').focus({ preventScroll: true });
      $('#say').setSelectionRange(mine, mine);
    }
    $('#msgs').scrollTop = 1e6;
  }
  if (page === 'talk') {
    if (mine >= 0) {
      $('#say').focus({ preventScroll: true });
      $('#say').setSelectionRange(mine, mine);
    }
    if (seen !== lastSeen) $('#msgs').scrollTop = 1e6;
    lastSeen = seen;
  }
  const now = $('#files');
  if (old && now && old.dataset.key === now.dataset.key) {  // switching platform keeps the chosen video and its position
    now.replaceWith(old);
    if (on) was.play().catch(() => {});
  }
  matchVideo();
  watchPanel();
}

Object.assign(A, {
  again: () => route(),
});

addEventListener('hashchange', async () => {
  try {
    await flush();
  } catch (x) {
    toast(x.message);
    saving = null;
  }
  route();
});

// only when every script of the page is there: the pages use parts from now.js, recorder.js and dictate.js, which load after this one
Promise.all([loadWords(), new Promise(r => document.readyState === 'complete' ? r() : addEventListener('DOMContentLoaded', r))]).then(route);
