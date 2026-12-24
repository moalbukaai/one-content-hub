// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Posts page: a new image or text post, the chat about it, trends, and the list of posts.
   Gives: IMG, LAY, NEEDS, PLATS, postN, N, fresh, day, CANT, trendList, postTalking, postTalk, tellPost, talkDone, postsPage,
   imageHint, useTrend. */
const IMG = { design: 'Designed image', ai: 'AI picture', own: 'My own image', none: 'No image' };
const LAY = { tip: 'Tip', quote: 'Quote', list: 'List', number: 'Number' };
const NEEDS = ['instagram', 'tiktok'], PLATS = ['facebook', 'linkedin', 'instagram', 'tiktok'];
let postN = 10, N = null;  // N: the new post while it is being written, kept when the page refreshes
const fresh = () => ({ text: '', platforms: [...PLATS], image: 'design', lang: B.language, agent: '', source: null });
const day = s => s ? fday(new Date(s + 'T12:00')) : '';
const CANT = 'AI pictures need Codex on this computer, or an image service with your own key.';

function trendList() {
  const t = data.trends;
  if (t.busy)
    return `<section class="sec"><h2>Trends</h2><div class="working" style="padding:8px 0 16px"><progress aria-label="Looking for trends"></progress>` +
      `<p class="dim">The agent is searching the web and opening the pages it finds. This takes a few minutes. You can leave this page.</p>` +
      `<p style="margin-top:14px"><button class="btn" data-act="trendstop">Stop</button></p></div></section>`;
  if (!t.items.length && !t.error) return '';
  return `<section class="sec"><h2>Trends</h2>${t.error ? `<p class="s-failed" role="alert">${esc(t.error)}</p>` : ''}` +
    `${t.items.length
        ? `<p class="small dim">${t.focus ? `<span>About:</span> <bdi>${esc(t.focus)}</bdi>. ` : ''}<span>Found ${fmt(when(t.at))}` +
          `</span>. <span>Open the source before you post about it.</span></p>
  <ul class="trends">` +
          `${t.items.map((x, i) => `<li><div><h3 dir="auto">${esc(x.title)}</h3><p dir="auto">${esc(x.why)}</p><p class="dim" dir="auto">${esc(x.angle)}</p>` +
              `<p class="small"><a class="link" href="${esc(x.url)}" target="_blank" rel="noopener"><bdi>${esc(x.source || new URL(x.url).hostname)}</bdi>` +
              `</a>` +
              `${x.date ? `<span class="dim">${day(x.date)}</span>` : ''}</p></div><button class="btn" data-act="trend" data-k="${i}">Use this</button></li>`)
              .join('')}` +
          `</ul>`
        : ''}</section>`;
}

/* the conversation about a new post */
let postTalking = false;

function postTalk() {
  const k = data.talk, ms = k.messages, last = ms[ms.length - 1], brief = [...ms].reverse().find(m => m.data.post);
  const chips = k.busy
    ? ''
    : (last?.data.choices || []).map(c => `<button class="btn" dir="auto" data-act="quick" data-k="${esc(c)}">${esc(c)}</button>`).join('');
  return `<section class="chat ptalk" aria-label="Chat"><h2>Talk about the post</h2><div class="msgs" id="msgs" role="log">` +
    `${ms.map(m => m.role === 'error'
        ? `<p class="m s-failed" role="alert">${esc(m.text)} <button class="link" data-act="resend">Try again</button></p>`
        : `<p class="m ${m.role}" dir="auto">${esc(m.text)}</p>`)
        .join('')}
  ${k.busy ? '<div class="m wait"><progress aria-label="Thinking"></progress><button class="link small" data-act="talkstop">Stop</button></div>' : ''}</div>
  ${chips ? `<div class="chips">${chips}</div>` : ''}
  <form class="say" id="sayform"><label class="sr" for="say">Your message</label>` +
    `<textarea id="say" dir="auto" rows="2" maxlength="6000" placeholder="Answer, or say what you want in the post">${esc(say)}</textarea>${speakBtn()}` +
    `<button class="btn main" ${k.busy ? 'disabled' : ''}>Send</button></form>
  <p class="acts2">${brief && !k.busy ? '<button class="btn" data-act="talkwrite">Write the post now</button>' : ''}` +
    `<button class="link small" data-act="talkclear">Start over</button></p></section>`;
}

