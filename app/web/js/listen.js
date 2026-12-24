// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Following the speaker's voice in the teleprompter: the microphone, the two ways of listening and the words that come back.
   Gives: heard, listenOwn, openMic, listen, quiet, voiceBtn. */
function heard(e) {
  let live = '';
  for (let i = e.resultIndex; i < e.results.length; i++) {
    const r = e.results[i];
    if (!r.isFinal) {
      live += ' ' + r[0].transcript;
      continue;
    }
    const w = Follow.words(r[0].transcript, R.accent);
    R.base = Follow.follow(R.said, R.base, w.slice(R.skip));
    R.skip = 0;
  }
  const w = Follow.words(live, R.accent), n = w.length;
  $('#prheard').textContent = [...e.results].slice(-3).map(r => r[0].transcript).join(' ').trim().split(/\s+/).slice(-7).join(' ');
  if (R.skip > n) R.skip = n;  // the service changed its mind and dropped words
  const to = n ? Follow.follow(R.said, R.base, w.slice(R.skip)) : R.base;
  R.count = n;
  R.at = to;
  const k = lineAt(to);
  if (k !== R.line) {
    R.line = k;
    show();
  }
  if (to >= R.total) {
    quiet();
    say2('End of the script');
  }
}

/* listening with the downloaded engine: sound goes to the app in small pieces, one request at a time, words come back */
async function listenOwn() {
  const mine = R, mic = R.mic;
  const alive = () => R === mine && mine.mic === mic && mine.on;
  let id = '', bag = [];
  const ear = { abort() { if (id) earPost(id + '/end', '{}').catch(() => {}); } };
  mine.ear = ear;
  try {
    await mic.ctx.audioWorklet.addModule('/js/mic.js');
    if (!alive()) return;
    const node = new AudioWorkletNode(mic.ctx, 'pcm', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' });
    node.port.onmessage = e => { bag.push(e.data); };
    mic.source.connect(node);
    say2('Starting');
    id = (await earPost('listen', JSON.stringify({ lang: B.language }))).id;
    if (!alive()) {
      ear.abort();
      return;
    }
    say2('Listening');
    while (alive()) {
      if (bag.length < 3) {
        await new Promise(r => setTimeout(r, 40));
        continue;
      }
      const now = bag;
      bag = [];
      const r = await earPost(id + '/hear', new Blob(now));
      if (!alive()) return;
      const said = r.done.map(t => ({ 0: { transcript: t }, isFinal: true }));
      if (r.live) said.push({ 0: { transcript: r.live }, isFinal: false });
      if (said.length) heard({ resultIndex: 0, results: said });
    }
  } catch (e) {
    if (alive()) {
      quiet();
      say2(e.name === 'TimeoutError' ? 'The speech engine took too long to answer' : e.message);
    }
  }
}

async function openMic(rate) {
  const mine = R, id = hadP('mic', '');
  let s;
  try {
    s = await navigator.mediaDevices.getUserMedia({ audio: id ? { deviceId: { exact: id } } : true });
  }
  catch (e) {
    if (!id || e.name !== 'OverconstrainedError') throw e;
    s = await navigator.mediaDevices.getUserMedia({ audio: true });  // the chosen one is unplugged
  }
  if (R !== mine || !R.on) {
    s.getTracks().forEach(t => t.stop());
    return false;
  }
  const track = s.getAudioTracks()[0],
    all = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput' && !['default', 'communications'].includes(d.deviceId));
  if (R !== mine || !R.on) {
    track.stop();
    return false;
  }
  const now = track.getSettings().deviceId, used = all.find(d => d.deviceId === now) || all.find(d => track.label.endsWith(d.label));
  $('#prmic').innerHTML = all.map(d => `<option value="${esc(d.deviceId)}" dir="auto" ${d === used ? 'selected' : ''}>${esc(d.label)}</option>`).join('');
  $('#prmicbox').hidden = false;
  const ctx = new AudioContext(rate ? { sampleRate: rate } : {}),
    source = ctx.createMediaStreamSource(s),
    ear = ctx.createAnalyser(),
    wave = new Float32Array(ear.fftSize);
  source.connect(ear);
  let sound = Date.now(), silent = false;
  const tick = setInterval(() => {
    ear.getFloatTimeDomainData(wave);
    const top = wave.reduce((a, x) => Math.max(a, Math.abs(x)), 0);
    $('#prlevel').value = Math.min(1, Math.sqrt(top) * 1.2);
    if (top > .004) {
      sound = Date.now();
      if (silent) {
        silent = false;
        say2('Listening');
      }
    } else if (!silent && Date.now() - sound > 6000) {
      silent = true;
      say2('No sound from this microphone. Choose another one below.');
    }
  }, 100);
  track.onended = () => {
    if (R?.mic?.track === track) {
      quiet();
      say2(ERR['audio-capture']);
    }
  };
  R.mic = { track, ctx, source, silent: () => silent, close: () => {
    clearInterval(tick);
    track.stop();
    ctx.close();
  } };
  return true;
}

function listen() {
  const ear = new Heard(), mine = R;
  let began = 0, got = false;
  Object.assign(ear, { lang: R.accent, continuous: true, interimResults: true });
  ear.onstart = () => {
    began = Date.now();
    if (R === mine && mine.ear === ear && !mine.mic?.silent()) say2('Listening');
  };
  ear.onresult = e => {
    if (R === mine && mine.ear === ear) {
      got = true;
      heard(e);
    }
  };
  ear.onerror = e => {
    if (R === mine && mine.ear === ear && ERR[e.error]) {
      quiet();
      say2(ERR[e.error]);
    }
  };
  ear.onend = () => {  // the service stops after a silence or about a minute: start again from the same place
    if (R !== mine || mine.ear !== ear) return;
    mine.base = mine.at;
    mine.count = mine.skip = 0;
    mine.quick = !got && Date.now() - began < 1500 ? mine.quick + 1 : 0;
    if (mine.quick > 5) {
      quiet();
      say2(ERR.network);
      return;
    }
    setTimeout(() => { if (R === mine && mine.ear === ear) listen(); }, mine.quick * 400);
  };
  R.ear = ear;
  if (R.mic) ear.start(R.mic.track);
  else ear.start();
}

function quiet() {
  const x = R?.ear;
  if (!R) return;
  R.ear = null;
  R.on = false;
  R.base = R.at;
  R.count = R.skip = 0;
  R.mic?.close();
  R.mic = null;
  const m = $('#prmicbox');
  if (m) {
    m.hidden = true;
    $('#prheard').textContent = '';
  }
  try { x?.abort(); } catch { /* already stopped */ }
  voiceBtn();
}

function voiceBtn() {
  const b = $('#prvoice');
  if (b) {
    b.textContent = R.on ? 'Stop listening' : 'Follow my voice';
    b.setAttribute('aria-pressed', R.on);
  }
}

Object.assign(A, {
  prvoice: async () => {
    if (R.on) {
      quiet();
      say2('Voice is off');
      return;
    }
    if (!engine) engine = await api('GET', '/api/speech');
    if (!R) return;
    if (!isSecureContext) {
      askSecure();
      return;
    }
    const no = voiceNo();
    if (no) {
      say2(no);
      return;
    }
    if (speaks() && !own() && (!byBrowser() || browserNo())) {
      askEngine($('#prask').hidden);
      watchEngine();
      return;
    }
    const mineToo = own();
    if (R.at >= R.total) toLine(0);
    R.on = true;
    R.quick = 0;
    R.base = R.at;
    R.count = R.skip = 0;
    voiceBtn();
    say2('Allow the microphone if the browser asks');
    $('#prtext').focus();
    const mine = R;
    if (mineToo || !oneMic) {
      try {
        if (!await openMic(mineToo ? 16000 : 0)) return;
      } catch (e) {
        if (R === mine && R.on) {
          quiet();
          say2(ERR[e.name === 'NotAllowedError' ? 'not-allowed' : 'audio-capture']);
        }
        return;
      }
    }
    if (mineToo) listenOwn();
    else listen();
  },
});
