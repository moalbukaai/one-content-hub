// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The dashboard: charts, search, filters and the list of all videos and posts.
   Gives: week0, range, pick, weeks, ytViews, home, LATE, postedOn. */
function week0(i) {
  const s = midnight();
  s.setDate(s.getDate() - (s.getDay() + 6) % 7 + i * 7);
  return s;
}

function range(date) {
  const t = midnight().getTime(), r = { today: [0, 1], next7: [0, 7], next30: [0, 30], last7: [-7, 1], last30: [-30, 1] }[date];
  return r ? [(t + r[0] * DAY) / 1000, (t + r[1] * DAY) / 1000] : null;
}

const pick = (id, l, o) => `<label><span>${l}</span><select data-pick="${id}">` +
  `${o.map(([v, t]) => `<option value="${v}" ${v === F[id] ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`;

function weeks() {
  const w = Array.from({ length: 8 }, (_, i) => {
    const a = week0(i - 5), b = week0(i - 4), n = { posted: 0, scheduled: 0 };
    data.bars.forEach(p => {
      const t = p.at * 1000;
      if ((!F.platform || p.platform === F.platform) && t >= a && t < b) n[p.status]++;
    });
    return { a, ...n };
  });
  const max = Math.max(4, ...w.map(x => x.posted + x.scheduled)), h = n => Math.round(n / max * 150);
  return `<section><h2>Posts per week${F.platform ? ' on ' + P[F.platform][0] : ''}</h2><div class="key"><span><i class="f-posted"></i>Posted</span><span>` +
    `<i class="f-scheduled"></i>Scheduled</span></div><div class="cols">${w.map(x => {
      const t = x.posted + x.scheduled;
      return `<button class="col" data-act="week" data-k="${+x.a}" aria-pressed="${F.week === +x.a}" ${t ? '' : 'disabled'} aria-label="Week of ` +
        `${fday(x.a)}: ${x.posted} posted, ${x.scheduled} scheduled. Show these videos"><span class="tip"><span>Week of ${fday(x.a)}</span><span>` +
        `${x.posted} posted</span><span>${x.scheduled} scheduled</span><span>Click to see them</span></span>` +
        `${t ? `<b>${t}</b>` : ''}${x.scheduled ? `<i class="f-scheduled cap" style="height:${h(x.scheduled)}px"></i>` : ''}` +
        `${x.posted ? `<i class="f-posted ${x.scheduled ? '' : 'cap'}" style="height:${h(x.posted)}px"></i>` : ''}</button>`;
    }).join('')}</div><div class="wk" aria-hidden="true">` +
    `${w.map((x, i) => `<span class="${i === 5 ? 'now' : ''}">${i === 5 ? phone.matches ? 'Now' : 'This week' : fday(x.a)}</span>`).join('')}</div></section>`;
}

function ytViews() {
  const max = Math.max(1, ...data.yt.map(y => y.views));
  return `<section><h2>Views on the latest YouTube videos</h2>` +
    `${data.yt.length
        ? `<div class="key">Updated ${fmt(when(data.yt_synced))}</div><div class="bars yt">${data.yt.map(y => {
          const inner = `<span class="t" dir="auto">${esc(y.title)}</span><span class="track"><i style="width:${y.views / max * 100}%"></i></span>` +
            `<span class="v">${y.views.toLocaleString(LOC)}</span>`;
          return y.video
            ? `<a href="#/video/${encodeURIComponent(y.video)}">${inner}</a>`
            : `<a href="${esc(y.url)}" target="_blank" rel="noopener">${inner}</a>`;
        }).join('')}</div>`
        : `<p class="empty">${B.youtube ? 'No YouTube numbers yet.' : 'Add your YouTube channel ID on the Brand page to see views here.'}</p>`}` +
    `</section>`;
}

function home() {
  const d = data,
    total = Object.values(d.counts).reduce((a, b) => a + b, 0),
    date = F.mode === 'cal' ? '' : F.date,
    on = F.q || F.platform || date || F.shape || F.week;
  const tabs = ['', ...Object.keys(ST)]
    .map(s => `<button data-act="status" data-k="${s}" aria-selected="${F.status === s}" aria-pressed="${F.status === s}">` +
        `${s ? ST[s] : 'All'} (${s ? d.counts[s] || 0 : total})</button>`)
    .join('');
  const cards = `<ul class="cards">` +
    `${d.rows.map(v => `<li><a href="#/video/${encodeURIComponent(v.id)}"><h3 dir="auto">${esc(v.title)}</h3>` +
        `${v.found
            ? `<p class="small dim">In the ${v.found.in}: <bdi>${esc(v.found.text)}</bdi></p>`
            : v.status === 'posted' ? '' : `<p class="small dim">${esc(v.next)}</p>`}` +
        `<p class="meta"><b>${ST[v.status]}</b>${v.late ? LATE : ''}${v.at ? `<span>${fday(when(v.at))}</span>` : ''}` +
        `${v.platforms.length ? `<span>${postedOn(v.platforms)}</span>` : ''}</p></a></li>`)
        .join('')}` +
    `</ul>`;
  const list = d.rows.length
    ? `${phone.matches
        ? cards
        : `<div class="scroll"><table><thead><tr><th scope="col">Title</th><th scope="col">Posted on</th><th scope="col">Status</th><th scope="col">Date</th>` +
          `</tr></thead><tbody>` +
          `${d.rows.map(v => `<tr><td><a class="vt" href="#/video/${encodeURIComponent(v.id)}"><span dir="auto">${esc(v.title)}</span>` +
              `<span class="small dim">` +
              `${v.found ? `In the ${v.found.in}: <bdi>${esc(v.found.text)}</bdi>` : v.status === 'posted' ? '' : esc(v.next)}</span></a></td><td>` +
              `${postedOn(v.platforms)}</td><td>${ST[v.status]}${v.late ? `<br>${LATE}` : ''}</td><td>${v.at ? fday(when(v.at)) : 'No date'}</td></tr>`)
              .join('')}` +
          `</tbody></table></div>`}` +
      `<div class="more"><p class="small dim" role="status">Showing ${d.rows.length} of ${d.total}</p>` +
      `${d.total > d.rows.length ? '<button class="btn" data-act="more" data-k="5">Show more</button>' : ''}` +
      `${F.n > 5 && d.rows.length > 5 ? '<button class="btn" data-act="more" data-k="-5">Show fewer</button>' : ''}</div>`
    : `<p class="empty">` +
      `${on || F.status ? 'Nothing matches. Change the search or filters to see more.' : 'Nothing here yet. Use New video, or write a post.'}</p>`;
  const charts = `<div class="charts">${weeks()}${ytViews()}</div>`;
  const picks = `${pick('platform', 'Platform', [['', 'All platforms'], ...Object.keys(P).map(k => [k, P[k][0]])])}` +
    `${F.mode === 'cal'
        ? ''
        : pick('date', 'Date',
          [['', 'Any date'], ['today', 'Today'], ['next7', 'Next 7 days'], ['next30', 'Next 30 days'], ['last7', 'Last 7 days'], ['last30', 'Last 30 days'],
            ['none', 'No date']])}` +
    `${pick('shape', 'Type', [['', 'Videos and posts'], ['vertical', 'Vertical videos'], ['wide', 'Wide videos'], ['post', 'Image and text posts']])}`;
  const search = `<label class="q"><span>Search</span><input type="search" id="q" dir="auto" placeholder="Any word in a title, script or caption" ` +
    `value="${esc(F.q)}"></label>`;
  const showing = on
    ? `<div class="showing"><p role="status">${total} ${total === 1 ? 'result' : 'results'}${F.week ? ' in the week of ' + fday(new Date(F.week)) : ''}` +
      `${F.platform ? ' posted or scheduled on ' + P[F.platform][0] : ''}</p><button class="link" data-act="clear">Clear filters</button></div>`
    : '';
  const seg = `<div class="seg" role="group" aria-label="View"><button data-act="mode" data-k="list" aria-pressed="${F.mode === 'list'}">List</button>` +
    `<button data-act="mode" data-k="cal" aria-pressed="${F.mode === 'cal'}">Calendar</button></div>`;
  if (phone.matches) {
    const n = [F.platform, date, F.shape].filter(Boolean).length;
    return `<div class="top">${switcher()}<h1>Dashboard</h1></div><div class="body wide"><div>${thanks(d.counts)}<div class="filters" id="filters">${search}` +
      `</div>
    <div class="row2">${pick('status', 'Status', [['', `All (${total})`], ...Object.keys(ST).map(s => [s, `${ST[s]} (${d.counts[s] || 0})`])])}` +
      `<button class="btn" data-act="filters" data-k="" aria-expanded="${!!F.open}">Filters${n ? ` (${n})` : ''}</button></div>
    ${F.open ? `<div class="filters panel">${picks}</div>` : ''}${showing}<div class="row3">${seg}</div>${F.mode === 'cal' ? calendar() : list}${charts}` +
      `</div></div>`;
  }
  return `<div class="top"><h1>Dashboard</h1></div><div class="body wide" style="padding-top:0"><div>${thanks(d.counts)}${charts}
  <div class="filters" id="filters">${search}${picks}</div>${showing}
  <div class="tools"><div class="tabs" role="group" aria-label="Status">${tabs}</div>${seg}</div>
  ${F.mode === 'cal' ? calendar() : list}</div></div>`;
}

const LATE = '<span class="small s-failed">Time has passed</span>';

function postedOn(ks) {
  const names = ks.map(k => P[k][0]).join(', ');
  if (!ks.length) return '<span class="dim">Not yet</span>';
  return ks.length < 3 ? names : `<span title="${names}">${ks.length} of ${Object.keys(P).length} platforms</span>`;
}

Object.assign(A, {
  status: async d => {
    F.status = d.k;
    F.n = 5;
    await go();
    refocus(d);
  },
  mode: async d => {
    F.mode = d.k;
    await go();
    refocus(d);
  },
  mon: async d => {
    F.mon += +d.k;
    await go();
    refocus(d);
  },
  more: async d => {
    F.n = Math.max(5, (+d.k > 0 ? F.n : Math.min(F.n, Math.ceil(data.total / 5) * 5)) + +d.k);
    await go();
    refocus(d);
  },
  week: async d => {
    F.week = F.week === +d.k ? 0 : +d.k;
    F.date = F.status = '';
    F.n = 5;
    if (F.week) {
      const a = new Date(F.week), n = new Date();
      F.mon = (a.getFullYear() - n.getFullYear()) * 12 + a.getMonth() - n.getMonth();
    }
    await go();
    refocus(d);
    if (F.week) $('#filters').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
  },
  filters: d => {
    F.open = !F.open;
    draw();
    refocus(d);
  },
  clear: async () => {
    F = { ...F0, mode: F.mode };
    await go();
    $('#q').focus({ preventScroll: true });
  },
});
