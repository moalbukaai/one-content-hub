// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Brand page (basics, logo, texts, skills, posting accounts) and the editor of one of its texts.
   Gives: row, langSel, colors, basics, docUrl, draft, saveDraft, brandPage, filePage, logoRow. */
const row = (k, l, v, more = '') => `<label class="f"><span>${l}</span><input type="text" id="b-${k}" dir="auto" maxlength="120" value="${esc(v)}">${more}` +
  `</label>`;

const langSel = v => `<label class="f"><span>Language of the videos</span><select id="b-language">` +
  `${LANGS[v] ? '' : `<option value="${esc(v)}" selected>${esc(v)}</option>`}` +
  `${Object.entries(LANGS).map(([k, t]) => `<option value="${k}" ${k === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`;

const colors = c => `<div class="colors">` +
  `${[['background', 'Background'], ['text', 'Text'], ['accent', 'Accent']].map(([k, l]) => `<label>` +
      `<input type="color" data-color="${k}" value="${esc(c[k])}"><span>${l}</span></label>`)
      .join('')}` +
  `</div>`;

const basics = () => ({
  name: $('#b-name').value,
  handle: $('#b-handle').value,
  language: $('#b-language').value,
  dialect: $('#b-dialect').value,
  ...($('#b-youtube') ? { youtube: $('#b-youtube').value, font: $('#b-font').value } : {}),
  colors: Object.fromEntries([...document.querySelectorAll('[data-color]')].map(i => [i.dataset.color, i.value]))
});

const docUrl = p => '#/brand/file/' + encodeURIComponent(p);
let draft = null;  // what was typed in the basics and is not saved yet: it outlives every redraw of the page

/* only the typed fields are sent, so nothing else is turned back to an older value */
async function saveDraft() {
  if (!draft || draft.brand !== B?.id) return;
  await api('PUT', '/api/brand', draft);
  draft = null;
  hub = await api('GET', '/api/hub');
  B = hub.brands.find(b => b.id === B.id) || B;
}

function brandPage() {
  const d = draft?.brand === B.id ? draft : null;
  const b = { ...data.basics, ...d, colors: { ...data.basics.colors, ...d?.colors } };
  return `<div class="top"><h1 dir="auto">${esc(data.basics.name)}</h1></div><div class="body brandp"><div>
  <div class="head"><p class="dim">Everything the agent follows for this brand. Every change to a text can be undone.</p>` +
    `<a class="btn main" href="#/chat">Change it by chat</a></div>
  <section class="sec"><h2>Basics</h2><div class="pair">${row('name', 'Name', b.name)}${row('handle', 'Handle', b.handle)}${langSel(b.language)}` +
    `${row('dialect', 'Dialect or accent (optional)', b.dialect)}</div>` +
    `${row('youtube', 'YouTube channel ID (optional)', b.youtube,
      '<span class="small dim hint">Shows your views on the dashboard, and Autofill stops if another channel is open. It starts with UC: on YouTube, open ' +
        'Settings, then Advanced settings.</span>')}` +
    `${row('font', 'Font for images (optional)', b.font,
      '<span class="small dim hint">The name of a font that is installed on the computer that runs the app. Empty: IBM Plex Sans.</span>')}` +
    `${colors(b.colors)}${logoRow()}<p class="acts2" style="margin-top:18px">` +
    `<button class="btn" data-act="basics">Save basics</button> <span id="saved" class="small dim" role="status">${d ? 'Not saved yet' : ''}</span></p>` +
    `</section>
  <section class="sec"><h2>Guide, style, rules, plan and products</h2><ul>` +
    `${data.docs.map(x => `<li class="acct"><div><a class="rowlink" href="${docUrl(x.path)}">${x.title}</a><p class="small dim">` +
        `${{ 'BRAND.md': 'What it is about, who it is for, voice and look', 'STYLE.md': 'How you tell things. It wins over the agent’s own habits', 'CLAUDE.md': 'Short sentences the agent must always obey',
          'CONTENT_PLAN.md': 'Topics and ideas. Ideas appear in Plan', 'PRODUCTS.md': 'What you sell or offer, with the facts it may use' }[x.path]}` +
        `</p></div><a class="btn" href="${docUrl(x.path)}" aria-label="Edit ${x.title}">Edit</a></li>`)
        .join('')}` +
    `</ul></section>
  <section class="sec"><div class="head"><h2>Skills</h2><button class="btn" data-act="skillform">Add a skill</button></div>` +
    `<p class="lead">A skill is a set of instructions for one kind of work.</p><ul>` +
    `${data.skills.map(s => `<li class="skill"><div class="acct"><div><b>${esc(s.id.replace(/-/g, ' '))}</b><p class="small dim" dir="auto">${esc(s.about)}` +
        `</p></div>` +
        `${s.id === 'content-studio'
            ? '<span class="small dim">Always on</span>'
            : `<button data-act="skill" data-k="${esc(s.id)}" data-on="${s.on ? '' : 1}" role="switch" aria-checked="${s.on}" aria-label="${esc(s.id)}">` +
              `<i class="sw" aria-hidden="true"></i></button>`}` +
        `</div>` +
        `${s.files.length
            ? `<details><summary class="small">View and edit ${s.files.length === 1 ? 'its text' : `its ${s.files.length} parts`}</summary><ul>` +
              `${s.files.map(f => `<li><a class="link" href="${docUrl(f.path)}">${esc(f.title)}</a></li>`).join('')}</ul></details>`
            : ''}` +
        `</li>`)
        .join('')}` +
    `</ul></section>
  <section class="sec"><h2>Posting accounts</h2><p class="lead">Log in once for each platform. Chrome opens on the computer that runs the app, you log in on ` +
    `the platform’s own page, then close that window. Each brand keeps its own logins, and the app never sees your password.</p>` +
    `<p class="lead">The first time you use Autofill, you confirm the account. After that, Autofill stops before filling anything in if another account is ` +
    `open.</p><ul>` +
    `${Object.keys(P)
        .map(k => `<li class="acct">${ico(k)}<div>${P[k][0]}<p class="small dim">` +
            `${b.accounts[k] ? `<bdi>${esc(b.accounts[k].name || b.accounts[k].id)}</bdi>` : 'No account confirmed yet'}</p></div>` +
            `${b.accounts[k] && k !== 'youtube'
                ? `<button class="link small" data-act="forget" data-k="${k}" aria-label="Forget the ${P[k][0]} account">Forget</button>`
                : ''}` +
            `<button class="btn" data-act="login" data-k="${k}" aria-label="Log in to ${P[k][0]}">Log in</button></li>`)
        .join('')}` +
    `</ul></section>
  <section class="sec"><h2>Folder</h2><p class="small dim path"><bdi>${esc(data.folder)}</bdi></p><p class="acts2">` +
    `<button class="btn" data-act="archive">Archive this brand</button></p></section>
  </div><div class="stick" id="bframe">${frame(b.colors, b.name, b.handle)}</div></div>`;
}

function filePage() {
  const who = { you: 'You', 'the chat': 'The chat', 'the start': 'First version', 'a change outside the app': 'Changed outside the app' };
  return `<div class="top"><div><a class="link dim" href="#/brand">Back to brand</a></div><h1>${esc(data.title)}</h1><p class="small dim path">` +
    `${esc(data.path)}</p></div>
  <div class="body"><section><label class="sr" for="doc">Text</label><textarea id="doc" class="doc" dir="auto" spellcheck="false">${esc(data.text)}` +
    `</textarea></section>
  <section class="ask"><h2>Earlier versions</h2><p class="small dim">Going back makes a new version, so nothing is lost.</p><ul>` +
    `${data.history.map((h, i) => `<li><b>Version ${h.v}</b><p>` +
        `${esc(who[h.who] || h.who.replace(/^v/, 'Back to v').replace(/^the original/, 'Back to the original'))}, ${fmt(when(h.created))}</p>` +
        `${i ? `<button class="link small" data-act="oldver" data-k="${h.v}">Go back to this</button>` : ''}</li>`)
        .join('')}` +
    `</ul>${data.original ? '<button class="btn full" data-act="oldver" data-k="original">Back to the original</button>' : ''}</section></div>
  ${bar('<span id="saved" role="status">Used from the next job on.</span>', '<button class="btn main" data-act="savedoc">Save</button>')}`;
}

/* ---------- the logo on the Brand page */
const logoRow = () => `<div class="logo"><p><b>Logo for images (optional)</b></p>` +
  `${data.logo ? `<img src="/api/brand/logo?brand=${B.id}&${data.logo}" alt="Logo">` : ''}<p class="acts2" style="margin:8px 0 0">` +
  `<button class="btn" data-act="logopick">${data.logo ? 'Change logo' : 'Add a logo'}</button>` +
  `${data.logo ? '<button class="link" data-act="logodrop">Remove</button>' : ''}</p><p class="small dim">Without a logo, images show the brand’s name.</p>` +
  `<input type="file" id="lfile" accept=".png,.jpg,.jpeg,.webp" hidden></div>`;

Object.assign(A, {
  basics: async () => {
    await api('PUT', '/api/brand', basics());
    draft = null;
    saving = null;
    await loadHub();
    toast('Saved');
    await go();
  },
  savedoc: async () => {
    await flush();
    toast('Saved');
    await go();
  },
  oldver: async d => {
    await flush();
    await api('POST', '/api/brand/doc/restore', { path: data.path, v: d.k === 'original' ? d.k : +d.k });
    toast('Done. The text before this is still in the list');
    await go();
  },
  skill: async d => {
    await api('POST', '/api/brand/skills', { id: d.k, on: !!d.on });
    await go();
  },
  skillform: () =>
    dlg(`<h2 id="dlgt">Add a skill</h2><div style="margin-top:16px"><label class="f"><span>Name, in English letters</span>` +
        `<input type="text" id="s-name" maxlength="60" placeholder="recipe videos"></label><label class="f"><span>When to use it</span>` +
        `<input type="text" id="s-about" dir="auto" maxlength="500" placeholder="For every video that shows a recipe"></label><label class="f">` +
        `<span>Instructions</span><textarea id="s-text" dir="auto" style="min-height:180px"></textarea></label></div>` +
        `<p class="small dim">Only add skills you trust: the agent follows them.</p><p id="err2" class="small s-failed" role="alert"></p><div class="acts">` +
        `${cancelBtn}<button class="btn main" data-act="addskill">Add skill</button></div>`),
  addskill: async () => {
    try {
      await api('POST', '/api/brand/skills', { name: $('#s-name').value, about: $('#s-about').value, text: $('#s-text').value });
    } catch (e) {
      $('#err2').textContent = e.message;
      return;
    }
    $('#dlg').close();
    toast('Skill added');
    await go();
  },
  archive: () =>
    dlg(`<h2 id="dlgt">Archive this brand?</h2><p>It leaves the list of brands. Its folder and videos stay where they are, and you can bring it back in ` +
        `Settings.</p><div class="acts">${cancelBtn}<button class="btn main" data-act="archive2">Archive</button></div>`),
  archive2: async () => {
    await flush();
    await api('POST', `/api/brands/${B.id}/archive`, {});
    $('#dlg').close();
    B = null;
    await loadHub();
    open(hub.brands.length ? '' : 'new');
  },
  forget: async d => {
    await api('DELETE', '/api/brand/account/' + d.k);
    await loadHub();
    await go();
  },
  login: async d => {
    await api('POST', '/api/login/' + d.k);
    toast(`${P[d.k][0]} is opening in Chrome on your computer. Log in there, then close that window`);
  },
  logopick: () => $('#lfile').click(),
  logodrop: () =>
    dlg(`<h2 id="dlgt">Remove the logo?</h2><p>The file is deleted. Images then show the brand’s name.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="logodrop2">Remove</button></div>`),
  logodrop2: async () => {
    await api('DELETE', '/api/brand/logo');
    $('#dlg').close();
    await go();
  },
});

document.addEventListener('input', e => {
  const t = e.target;
  if (t.id === 'doc') {
    const { path, v } = data;
    saving = () => api('PUT', '/api/brand/doc', { path, v, text: t.value });
    $('#saved').textContent = 'Not saved yet';
  }
  if (page === 'brand' && t.closest('#main') && (t.dataset.color || /^b-/.test(t.id))) {
    if (draft?.brand !== B.id) draft = { brand: B.id, colors: {} };
    if (t.dataset.color) draft.colors[t.dataset.color] = t.value;
    else draft[t.id.slice(2)] = t.value;
    saving = saveDraft;
    $('#saved').textContent = 'Not saved yet';  // saved on leaving the page, like the brand's texts
  }
  if ($('#bframe') && (t.dataset.color || /^b-(name|handle)$/.test(t.id))) {
    const b = basics();
    $('#bframe').innerHTML = frame(b.colors, b.name, b.handle);
  }
});

document.addEventListener('change', async e => {
  const t = e.target;
  try {
    if (t.id === 'lfile' && t.files[0]) {
      await sendPicture('/api/brand/logo', t.files[0]);
      toast('Saved');
      await go();
    }
  } catch (x) {
    toast(x.message);
  }
});
