// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Autofill: filling in a platform's own page in Chrome, and what that run shows.
   Gives: autofill. */
function autofill(n, c, pc) {
  if (!c || (!data.post && !data.files.videos.length)) return '';
  const s = data.posting, mine = s && s.platform === tab && s.piece === pc.name;
  const doing = {
    opening: 'Opening Chrome on your computer',
    filling: `Filling in ${n}`,
    waiting: 'Open the Chrome window on your computer',
    paused: 'Paused',
    stopping: 'Stopping',
    cancelled: 'Stopped by you',
    review: 'Ready for you to check',
    posted: 'Posted and recorded',
    unsure: 'Did it post?',
    scheduled: 'Scheduled',
    login: 'Log in first',
    account: 'Check the account',
    stopped: 'Stopped: needs your attention'
  };
  const can = s && s.active && s.status !== 'stopping';
  const own = data.accounts[tab], ac = mine && s.status === 'account' && s.account;
  const question = ac
    ? `${ac.found
        ? `<p><span>Chrome is logged in as</span> <b><bdi>${esc(ac.found)}</bdi></b></p>` +
          `<p>Is this the right account for this brand? If you say yes, the app remembers it and stops if another account is open.</p>`
        : `<p>The page does not show which account is open. Look at the Chrome window on your computer.</p>` +
          `${ac.saved ? `<p><span>It should be</span> <b><bdi>${esc(ac.saved)}</bdi></b></p>` : ''}`}` +
      `<p>Nothing has been filled in yet.</p>`
    : '';
  return `<section class="auto"><p class="small" style="margin-bottom:10px">` +
    `${own
        ? `<span>Account for this brand:</span> <b><bdi>${esc(own.name || own.id)}</bdi></b>`
        : 'No account is saved here yet. You confirm it the first time you use Autofill.'}` +
    `</p><button class="btn main" data-act="fill" ${s && s.active ? 'disabled' : ''}>Autofill on ${n}</button><p class="small dim">` +
    `${data.post
        ? `Opens ${n} in Chrome on your computer and fills in this post. It never presses Post: you check it, then post.`
        : `Opens ${n} in Chrome on your computer with the video on this page and these texts. It never presses Post: you check it, then post.`}` +
    `</p>
  ${mine
        ? `<div class="autobox"><h3 role="status">${doing[s.status]}</h3>${question}${s.error ? `<p class="s-failed">${esc(s.error)}</p>` : ''}` +
          `<p class="small dim">` +
          `${esc(s.file || 'Text only')}${can && s.status !== 'paused' && !ac ? '. It stops by itself after 5 minutes if it gets stuck.' : ''}</p>` +
          `${can
              ? `<p class="acts2" style="margin:12px 0 0">` +
                `${s.status === 'paused'
                    ? '<button class="btn main" data-act="ctl" data-k="continue">Continue</button>'
                    : ac
                    ? `<button class="btn main" data-act="ctl" data-k="account">${ac.found ? 'Yes, use this account' : 'It is right, go on'}</button>`
                    : '<button class="btn" data-act="ctl" data-k="pause">Pause</button>'}` +
                `<button class="btn" data-act="ctl" data-k="stop">Stop</button></p>`
              : ''}` +
          `<ul>` +
          `${s.steps.map(x => `<li><b class="${x.ok === false ? 's-failed' : x.ok ? 'ok' : 'dim'}">${x.ok === false ? 'By hand' : x.ok ? 'Done' : 'Working'}` +
              `</b><span>${esc(x.name)}${x.note ? `<br><span class="small dim">${esc(x.note)}</span>` : ''}</span></li>`)
              .join('')}` +
          `</ul>` +
          `${s.next ? `<p>${esc(s.next)}</p>` : ''}` +
          `${s.status === 'review'
              ? '<p class="small dim" style="margin-top:6px">After you press Post, it is recorded here by itself. Keep that Chrome window open until then.</p>'
              : ''}` +
          `${s.shot
              ? `<a href="/api/post/picture?brand=${B.id}&${s.shot}" target="_blank" rel="noopener">` +
                `<img src="/api/post/picture?brand=${B.id}&${s.shot}" alt="What the ${n} page looks like on your computer"></a>`
              : ''}` +
          `${s.active
              ? ''
              : `<p class="acts2" style="margin:14px 0 0">` +
                `${['review', 'unsure', 'scheduled'].includes(s.status)
                    ? `<button class="btn" data-act="mark" data-k="${tab}" data-p="${esc(pc.name)}">Record by hand</button>`
                    : ''}` +
                `${['posted', 'scheduled'].includes(s.status) ? '' : '<button class="btn" data-act="fill">Try again</button>'}` +
                `<button class="btn" data-act="closefill">Close Chrome</button></p>`}` +
          `</div>`
        : s && s.active
        ? `<p class="acts2" style="margin:14px 0 0;align-items:center"><span>Busy filling in ${P[s.platform][0]}.</span>` +
          `<button class="btn" data-act="ctl" data-k="stop">Stop it</button></p>`
        : ''}` +
    `</section>`;
}

Object.assign(A, {
  fill: async () => {
    await flush();
    const pc = data.pieces[piece], file = $('#vfile')?.value || '';
    await api('POST', V() + '/fill', { piece: pc.name, platform: tab, file, covers: places(pc.name) });
    document.activeElement?.blur();
    await go();
  },
  ctl: async d => {
    await flush();
    await api('POST', '/api/post/' + d.k);
    await go();
  },
  closefill: async () => {
    await api('POST', '/api/post/close');
    await go();
  },
});
