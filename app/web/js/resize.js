// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';
/* The line between a video and the part where you talk to the agent can be dragged, so that part gets wider or narrower.
   Arrow keys work too, and a double click brings back the usual width. The width is kept in this browser for every video. */
const PANEL = { least: 280, left: 420, step: 24 };  // pixels: the narrowest panel, what stays for the other side, one arrow key
let pulling = null;  // while the line is held: where the pointer was, and how wide the part was

const pbody = () => document.querySelector('#main .body.pull');
const panelMost = b => Math.max(PANEL.least, b.clientWidth - parseFloat(getComputedStyle(b).paddingLeft) * 2 - parseFloat(getComputedStyle(b).columnGap) - PANEL.left);
const panelNow = b => b.querySelector(':scope > .grip').previousElementSibling.getBoundingClientRect().width;
function panelSet(px) {
  if (px) document.documentElement.style.setProperty('--talk-width', px + 'px');
  else document.documentElement.style.removeProperty('--talk-width');
}
function panelTo(px) {
  const b = pbody();
  if (!b) return;
  const w = Math.round(Math.max(PANEL.least, Math.min(panelMost(b), px)));
  panelSet(w);
  localStorage.setItem('panel', w);
  b.querySelector('.grip').setAttribute('aria-valuenow', w);
}
function panelUsual() { panelSet(0); localStorage.removeItem('panel'); }

/* the page draws itself again while the agent works, so the line is put back each time */
function addGrip() {
  const b = page === 'video' && document.querySelector('#main .body:not(.wide,.beside,.postp)');
  if (!b || b.children.length !== 2) return;
  b.classList.add('pull');
  b.insertAdjacentHTML('beforeend', '<div class="grip" role="separator" aria-orientation="vertical" tabindex="0" title="Drag to make this part wider or narrower" aria-label="Width of this part"></div>');
  const g = b.lastElementChild;
  g.setAttribute('aria-valuemin', PANEL.least);
  g.setAttribute('aria-valuenow', Math.round(panelNow(b)));
}
panelSet(+localStorage.getItem('panel') || 0);
new MutationObserver(addGrip).observe(document.getElementById('main'), { childList: true, subtree: true });

document.addEventListener('pointerdown', e => {
  if (e.button || !e.target.closest?.('.grip')) return;
  e.preventDefault();
  pulling = { x: e.clientX, w: panelNow(pbody()) };
  document.body.classList.add('pulling');
});
document.addEventListener('pointermove', e => {
  const b = pulling && pbody();
  if (!b) return;
  const right = e.clientX - pulling.x;
  panelTo(pulling.w + (document.documentElement.dir === 'rtl' ? right : -right));
});
const letGo = () => { pulling = null; document.body.classList.remove('pulling'); };
document.addEventListener('pointerup', letGo);
document.addEventListener('pointercancel', letGo);
document.addEventListener('dblclick', e => { if (e.target.closest?.('.grip')) panelUsual(); });
document.addEventListener('keydown', e => {
  const g = e.target.closest?.('.grip');
  if (!g || !['ArrowLeft', 'ArrowRight', 'Home'].includes(e.key)) return;
  e.preventDefault();
  if (e.key === 'Home') { panelUsual(); return; }
  const wider = (e.key === 'ArrowLeft') !== (document.documentElement.dir === 'rtl');
  panelTo(panelNow(pbody()) + (wider ? PANEL.step : -PANEL.step));
});
