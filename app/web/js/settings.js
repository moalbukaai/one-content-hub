// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Settings page, and the choice and download of the agent (also shown on the welcome screen).
   Gives: watching, watchTools, MAKERS, agentList, settingsPage, pictureSettings. */
/* looks every moment while something downloads, then asks the agents again if they are ready */
let watching = false;

async function watchTools() {
  if (watching) return;
  watching = true;
  try {
    for (;;) {
      await new Promise(r => setTimeout(r, 1500));
      if (!data?.tools) return;
      let t;
      try { t = await api('GET', '/api/tools'); } catch { continue; }
      if (!data?.tools) return;
      if (Object.keys(t).some(k => t[k].getting !== data.tools[k].getting)) {
        watching = false;
        await go();
        return;
      }
    }
  } finally {
    watching = false;
  }
}

const MAKERS = { codex: 'OpenAI', claude: 'Anthropic', opencode: 'Anomaly' };

function agentList(d) {
  const row = ([k, a]) => {
    const t = d.tools[k];
    return `<li class="acct"><input type="radio" name="agent" id="a-${k}" value="${k}" ${d.agent === k ? 'checked' : ''}><label for="a-${k}" style="flex:1">` +
      `${a.name}<br><span class="small ${a.ok ? 'ok' : t.here ? 's-failed' : 'dim'}">` +
      `${t.getting ? 'Downloading. You can go on meanwhile.' : t.here ? esc(a.msg) : 'Not on this computer yet'}</span>` +
      `${t.error ? `<br><span class="small s-failed" role="alert">${esc(t.error)}</span>` : ''}</label>` +
      `${t.getting ? '<progress aria-label="Download"></progress>' : t.here ? '' : `<button class="btn" data-act="toolask" data-k="${k}">Download</button>`}` +
      `</li>`;
  }, sign = Object.entries(d.tools).filter(([k, t]) => t.here && !d.agents[k].ok);
  if (Object.values(d.tools).some(t => t.getting)) watchTools();
  return `<ul id="agentlist" role="radiogroup" aria-label="Agent">${Object.entries(d.agents).map(row).join('')}</ul>
  ${data.agent === 'opencode' && d.agents.opencode.models?.length
      ? `<label class="f" style="margin-top:14px"><span>Model for OpenCode</span><select id="ocmodel"><option value="">OpenCode’s own choice</option>` +
        `${d.agents.opencode.models.map(m => `<option dir="auto" ${m === d.agents.opencode.model ? 'selected' : ''}>${esc(m)}</option>`).join('')}</select>` +
        `<span class="small dim hint">Models marked free may keep what you send. Check their terms first.</span></label>`
      : ''}
  <p class="small dim">Each agent uses its own sign-in on this computer. One Content Hub never sees your password.</p>` +
    `${sign.length
        ? `<p class="small dim">To sign in, run its command in a terminal on this computer:</p><p class="small cmds">` +
          `${sign.map(([, t]) => `<code dir="ltr">${esc(t.command)}</code>`).join('')}</p>`
        : ''}` +
    `<p class="small"><button class="link" data-act="again">Check again</button></p>`;
}

function settingsPage() {
  return `<div class="top"><h1>Settings</h1></div><div class="body wide"><div class="set"><h2>Agent</h2>` +
    `<p class="lead">Writes the scripts, edits the videos, makes captions and covers, for all brands. You can switch at any time.</p>${agentList(data)}
  ${pictureSettings()}
  ${engineSettings()}
  <section class="sec" style="margin-top:32px"><h2>Look and language</h2>${uiSel()}${themeBtn()}</section>
  ${hub.archived.length
        ? `<section class="sec"><h2>Archived brands</h2><ul>` +
          `${hub.archived.map(b => `<li class="acct"><div dir="auto">${esc(b.name)}</div>` +
              `<button class="btn" data-act="unarchive" data-k="${esc(b.id)}">Bring back</button></li>`)
              .join('')}` +
          `</ul></section>`
        : ''}
  <section class="sec"><h2>About</h2><p>One Content Hub is made by Mohamad Albukaai. It is free, for private and business use.</p>` +
    `<p class="acts2" style="margin-top:14px"><a class="btn" href="#/welcome">Show the welcome screen</a></p></section></div></div>`;
}

function pictureSettings() {
  const s = data.pictures;
  return `<section class="sec" style="margin-top:32px"><h2>AI pictures for posts</h2><p class="lead">` +
    `${s.set
        ? 'Pictures are made by your image service. Each one is charged to your account there.'
        : s.codex
        ? 'Pictures are made by Codex with its own sign-in, and count towards your plan’s limits. No key is needed.'
        : 'Install Codex, or add an image service with your own key. Designed images work without either.'}` +
    `</p>
  <details ${s.set ? 'open' : ''}><summary>Use an image service with a key</summary>` +
    `<p class="small dim" style="margin-bottom:12px">For OpenAI, and for services and local programs that work the same way. The key stays in a file on this ` +
    `computer that only your user can read.</p>
  <label class="f"><span>Address</span><input type="text" id="i-base" dir="ltr" value="${esc(s.base)}"></label><label class="f"><span>Model</span>` +
    `<input type="text" id="i-model" dir="ltr" value="${esc(s.model)}"></label><label class="f"><span>Key</span>` +
    `<input type="password" id="i-key" dir="ltr" autocomplete="off" placeholder="${s.set ? 'Saved. Type a new one to replace it' : ''}"></label>
  <p class="acts2"><button class="btn" data-act="picsave">Save</button>${s.set ? '<button class="btn" data-act="picforget">Remove the key</button>' : ''}</p>` +
    `</details></section>`;
}

Object.assign(A, {
  toagents: () => {
    $('#dlg').close();
    $('#agentlist').scrollIntoView({ block: 'center' });
  },
  toolask: d =>
    dlg(`<h2 id="dlgt">Download ${data.agents[d.k].name}?</h2><p>Made by ${MAKERS[d.k]}. It is downloaded from npm, in its official package: <code dir="ltr">` +
        `${data.tools[d.k].package}</code></p><p>It takes about ${data.tools[d.k].size} MB on this computer.</p>` +
        `<p>It has its own prices, limits and terms. You sign in to it yourself afterwards.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="toolget" data-k="${d.k}">Yes, download</button></div>`),
  toolget: async d => {
    $('#dlg').close();
    data.tools = await api('POST', '/api/tools/' + d.k);
    draw();
  },
  unarchive: async d => {
    await api('POST', `/api/brands/${d.k}/restore`, {});
    await loadHub(d.k);
    open('');
  },
  picsave: async () => {
    await api('PUT', '/api/settings', { pictures: { base: $('#i-base').value, model: $('#i-model').value, key: $('#i-key').value } });
    toast('Saved');
    await go();
  },
  picforget: async () => {
    await api('PUT', '/api/settings', { pictures: { base: $('#i-base').value, model: $('#i-model').value, forget: true } });
    toast('Removed');
    await go();
  },
});
