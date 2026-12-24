// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The app's own language. The pages are written in English; lang/<code>.json gives the words in another language.
   A key may hold {0}, {1} for the parts that change. What the user or the agent wrote (dir="auto" or translate="no") is never translated.
   To add a language: copy lang/ms.json, translate the right side, and add one line to UI.
   Gives: UI, ui, LOC, T, loadWords, uiSel. */
const UI = { en: ['English', 'en-GB'], ar: ['العربية', 'ar-u-ca-gregory-nu-latn', 'rtl'], th: ['ไทย', 'th-TH-u-ca-gregory-nu-latn'], ms: ['Melayu', 'ms-MY'] };
let ui = localStorage.getItem('ui');
if (!UI[ui]) ui = (navigator.languages || []).map(l => l.slice(0, 2)).find(l => UI[l]) || 'en';
const LOC = UI[ui][1];
document.documentElement.lang = ui;
document.documentElement.dir = UI[ui][2] || 'ltr';
let words = null, forms = [];

function T(s) {
  if (!words || !s) return s;
  const k = s.replace(/\s+/g, ' ');
  if (Object.hasOwn(words, k)) return words[k];
  for (const [re, to] of forms) {
    const m = re.exec(k);
    if (m) return to.replace(/\{(\d)\}/g, (_, i) => T(m[+i + 1]));
  }
  return s;
}

const THEIRS = '[dir=auto],[translate=no],[contenteditable],textarea,bdi,pre,code,script,style';

function trText(n) {
  const p = n.parentElement, t = n.data, k = t.trim();
  if (!k || !p) return;
  const theirs = p.closest(THEIRS);
  if (theirs && !(theirs.dir === 'auto' && p.closest('.alert,.working,.s-failed'))) return;
  const to = T(k);
  if (to !== k) n.data = t.replace(k, () => to);
}

const ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];

function trAttrs(e) {
  for (const a of ATTRS) {
    const v = e.getAttribute(a);
    if (v) {
      const to = T(v);
      if (to !== v) e.setAttribute(a, to);
    }
  }
}

function trAll(root) {
  if (root.nodeType === 3) {
    trText(root);
    return;
  }
  if (root.nodeType !== 1) return;
  trAttrs(root);
  root.querySelectorAll('[placeholder],[aria-label],[title],[alt]').forEach(trAttrs);
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) trText(w.currentNode);
}

async function loadWords() {
  if (ui === 'en') return;
  try {
    const d = await (await fetch(`/lang/${ui}.json`)).json(), plain = k => k.replace(/\{\d\}/g, '').length;
    forms = Object.keys(d).filter(k => /\{\d\}/.test(k)).sort((a, b) => plain(b) - plain(a))
      .map(k => [new RegExp('^' + k.split(/\{\d\}/).map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.+?)') + '$'), d[k]]);
    words = d;
  } catch { return; }  // the page stays in English
  trAll(document.body);
  new MutationObserver(ms =>
      ms.forEach(m => m.type === 'characterData' ? trText(m.target) : m.type === 'attributes' ? trAttrs(m.target) : m.addedNodes.forEach(trAll)))
    .observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}

const uiSel = () => `<label class="uisel"><span>Language</span><select id="uisel" aria-label="Language of the app">` +
  `${Object.entries(UI).map(([k, [n]]) => `<option value="${k}" lang="${k}" dir="auto" ${k === ui ? 'selected' : ''}>${n}</option>`).join('')}</select>` +
  `</label>`;
