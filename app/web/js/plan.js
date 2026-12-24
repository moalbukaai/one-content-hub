// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Plan page: ideas in date order.
   Gives: plan. */
function plan() {
  return `<div class="top">${menu}<h1>Plan</h1></div><div class="body wide" style="padding-top:8px"><div style="max-width:900px"><div class="head">` +
    `<p class="dim">Ideas from this brand’s content plan and your own, in date order.</p><button class="btn" data-act="idea">Add an idea</button></div>
  ${data.rows.length
        ? `<ul class="plan">` +
          `${data.rows.map(v => `<li><input type="date" data-due="${esc(v.id)}" value="${v.due ? local(when(v.due)).slice(0, 10) : ''}" aria-label="Date for ` +
              `${esc(v.title)}"><div><h3 dir="auto"><a href="#/video/${encodeURIComponent(v.id)}">${esc(v.title)}</a></h3>` +
              `<p class="small dim clip" dir="auto">${esc(v.note) || (v.wide ? 'Wide video' : 'Vertical video')}</p></div>` +
              `<button class="btn" data-act="write" data-id="${esc(v.id)}" aria-label="Write the script for ${esc(v.title)}">Write script</button>` +
              `<button class="link" data-act="drop" data-id="${esc(v.id)}" aria-label="Remove ${esc(v.title)}">Remove</button></li>`)
              .join('')}` +
          `</ul><div class="more"><p class="small dim" role="status">Showing ${data.rows.length} of ${data.total}</p>` +
          `${data.total > data.rows.length ? '<button class="btn" data-act="planmore">Show more</button>' : ''}</div>`
        : '<p class="empty">Nothing planned. Add an idea and a date to start.</p>'}` +
    `</div></div>`;
}

Object.assign(A, {
  planmore: () => {
    planN += 10;
    go();
  },
  idea: () => {
    dlg(`<h2 id="dlgt">Add an idea</h2>${topic('Topic')}<label class="f"><span>Date to post</span>` +
        `<input type="date" id="day" value="${local(new Date(Date.now() + 7 * DAY)).slice(0, 10)}"></label>${shapeSel}<label class="f">` +
        `<span>Notes (optional)</span><textarea id="note" dir="auto"></textarea></label><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="addidea">Add to plan</button></div>`);
    $('#topic').focus();
  },
  addidea: async () => {
    const t = need();
    if (!t) return;
    const w = $('#day').value;
    await api('POST', '/api/videos',
      { mode: 'idea', title: t, due: w ? new Date(w + 'T20:00') / 1000 : null, shape: $('#shape').value, note: $('#note').value });
    $('#dlg').close();
    toast('Added to the plan');
    go();
  },
  drop: d =>
    dlg(`<h2 id="dlgt">Remove this idea?</h2><p dir="auto">${esc(data.rows.find(v => v.id === d.id)?.title)}</p>` +
        `<p>It leaves your plan. You cannot bring it back in the app.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="drop2" data-id="${esc(d.id)}">Remove</button></div>`),
  drop2: async d => {
    await api('DELETE', '/api/videos/' + encodeURIComponent(d.id));
    $('#dlg').close();
    toast('Removed from the plan');
    await go();
  },
});
