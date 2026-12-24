// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Clicks, typing and choices on the pages: each data-act runs its entry of A, and edits are saved as they are made.
   Gives: qt. */
document.addEventListener('click', async e => {
  const here = e.target.closest('#side a.nav[aria-current]') || (page === 'home' && e.target.closest('#side .brand a'));
  if (here) {  // tapping the page you are on: back to the top with fresh data
    e.preventDefault();
    if (page === 'home') F = { ...F0 };
    try {
      await flush();
    } catch (x) {
      toast(x.message);
      return;
    }
    route();
    return;
  }
  const b = e.target.closest('[data-act]');
  if (!b || b.getAttribute('aria-busy')) return;
  const act = b.dataset.act === 'mark' && b.dataset.p ? A.record : A[b.dataset.act];
  b.setAttribute('aria-busy', 'true');
  try { await act({ ...b.dataset }, b); } catch (x) { toast(x.message); } finally { b.removeAttribute('aria-busy'); }
});

document.addEventListener('mousedown', e => { if (e.target.closest('.pop')) e.preventDefault(); });
let qt;

document.addEventListener('input', e => {
  const t = e.target;
  if (t.id === 'fi') document.querySelectorAll('#ideas li').forEach(l => { l.hidden = !l.textContent.toLowerCase().includes(t.value.trim().toLowerCase()); });
  if (t.id === 'q') {
    F.q = t.value;
    F.n = 5;
    clearTimeout(qt);
    qt = setTimeout(async () => {
      await go();
      const n = $('#q');
      if (n) {
        n.focus({ preventScroll: true });
        n.setSelectionRange(n.value.length, n.value.length);
      }
    }, 250);
  }
  if (t.matches('.ln p')) {
    faces();
    saveScript();
  }
  if (t.id === 'enote') {
    const id = V(), note = data.edit_note = t.value;
    later(() => api('PATCH', id, { edit_note: note }));
  }
  if (t.dataset.c) {
    const c = copyNow(), id = V(), body = { piece: data.pieces[piece].name, platform: tab, data: c };
    c[t.dataset.c] = t.value;
    if ($('#left')) $('#left').innerHTML = left(c);
    later(() => api('PUT', id + '/copy', body));
  }
});

document.addEventListener('change', async e => {
  const t = e.target;
  try {
    if (t.id === 'file' && t.files[0]) send(t.files);
    if (t.dataset.rec) {
      await api('PATCH', V() + '/recording', { file: t.dataset.rec, label: t.value });
      await go();
    }
    if (t.dataset.pick) {
      F[t.dataset.pick] = t.value;
      if (t.dataset.pick === 'date') F.week = 0;
      F.n = 5;
      const k = t.dataset.pick;
      await go();
      $(`[data-pick=${k}]`)?.focus({ preventScroll: true });
    }
    if (t.dataset.due) {
      await api('PATCH', '/api/videos/' + encodeURIComponent(t.dataset.due), { due: t.value ? new Date(t.value + 'T20:00') / 1000 : null });
      toast('Date saved');
      t.blur();
      go();
    }
    if (t.id === 'uisel') {
      await flush();
      localStorage.setItem('ui', t.value);
      location.reload();
    }
    if (t.id === 'ocmodel') {
      await api('PUT', '/api/settings', { opencode_model: t.value });
      data.agents.opencode.model = t.value;
      toast('Saved');
    }
    if (t.name === 'agent') {
      await api('PUT', '/api/settings', { agent: t.value });
      data.agent = t.value;
      draw();
      $('#a-' + t.value)?.focus({ preventScroll: true });
      toast(`${data.agents[t.value].name} will do the next work`);
    }
    if (t.id === 'piece') {
      await flush();
      piece = +t.value;
      draw();
      $('#piece').focus();
    }
    if (t.id === 'vfile' && t.value) {
      chosen[data.id] = t.value;
      matchVideo();
    }
  } catch (x) {
    toast(x.message);
  }
});

addEventListener('beforeunload', e => { if (up || saving) e.preventDefault(); });
