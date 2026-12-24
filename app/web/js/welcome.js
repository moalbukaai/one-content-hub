// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The welcome screen of the first start: what the app does and which agent to use.
   Gives: TOUR, welcome. */
const TOUR = [['Script', 'Written in your brand’s voice. You edit any line.'], ['Recording', 'Drop your videos or a voice recording.'],
  ['First 30 seconds', 'Check the style before the rest is made.'], ['Full video', 'Rendered, with captions.'],
  ['Caption and covers', 'A text for each platform, three covers.'], ['Publish', 'The upload page is filled in. You press Post.']];

function welcome() {
  return `<div class="hello"><div class="hbar"><p class="wordmark">One Content Hub</p>${uiSel()}${themeBtn()}</div>` +
    `<h1>Make videos for every brand you have, from the first idea to the post.</h1>
  <p class="lead">Describe a brand once. An agent then writes, edits and prepares its videos, and waits for your approval at each step.</p>
  <p class="acts2"><button class="btn main big" data-act="begin1">${hub.brands.length ? 'Continue' : 'Create your first brand'}</button></p>
  <ol class="tour">${TOUR.map(([t, s]) => `<li><h2>${t}</h2><p>${s}</p></li>`).join('')}</ol>
  <div class="hello2"><section><h2>What stays with you</h2><p>Your brands, recordings and finished videos are normal folders on this computer. There is no ` +
    `account and nothing is uploaded to us.</p><p>What you type, and the files the agent reads for a job, go to the AI service you choose.</p></section>
  <section><h2>Choose your agent</h2><p>You need one of them. The app looked for them on this computer, and downloads nothing before you say yes.</p>` +
    `${agentList(data)}</section></div>${engineSettings()}</div>`;
}

Object.assign(A, {
  begin1: async () => {
    if (Object.values(data.agents).some(a => a.ok)) return A.begin2();
    dlg(`<h2 id="dlgt">No agent is ready yet</h2><p>The agent writes and edits. Download one, or sign in to the one you have, before you make a brand.</p>` +
        `<div class="acts"><button class="btn" data-act="begin2">Continue without it</button>` +
        `<button class="btn main" data-act="toagents">Show me the agents</button></div>`);
  },
  begin2: async () => {
    $('#dlg').close();
    await api('PUT', '/api/hub', { welcomed: true });
    hub.welcomed = true;
    open(hub.brands.length ? '' : 'new');
  },
});
