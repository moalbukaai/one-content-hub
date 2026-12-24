// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The files of a video beside the Publish step: the video that fits the version and platform, and the thumbnails.
   Gives: files, chosen, score, best, shortNo, places, matched, thumbs, matchVideo. */
function files() {  // only what is in this video's own folder
  const own = data.files.videos, first = own[0] || '';
  if (!own.length) return '';
  return `<section class="sec" id="files" data-key="${esc(data.id + view + JSON.stringify(data.files))}"><h3>Video</h3><label class="f">` +
    `<span class="sr">Choose a file of this video</span><select id="vfile">` +
    `${own.map(f => `<option value="${esc(f)}">&lrm;${esc(short(f))}</option>`).join('')}</select></label>` +
    `<p class="small" id="vauto" hidden>You chose this file. <button class="link" data-act="unpick">Use the one for this version</button></p>` +
    `<div class="play free"><video id="vplay" controls playsinline preload="metadata" src="${media(first)}"></video><div id="thumbs"></div></div>` +
    `<p class="small" style="margin-top:12px"><a class="link" id="vdown" href="${media(first)}" download>Download the video</a></p></section>`;
}

let chosen = {};  // the file picked by hand, per video

/* the file that belongs to this version and platform, from the names in the output folder */
function score(file, name, k) {
  const f = file.split('/').pop().toLowerCase(), v = name.toLowerCase(), n = /short (\d)/.exec(v), m = /short(\d)/.exec(f);
  let s = 0;
  if ((n && n[1]) !== (m && m[1])) s -= 100;
  if (/4:3/.test(v) !== /4x3/.test(f)) s -= 30;
  if (/wide|16:9/.test(v) !== /wide|16x9/.test(f)) s -= 5;
  if (/ไทย|thai/.test(v) !== /\.th\./.test(f)) s -= 20;
  if (/english/.test(v) !== /\.en\./.test(f)) s -= 20;
  Object.keys(P).forEach(p => { if (f.includes(p)) s += p === k ? 10 : -10; });
  return s;
}

const best = (files, name, k) => files.map((f, i) => [score(f, name, k), -i, f]).sort((a, b) => b[0] - a[0] || b[1] - a[1])[0];

/* thumbnails: three places on YouTube (its A/B test), one elsewhere. The owner's choice wins over the suggested ones. */
const shortNo = s => /short ?(\d)/i.exec(s)?.[1];

function places(name) {
  const n = tab === 'youtube' ? 3 : 1, saved = data.picks[name + '|' + tab];
  if (saved) return [...saved, '', '', ''].slice(0, n);
  const own = data.files.covers.filter(c => shortNo(short(c)) === shortNo(name)), yt = own.filter(c => /yt_|cover_[abc]\b/i.test(short(c)));
  return [...(tab === 'youtube' && yt.length ? yt : own), '', '', ''].slice(0, n);
}

let matched = '';

function thumbs(name) {
  const p = places(name), yt = tab === 'youtube';
  return `<h3>${yt ? 'Thumbnails for the A/B test' : 'Thumbnail'}</h3><ul class="${yt ? 'abc' : 'one'}">${p.map((c, i) => {
    const l = yt ? 'Thumbnail ' + 'ABC'[i] : 'Thumbnail';
    return `<li><button class="${c ? '' : 'none'}" data-act="cover" data-k="${i}" aria-label="${c ? 'Change' : 'Choose'} ${l}">` +
      `${c ? `<img src="${media(c)}" alt="">` : 'Choose'}</button><b>${yt ? 'ABC'[i] : ''}</b>` +
      `${c ? `<span class="small"><button class="link" data-act="zoom" data-k="${esc(c)}">Enlarge</button></span>` : ''}</li>`;
  }).join('')}</ul><p class="small dim">` +
    `${yt
        ? 'Click one to change it. Only A is needed. B and C are for the A/B test, which YouTube does not offer for Shorts.'
        : `Click to change it. Add it yourself on the ${P[tab][0]} page.`}` +
    `</p>`;
}

function matchVideo() {
  if (page !== 'video' || view !== 5) return;  // other pages have no versions
  const pc = data.pieces[piece] || data.pieces[0], s = $('#vfile');
  if (!s) return;
  const key = [data.id, pc?.name, tab, JSON.stringify(data.picks)].join('|'), mine = chosen[data.id];
  if (key !== matched || !$('#thumbs').firstChild) {
    matched = key;
    $('#thumbs').innerHTML = pc ? thumbs(pc.name) : '';
  }
  const w = mine || (pc && data.files.videos.length ? best(data.files.videos, pc.name, tab)[2] : s.value);
  if (s.value !== w) s.value = w;
  if (w && $('#vplay').getAttribute('src') !== media(w)) {
    $('#vplay').src = media(w);
    $('#vdown').href = media(w);
  }
  $('#vauto').hidden = !mine || !data.files.videos.length;
}

Object.assign(A, {
  zoom: d => {
    dlg(`<h2 id="dlgt" class="small dim">${esc(d.k.split('/').pop())}</h2><img src="${media(d.k)}" alt="Thumbnail, full size"><div class="acts">` +
        `<a class="btn" href="${media(d.k)}" download>Download</a><button class="btn main" data-act="close">Close</button></div>`);
    $('#dlg').classList.add('big');
  },
  unpick: () => {
    delete chosen[data.id];
    matchVideo();
    $('#vfile').focus({ preventScroll: true });
  },
  cover: d => {
    const pc = data.pieces[piece], now = places(pc.name)[+d.k], l = tab === 'youtube' ? 'ABC'[+d.k] : '';
    const pic = c => `<li><button data-act="setcover" data-k="${d.k}" data-c2="${esc(c)}" aria-pressed="${c === now}" title="${esc(short(c))}" ` +
      `aria-label="Use ${esc(short(c))}"><img loading="lazy" src="${media(c)}" alt=""></button></li>`;
    const own = data.files.covers;
    dlg(`<h2 id="dlgt">Choose thumbnail ${l}</h2><div class="picker">` +
        `${own.length ? `<ul>${own.map(pic).join('')}</ul>` : '<p class="empty">This video has no thumbnails yet.</p>'}</div><div class="acts">` +
        `${now ? `<button class="btn" data-act="setcover" data-k="${d.k}" data-c2="">Leave empty</button>` : ''}${cancelBtn}</div>`);
    $('#dlg').classList.add('pick');
  },
  setcover: async d => {
    const pc = data.pieces[piece], covers = places(pc.name);
    covers[+d.k] = d.c2;
    await api('PUT', V() + '/covers', { piece: pc.name, platform: tab, covers });
    data.picks[pc.name + '|' + tab] = covers;
    $('#dlg').close();
    matchVideo();
    $(`#thumbs [data-act=cover][data-k="${d.k}"]`)?.focus({ preventScroll: true });
  },
});
