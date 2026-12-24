// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Recording the voice while reading in the teleprompter. The sound is kept as it is (WAV, no echo or noise filters), because
   the edit cleans it later. It stays in this page until the owner presses Keep it; then it goes to the Recording step.
   Gives: take, canRecord, recBtn, wav, recStart, recLabel, recStop, recPanel, recDrop, unsaved. */
let take = null;  // {parts, rate, n, close, since} while recording, {file, url, sec} afterwards
const canRecord = () => data && !data.post && !data.idea && !data.compare && data.stage <= 1 && !busy() && data.lines.length;
const recBtn = () => canRecord() ? '<button class="btn" id="prrec" data-act="rec">Record my voice</button>' : '';

function wav(parts, rate) {
  const n = parts.reduce((a, p) => a + p.length, 0),
    h = new DataView(new ArrayBuffer(44)),
    s = (o, t) => [...t].forEach((c, i) => h.setUint8(o + i, c.charCodeAt(0)));
  s(0, 'RIFF');
  h.setUint32(4, 36 + n * 2, true);
  s(8, 'WAVEfmt ');
  h.setUint32(16, 16, true);
  h.setUint16(20, 1, true);
  h.setUint16(22, 1, true);
  h.setUint32(24, rate, true);
  h.setUint32(28, rate * 2, true);
  h.setUint16(32, 2, true);
  h.setUint16(34, 16, true);
  s(36, 'data');
  h.setUint32(40, n * 2, true);
  return new Blob([h, ...parts], { type: 'audio/wav' });
}

async function recStart() {
  if (!isSecureContext) {
    askSecure();
    return;
  }
  const id = hadP('mic', ''), want = { echoCancellation: false, noiseSuppression: false, autoGainControl: false }, mine = R;
  let s;
  try {
    try {
      s = await navigator.mediaDevices.getUserMedia({ audio: id ? { ...want, deviceId: { exact: id } } : want });
    }
    catch (e) {
      if (!id || e.name !== 'OverconstrainedError') throw e;
      s = await navigator.mediaDevices.getUserMedia({ audio: want });
    }
  } catch (e) {
    say2(ERR[e.name === 'NotAllowedError' ? 'not-allowed' : 'audio-capture']);
    return;
  }
  const track = s.getAudioTracks()[0], ctx = new AudioContext();
  const close = () => {
    track.stop();
    ctx.close();
  };
  try {
    await ctx.audioWorklet.addModule('/js/mic.js');
  } catch {
    close();
    say2('That did not work. Try again');
    return;
  }
  if (R !== mine || !mine) {
    close();
    return;
  }
  recDrop();
  const node = new AudioWorkletNode(ctx, 'pcm', { numberOfOutputs: 0, channelCount: 1, channelCountMode: 'explicit' }), parts = [];
  node.port.onmessage = e => { parts.push(e.data); };
  ctx.createMediaStreamSource(s).connect(node);
  const clock = setInterval(recLabel, 500);
  take = { on: true, vid: data.id, parts, rate: ctx.sampleRate, since: Date.now(), close: () => {
    clearInterval(clock);
    close();
  } };
  track.onended = () => { if (take?.on) recStop(); };  // the microphone was unplugged: keep what there is
  askEngine(false);
  toLine(0);
  recLabel();
  $('#prtext').focus();
  if (!R.on && !voiceNo() && (own() || byBrowser())) A.prvoice();
}

function recLabel() {
  const b = $('#prrec');
  if (!b) return;
  b.classList.toggle('rec', !!take?.on);
  b.textContent = take?.on ? `Stop recording, ${len((Date.now() - take.since) / 1000) || '0:00'}` : 'Record my voice';
}

function recStop() {
  if (!take?.on) return;
  take.close();
  quiet();
  const { parts, rate, vid: of } = take, sec = parts.length / 10, d = new Date(), two = n => String(n).padStart(2, '0');
  if (sec < 1) {
    take = null;
    recLabel();
    say2('Nothing was recorded');
    return;
  }
  const file = new File([wav(parts, rate)], `voice ${local(d).slice(0, 10)} ${two(d.getHours())}-${two(d.getMinutes())}.wav`, { type: 'audio/wav' });
  take = { file, sec, vid: of, url: URL.createObjectURL(file) };
  recLabel();
  recPanel();
}

function recPanel() {
  const p = $('#prask'), first = data.stage === 0;
  if (!p || !take?.file) return;
  p.hidden = false;
  $('#prtext').style.visibility = 'hidden';
  p.innerHTML = `<h2>Your recording</h2><p>${len(take.sec) || '0:01'} long</p><audio controls src="${take.url}"></audio>` +
    `${first ? '<p class="dim">Keeping it also approves the script.</p>' : ''}<p class="acts2"><button class="btn main" data-act="reckeep">` +
    `${first ? 'Approve script and keep it' : 'Keep it'}</button><button class="btn" data-act="rec">Record again</button>` +
    `<button class="btn" data-act="recdrop">Delete it</button></p><p><a class="link small" href="${take.url}" download="${esc(take.file.name)}">` +
    `Download a copy</a></p>`;
}

function recDrop() {
  if (take?.on) take.close();
  if (take?.url) URL.revokeObjectURL(take.url);
  take = null;
}

const unsaved = () => !!take;
addEventListener('beforeunload', e => { if (unsaved()) e.preventDefault(); });

pbox().addEventListener('cancel', e => {
  if (take?.on) {
    e.preventDefault();
    recStop();
  } else if (take?.file) {
    e.preventDefault();
    say2('Keep the recording or delete it first');
  }
});

Object.assign(A, {
  rec: () => take?.on ? recStop() : recStart(),
  recdrop: () => {
    recDrop();
    askEngine(false);
    say2(hello());
  },
  reckeep: async () => {
    const file = take.file;
    if (up) {
      toast('Wait for the upload that is running to finish');
      return;
    }
    await flush();
    if (data.stage === 0) { await api('POST', V() + '/approve', { stage: 0, v: data.script_v }); }
    const kept = take;
    take = null;
    pbox().close();
    data = null;
    await go();
    await send([file], () => { URL.revokeObjectURL(kept.url); }, () => { take = kept; });
  },
});
