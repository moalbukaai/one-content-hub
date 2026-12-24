// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* What every page shares: fixed lists, small helpers, the state of the app, requests to it, saving of edits, dialogs and toasts.
   Gives: STEPS, P, ST, KIND, LIMIT, DAY, WHO; $, esc, marked, ico, media, when, fday, ftime, fmt, local, len, midnight; phone, theme;
   hub, B, page, data, vid, view, tab, piece, offline, F0, F, planN, up, token; api, toast; saving, timer, reopen, later, flush;
   dlg, cancelBtn, need, topic, refocus, V, copyText, sendPicture; A (what each data-act does: every page adds its own). */
const STEPS = ['Script', 'Recording', 'First 30 seconds', 'Full video', 'Caption and covers', 'Publish'];

const P = {
  youtube: ['YouTube', '<rect x="1" y="5" width="26" height="18" rx="5" fill="#FF0033"/><path d="M11.5 10v8l7-4z" fill="#fff"/>',
    'https://studio.youtube.com/'],
  tiktok: ['TikTok',
    '<rect x="1" y="1" width="26" height="26" rx="7" fill="#000"/><path d="M15 6h3c.2 2 1.500 3.300 3.500 3.500v3c-1.300 0-2.500-.4-3.500-1.100v5.800a5 5 0 ' +
      '1 1-5-5v3a2 2 0 1 0 2 2z" fill="#fff"/>',
    'https://www.tiktok.com/tiktokstudio/upload'],
  instagram: ['Instagram',
    '<rect x="1" y="1" width="26" height="26" rx="7" fill="#D62976"/><rect x="7" y="7" width="14" height="14" rx="4.500" fill="none" stroke="#fff" ' +
      'stroke-width="2"/><circle cx="14" cy="14" r="3.300" fill="none" stroke="#fff" stroke-width="2"/><circle cx="18" cy="10" r="1.200" fill="#fff"/>',
    'https://www.instagram.com/'],
  facebook: ['Facebook',
    '<rect x="1" y="1" width="26" height="26" rx="7" fill="#1877F2"/><path d="M15.300 27v-9h3l.5-3.500h-3.500v-2c0-1 .4-1.800 1.900-1.800H19V7.600c-.4 ' +
      '0-1.300-.1-2.300-.1-2.900 0-4.700 1.700-4.700 4.600v2.400H9V18h3v9z" fill="#fff"/>',
    'https://www.facebook.com/reels/create'],
  linkedin: ['LinkedIn',
    '<rect x="1" y="1" width="26" height="26" rx="7" fill="#0A66C2"/><path d="M7 11.500h3V21H7zM8.500 7a1.700 1.700 0 1 1 0 3.400A1.700 1.700 0 0 1 8.500 ' +
      '7zM12 11.500h2.900v1.300c.5-.9 1.500-1.500 2.900-1.500 2.700 0 3.200 1.700 3.200 4V21h-3v-5c0-1.200-.1-2.300-1.500-2.300S15 14.800 15 16v5h-3z" ' +
      'fill="#fff"/>',
    'https://www.linkedin.com/feed/'],
};

const ST = { planned: 'Planned', process: 'In process', pending: 'Pending', ready: 'Finished', scheduled: 'Scheduled', posted: 'Posted' };

const KIND = { script: 'Writing the script', preview: 'Editing the first 30 seconds', full: 'Rendering the full video', package: 'Making captions and covers',
  post: 'Writing the post' };