async function tellPost(text) {
  postTalking = true;
  await api('POST', '/api/posts/talk', { ...N, agent: N.agent || data.agent, text });
  say = '';
  await go();
}

/* the agent has started writing: go to the post */
function talkDone() {
  if (page !== 'posts' || !postTalking || !data?.talk || data.talk.busy || data.talk.messages.length || !data.talk.last) return;
  postTalking = false;
  N = null;
  open('video/' + encodeURIComponent(data.talk.last));
}

function postsPage() {
  N = N || fresh();
  if (data.talk.busy) postTalking = true;
  setTimeout(talkDone);
  const chatting = data.talk.busy || data.talk.messages.length > 0;
  const d = data, langs = LANGS[N.lang] ? LANGS : { [N.lang]: N.lang, ...LANGS };
  return `<div class="top"><h1>Posts</h1></div><div class="body wide" style="padding-top:8px"><div class="posting">
  <p class="lead">For Facebook, LinkedIn, Instagram and TikTok. The agent writes a text for each platform, you check it, then Autofill puts it on the page.</p>
  ${chatting
      ? postTalk()
      : `<label class="f"><span>What is the post about?</span><textarea id="ptext" dir="auto" maxlength="6000" placeholder="Say or write an idea, a topic, ` +
        `or a few notes">${esc(N.text)}</textarea></label>`}
  ${N.source
            ? `<p class="small" style="margin:-8px 0 16px"><span>From</span> <a class="link" href="${esc(N.source.url)}" target="_blank" rel="noopener"><bdi>` +
              `${esc(N.source.name || new URL(N.source.url).hostname)}</bdi></a><button class="link" data-act="nosource">Remove</button></p>`
            : ''}
  <fieldset class="plats"><legend>Platforms</legend>` +
    `${PLATS.map(k => `<label class="chk"><input type="checkbox" data-plat="${k}" ${N.platforms.includes(k) ? 'checked' : ''}>${ico(k)}<span>${P[k][0]}` +
        `</span>` +
        `</label>`)
        .join('')}` +
    `</fieldset>
  <div class="trio"><label class="f"><span>Image</span><select data-new="image">` +
    `${Object.entries(IMG).map(([k, t]) => `<option value="${k}" ${k === N.image ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
  <label class="f"><span>Language of the post</span><select data-new="lang">` +
    `${Object.entries(langs).map(([k, t]) => `<option value="${esc(k)}" ${k === N.lang ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select></label>
  <label class="f"><span>Written by</span><select data-new="agent">` +
    `${Object.entries(WHO).map(([k, t]) => `<option value="${k}" ${k === (N.agent || d.agent) ? 'selected' : ''}>${t}</option>`).join('')}</select></label>` +
    `</div>
  <p class="small dim" id="pimghint" style="margin-top:-6px">${imageHint()}</p>
  <p class="acts2" style="margin:18px 0 8px">` +
    `${chatting ? '' : '<button class="btn main" data-act="talkpost">Talk it through</button><button class="btn" data-act="makepost">Write it now</button>'}` +
    `<button class="btn" data-act="trends" ${d.trends.busy ? 'disabled' : ''}>Find trends</button></p>
  ${chatting ? '' : '<p class="small dim">Talk it through: the agent asks a few short questions, then writes the post. Write it now: it starts at once.</p>'}
  <p class="small dim">No idea yet? Find trends looks for news that fits this brand. Write a topic above to search only for that.</p>
  <div id="trends">${trendList()}</div>
  <section class="sec"><h2>Your posts</h2>` +
    `${d.rows.length
        ? `<ul class="plist">` +
          `${d.rows.map(v => `<li><a href="#/video/${encodeURIComponent(v.id)}">` +
              `${v.image ? `<img loading="lazy" src="${media(v.image)}" alt="">` : '<i aria-hidden="true">T</i>'}<div><h3 dir="auto">${esc(v.title)}</h3>` +
              `<p class="small dim"><b>${ST[v.status]}</b>${v.status === 'posted' ? '' : `<span>${esc(v.next)}</span>`}` +
              `${v.at ? `<span>${fday(when(v.at))}</span>` : ''}${v.platforms.length ? `<span>${v.platforms.map(k => P[k][0]).join(', ')}</span>` : ''}</p>` +
              `</div></a></li>`)
              .join('')}` +
          `</ul><div class="more"><p class="small dim" role="status">Showing ${d.rows.length} of ${d.total}</p>` +
          `${d.total > d.rows.length ? '<button class="btn" data-act="postmore">Show more</button>' : ''}</div>`
        : '<p class="empty">No posts yet.</p>'}` +
    `</section></div></div>`;
}

const imageHint = () => ({
  design: 'Your words in the brand’s colours, font and logo. Made on your computer, free.',
  ai: data.can ? 'A photo or drawing made by AI. It uses your Codex plan, or your image key if you added one in Settings.' : CANT + ' See Settings.',
  own: 'You add it after the texts are written.',
  none: 'Instagram and TikTok need an image, so leave these two out.'
})[N.image];

function useTrend(i) {
  const x = data.trends.items[i];
  N.text = `${x.title}\n${x.why}\n\n${x.angle}`;
  N.source = { name: x.source, url: x.url };
  draw();
  scrollTo(0, 0);
  $('#ptext').focus();
}

Object.assign(A, {
  talkpost: async () => {
    if (!N.text.trim()) {
      toast('Write an idea or topic first');
      $('#ptext').focus();
      return;
    }
    const t = N.text.trim();
    await tellPost(t);
    N.text = '';
  },
  talkwrite: async () => {
    const r = await api('POST', '/api/posts/talk/write');
    postTalking = false;
    N = null;
    open('video/' + encodeURIComponent(r.id));
  },
  talkstop: async () => {
    await api('POST', '/api/posts/talk/stop');
    await go();
  },
  talkclear: () =>
    dlg(`<h2 id="dlgt">Start the chat over?</h2><p>The messages are removed.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="talkclear2">Start over</button></div>`),
  talkclear2: async () => {
    postTalking = false;
    await api('POST', '/api/posts/talk/clear');
    say = '';
    $('#dlg').close();
    await go();
  },
  makepost: async () => {
    if (!N.text.trim()) {
      toast('Write an idea or topic first');
      $('#ptext').focus();
      return;
    }
    const r = await api('POST', '/api/posts', { ...N, agent: N.agent || data.agent });
    N = null;
    open('video/' + encodeURIComponent(r.id));
  },
  trends: async () => {
    await api('POST', '/api/posts/trends', { text: N.text.trim(), agent: N.agent || data.agent });
    await go();
    $('#trends').scrollIntoView({ block: 'nearest' });
  },
  trendstop: async () => {
    await api('POST', '/api/posts/trends/stop');
    await go();
  },
  trend: d => data.talk.messages.length
    ? dlg(`<h2 id="dlgt">Use this trend?</h2><p>The chat about your current post is removed.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="trend2" data-k="${d.k}">Use this</button></div>`)
    : useTrend(+d.k),
  trend2: async d => {
    postTalking = false;
    await api('POST', '/api/posts/talk/clear');
    data.talk = { ...data.talk, messages: [], busy: false };
    $('#dlg').close();
    useTrend(+d.k);
  },
  nosource: () => {
    N.source = null;
    draw();
  },
  postmore: () => {
    postN += 10;
    return go();
  },
});

document.addEventListener('input', e => {
  const t = e.target;
  if (t.id === 'ptext') N.text = t.value;
});

document.addEventListener('change', e => {
  const t = e.target;
  try {
    if (t.dataset.plat) N.platforms = PLATS.filter(k => k === t.dataset.plat ? t.checked : N.platforms.includes(k));
    if (t.dataset.new) {
      N[t.dataset.new] = t.value;
      if (t.dataset.new === 'image') {
        if (t.value === 'none') {
          N.platforms = N.platforms.filter(k => !NEEDS.includes(k));
          document.querySelectorAll('[data-plat]').forEach(b => { b.checked = N.platforms.includes(b.dataset.plat); });
        }
        $('#pimghint').textContent = imageHint();
      }
    }
  } catch (x) {
    toast(x.message);
  }
});
