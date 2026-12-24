// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The calendar of the dashboard: a month of planned, scheduled and posted videos.
   Gives: monthRange, calendar. */
function monthRange() {
  const n = new Date(), m = new Date(n.getFullYear(), n.getMonth() + F.mon, 1), s = new Date(m);
  s.setDate(1 - (m.getDay() + 6) % 7);
  const weeks = Math.ceil(((m.getDay() + 6) % 7 + new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate()) / 7);
  const e = new Date(s);
  e.setDate(s.getDate() + weeks * 7);
  return { m, s, e, weeks };
}

function calendar() {
  const { m, s, weeks: n } = monthRange(), today = new Date().toDateString(), by = {};
  (data.cal || []).forEach(e => {
    const k = when(e.at).toDateString();
    (by[k] = by[k] || []).push(e);
  });
  const say = e => e.s === 'planned'
    ? 'Planned'
    : `${e.s === 'posted' ? 'Posted' : 'Scheduled'} ${ftime(when(e.at))}, ` +
      `${e.platforms.length === 1 ? P[e.platforms[0]][0] : e.platforms.length + ' platforms'}`;
  const head = `<div class="month"><button class="btn" data-act="mon" data-k="-1">Previous</button>` +
    `<button class="btn" data-act="mon" data-k="1">Next</button><h2>${m.toLocaleDateString(LOC, { month: 'long', year: 'numeric' })}</h2></div>`;
  if (phone.matches) {
    const ev = (data.cal || []).filter(e => when(e.at).getMonth() === m.getMonth()).sort((a, b) => a.at - b.at),
      days = [...new Set(ev.map(e => when(e.at).toDateString()))];
    return head + (days.length
        ? `<ol class="agenda">` +
          `${days.map(k => `<li><h3>${new Date(k).toLocaleDateString(LOC, { weekday: 'short', day: 'numeric', month: 'short' })}` +
              `${k === today ? ', today' : ''}</h3>` +
              `${by[k].sort((a, b) => a.at - b.at)
                  .map(e => `<a class="ev ${e.s}" href="#/video/${encodeURIComponent(e.id)}"><span dir="auto">${esc(e.title)}</span>` +
                      `<span class="s-${e.s === 'planned' ? 'none' : e.s}">${say(e)}</span></a>`)
                  .join('')}` +
              `</li>`)
              .join('')}` +
          `</ol>`
        : '<p class="empty">Nothing this month.</p>');
  }
  return `<div class="month"><button class="btn" data-act="mon" data-k="-1">Previous</button><button class="btn" data-act="mon" data-k="1">Next</button><h2>` +
    `${m.toLocaleDateString(LOC, { month: 'long', year: 'numeric' })}</h2></div><div class="scroll"><div class="cal">` +
    `${['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(d => `<div class="wd">${d}</div>`).join('')}${Array.from({ length: n * 7 }, (_, i) => {
      const d = new Date(s);
      d.setDate(s.getDate() + i);
      return `<div class="day ${d.getMonth() !== m.getMonth() ? 'out' : ''} ${d.toDateString() === today ? 'today' : ''}"><span class="num">${d.getDate()}` +
        `</span>` +
        `${(by[d.toDateString()] || []).sort((a, b) => a.at - b.at)
            .map(e => `<a class="ev ${e.s}" href="#/video/${encodeURIComponent(e.id)}"><span dir="auto">${esc(e.title)}</span>` +
                `<span class="s-${e.s === 'planned' ? 'none' : e.s}">` +
                `${e.s === 'planned'
                    ? 'Planned'
                    : `${e.s === 'posted' ? 'Posted' : 'Scheduled'} ${ftime(when(e.at))}, ` +
                      `${e.platforms.length === 1 ? P[e.platforms[0]][0] : e.platforms.length + ' platforms'}`}` +
                `</span></a>`)
            .join('')}` +
        `</div>`;
    }).join('')}</div></div>`;
}