const LIMIT = { youtube: 5000, tiktok: 2200, instagram: 2200, facebook: 5000, linkedin: 3000 };
const DAY = 864e5;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const marked = s => esc(s).replace(/&lt;u&gt;/g, '<mark>').replace(/&lt;\/u&gt;/g, '</mark>');
const ico = k => `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true">${P[k][1]}</svg>`;
const media = p => `/media/${B.id}/` + p.split('/').map(encodeURIComponent).join('/');
const when = t => new Date(t * 1000);
const fday = d => d.toLocaleDateString(LOC, { day: 'numeric', month: 'short' });
const ftime = d => d.toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
const fmt = d => `${fday(d)}, ${ftime(d)}`;
const local = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);
const len = s => s ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}` : '';

const midnight = () => {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return d;
};

const phone = matchMedia('(max-width:820px)');
phone.addEventListener('change', () => draw());
let theme = localStorage.getItem('theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
document.documentElement.dataset.theme = theme;
let hub = null, B = null;  // the app's own state, and the brand in use
let page = 'home', data = null, vid = '', view = 0, tab = 'youtube', piece = 0, offline = false;
const F0 = { q: '', platform: '', date: '', shape: '', status: '', week: 0, n: 5, mode: 'list', mon: 0 };
let F = { ...F0 }, planN = 10, up = null, token = 0;
let version = '', outdated = false;

async function api(method, url, body) {
  const o = { method, headers: { 'X-Hub': '1', ...(B ? { 'X-Brand': B.id } : {}) }, signal: AbortSignal.timeout(/approve$/.test(url) ? 300000 : 40000) };
  if (body !== undefined) {
    o.headers['Content-Type'] = 'application/json';
    o.body = JSON.stringify(body);
  }
  let r;
  try {
    r = await fetch(url, o);
  } catch (e) {
    if (e.name === 'TimeoutError') throw Error('One Content Hub took too long to answer. Try again');
    throw Error('One Content Hub is not answering. Check that it is still running on your computer');
  }
  const v = r.headers.get('X-Version');
  if (v) {
    if (version && v !== version) outdated = true;
    version = version || v;
  }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw Error(typeof d.detail === 'string' ? d.detail : 'That did not work. Try again');
  return d;
}

let tt;

function toast(t) {
  $('#toast').textContent = t;
  clearTimeout(tt);
  tt = setTimeout(() => { $('#toast').textContent = ''; }, 4500);
}

const WHO = { codex: 'Codex', claude: 'Claude Code', opencode: 'OpenCode' };
const size = b => b >= 1e9 ? (b / 1e9).toFixed(1) + ' GB' : Math.max(1, Math.round(b / 1e6)) + ' MB';

/* ---------- saving edits */
let saving = null, timer = null;
let reopen = '';  // the video whose approved script is open for editing

function later(fn) {
  clearTimeout(timer);
  saving = fn;
  const s = $('#saved');
  if (s) s.textContent = 'Saving';
  timer = setTimeout(() => flush().catch(e => toast(e.message)), 700);
}

async function flush() {
  clearTimeout(timer);
  const fn = saving;
  if (!fn) return;
  await fn();
  if (saving === fn) {
    saving = null;
    const s = $('#saved');
    if (s) s.textContent = 'Saved';
  }
}

function dlg(h) {
  $('#dlg').classList.remove('big', 'pick');
  $('#dlg').innerHTML = h;
  if (!$('#dlg').open) $('#dlg').showModal();
}

const cancelBtn = '<button class="btn" data-act="close">Cancel</button>';

const need = () => {
  const t = $('#topic').value.trim();
  if (!t) {
    $('#err').textContent = 'Write a name or topic first';
    $('#topic').focus();
  }
  return t;
};

const topic = l => `<label class="f" style="margin-top:16px"><span>${l}</span>` +
  `<input type="text" id="topic" dir="auto" maxlength="200" aria-describedby="err"><span id="err" class="small s-failed"></span></label>`;

const refocus = b => {
  const s = `#main [data-act="${b.act}"][data-k="${b.k}"]`;
  $(s)?.focus({ preventScroll: true });
};

const V = () => '/api/videos/' + encodeURIComponent(data.id);

function copyText(t) {  // the private address is not https, where the modern clipboard is unavailable
  if (navigator.clipboard && isSecureContext) return navigator.clipboard.writeText(t);
  const a = document.createElement('textarea');
  a.value = t;
  a.style.cssText = 'position:fixed;opacity:0';
  document.body.append(a);
  a.select();
  const ok = document.execCommand('copy');
  a.remove();
  return ok ? Promise.resolve() : Promise.reject(Error('Copy did not work. Select the text and copy it'));
}

async function sendPicture(url, f) {
  if (f.size > 25e6) throw Error('This picture is too big. Use one under 25 MB');
  const r = await fetch(`${url}?name=${encodeURIComponent(f.name)}`, { method: 'PUT', headers: { 'X-Hub': '1', 'X-Brand': B.id }, body: f });
  if (!r.ok) throw Error((await r.json().catch(() => ({}))).detail || 'The upload did not work. Try again');
}

const A = {};
