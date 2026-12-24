// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Recording step: choosing and uploading files, and starting the edit.
   Gives: LB, size, recordingStep, upText, uploading, send. */
const LB = { face: 'Face camera', screen: 'Screen recording', take: 'Another take', other: 'Other' };

function recordingStep() {
  const r = data.recordings, open = data.stage === 1;
  const item = x => `<li><div><p class="fname"><bdi>${esc(x.name)}</bdi></p><p class="small dim">` +
    `${len(x.sec) || '0:00'} long, ${size(x.size)}${open ? '' : ' · ' + LB[x.label]} · ` +
    `<a class="link" href="${media(x.file)}" target="_blank" rel="noopener">` +
    `Open</a></p></div>` +
    `${open
        ? `<select data-rec="${esc(x.file)}" aria-label="What ${esc(x.name)} is">` +
          `${Object.entries(LB).map(([k, t]) => `<option value="${k}" ${k === x.label ? 'selected' : ''}>${t}</option>`).join('')}</select>` +
          `<button class="link" data-act="unrec" data-k="${esc(x.file)}" aria-label="Remove ${esc(x.name)}">Remove</button>`
        : ''}` +
    `</li>`;
  const list = r.length ? `<ul class="recs">${r.map(item).join('')}</ul>` : '';
  const add = `<div class="drop ${r.length ? 'small-drop' : ''}" id="drop"><h3>${r.length ? 'Drop more files here' : 'Drop your videos here'}</h3>` +
    `<p class="dim">MP4, MOV or MKV, or a voice recording. You can choose several.</p><button class="btn ${r.length ? '' : 'main'}" data-act="pick">` +
    `${r.length ? 'Add files' : 'Choose files'}</button><input type="file" id="file" accept="video/*,audio/*,.mkv" multiple hidden></div>`;
  return `<div class="body wide"><div class="${data.lines.length ? 'two' : ''}"><section><h2>` +
    `${r.length ? r.length === 1 ? 'Your recording' : `Your ${r.length} recordings` : open ? 'Upload your recording' : 'Recording'}</h2>` +
    `${open
        ? `<p class="lead">` +
          `${r.length
              ? 'Say what each file is, then press Start editing. Removing a file takes it off this list only.'
              : 'Files are saved in the input folder on your computer. Editing starts when you press Start editing.'}` +
          `</p>` +
          `${list}${add}` +
          `${r.length
              ? `<label class="f" style="margin-top:22px"><span>Notes for the agent (optional)</span>` +
                `<textarea id="enote" dir="auto" maxlength="4000" placeholder="For example: cut the first minute">${esc(data.edit_note)}</textarea>` +
                `<span class="small dim hint" id="saved" role="status"></span></label>`
              : ''}`
        : r.length ? list : '<p class="lead">No recording is in this video’s folder.</p>'}` +
    `</section>` +
    `${data.lines.length
        ? `<section><h2>Your script</h2><p class="lead">Underlined words are the parts with your face on screen.</p><p class="pr-open">${promptBtn()}</p>` +
          `${script(false)}</section>`
        : ''}` +
    `</div></div>` +
    `${open && r.length
        ? bar('The agent edits the first 30 seconds from these files.', '<button class="btn main" data-act="startedit">Start editing</button>')
        : ''}`;
}

const upText = f => f.state === 'wait'
  ? 'Waiting'
  : f.state === 'done' ? 'Uploaded' : f.state === 'failed' ? esc(f.error) : f.pct < 100 ? f.pct + '%' : 'Checking the file';

function uploading() {
  return `<div class="body wide"><div class="working"><h2>Uploading ${up.files.length === 1 ? 'your file' : up.files.length + ' files'}</h2>` +
    `<p class="dim">You can go to other pages of the app. Keep this browser tab open until it finishes.</p>` +
    `${up.files.map((f, i) => `<div class="upf"><p><bdi>${esc(f.name)}</bdi></p>` +
        `<progress id="upbar${i}" max="100" value="${f.pct}" aria-label="Upload of ${esc(f.name)}"></progress>` +
        `<p class="small ${f.state === 'failed' ? 's-failed' : 'dim'}" id="uptext${i}">${upText(f)}</p></div>`)
        .join('')}` +
    `<p style="margin-top:22px"><button class="btn" data-act="upstop">Cancel upload</button></p></div></div>`;
}

/* one request per file, one after another, so the list keeps the order you chose (a later take is the newer one) */
async function send(list, good, bad2) {
  if (up) {
    toast('Wait for the upload that is running to finish');
    return;
  }
  const id = data.id, brand = B.id, chosen = [...list];
  if (!chosen.length) return;
  const mine = up = { id, brand, title: data.title, left: 0, files: chosen.map(f => ({ name: f.name, pct: 0, state: 'wait' })), x: null, stop: false };
  const show = i => {
    const f = mine.files[i], b = $('#upbar' + i);
    if (b) {
      b.value = f.pct;
      $('#uptext' + i).textContent = f.state === 'failed' ? f.error : upText(f);
    }
  };
  for (let i = 0; i < chosen.length && !mine.stop; i++) {
    const f = mine.files[i];
    f.state = 'now';
    draw();
    await new Promise(done => {
      const x = mine.x = new XMLHttpRequest(), began = Date.now();
      const end = error => {
        f.state = error ? 'failed' : 'done';
        f.error = error;
        if (!error) f.pct = 100;
        show(i);
        done();
      };
      x.upload.onprogress = e => {
        if (e.lengthComputable) {
          f.pct = Math.floor(e.loaded / e.total * 100);
          const sec = (Date.now() - began) / 1000;
          if (sec > 2) mine.left = (e.total - e.loaded + chosen.slice(i + 1).reduce((a, c) => a + c.size, 0)) / (e.loaded / sec);
          show(i);
        }
      };
      x.onload = () => {
        let m = '';
        if (x.status >= 300) { try { m = JSON.parse(x.responseText).detail; } catch { m = 'The upload did not work. Try again'; } }
        end(m);
      };
      x.onerror = () => end('The upload was cut off. Try again');
      x.onabort = () => end('Upload cancelled');
      x.open('PUT', `/api/videos/${encodeURIComponent(id)}/recording?name=${encodeURIComponent(chosen[i].name)}`);
      x.setRequestHeader('X-Hub', '1');
      x.setRequestHeader('X-Brand', brand);
      x.send(chosen[i]);
    });
  }
  up = null;
  const bad = mine.files.filter(f => f.state === 'failed');
  (bad.length || mine.stop ? bad2 : good)?.();
  toast(mine.stop
      ? 'Upload cancelled'
      : bad.length ? bad.map(f => `${f.name}: ${f.error}`).join('. ') : 'Uploaded. Check the labels, then press Start editing');
  if (page === 'video' && vid === id && B.id === brand) go();
}

Object.assign(A, {
  pick: () => $('#file').click(),
  upstop: () => {
    if (up) {
      up.stop = true;
      up.x?.abort();
    }
  },
  unrec: async d => {
    await api('DELETE', V() + '/recording?file=' + encodeURIComponent(d.k));
    await go();
  },
  startedit: async () => {
    await flush();
    await api('POST', V() + '/start');
    await go();
  },
});

const over = e => {
  const d = $('#drop');
  if (d) {
    e.preventDefault();
    d.classList.toggle('over', e.type === 'dragover' && !!e.target.closest('#drop'));
  }
};

document.addEventListener('dragover', over);

document.addEventListener('drop', e => {
  over(e);
  if (e.target.closest?.('#drop') && e.dataTransfer.files[0]) send(e.dataTransfer.files);
});
