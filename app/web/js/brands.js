// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Which brand is in use: the brand switcher and the loading of the app's own state.
   Gives: switcher, setBrand, loadHub. */
const switcher = () => `<label class="switch"><span class="sr">Brand</span>` +
  `<i style="background:linear-gradient(135deg,${esc(B?.colors.background || '#888')} 50%,${esc(B?.colors.accent || '#888')} 50%)"></i><select id="brandsel">` +
  `${B ? '' : '<option value="" selected>Choose a brand</option>'}` +
  `${hub.brands.map(b => `<option dir="auto" value="${esc(b.id)}" ${b.id === B?.id ? 'selected' : ''}>${esc(b.name)}</option>`).join('')}` +
  `<option value="+">New brand</option></select></label>`;

function setBrand(id) {
  B = hub.brands.find(b => b.id === id) || hub.brands[0] || null;
  if (B) localStorage.setItem('brand', B.id);
  F = { ...F0 };
  planN = 10;
  postN = 10;
  N = null;
  reopen = '';
  chosen = {};
}

async function loadHub(id) {
  hub = await api('GET', '/api/hub');
  setBrand(id || B?.id || localStorage.getItem('brand'));
}

document.addEventListener('change', async e => {
  if (e.target.id !== 'brandsel') return;
  const v = e.target.value;
  try {
    await flush();
  } catch (x) {
    toast(x.message);
    return;
  }
  if (v === '+') {
    side();
    open('new');
  } else if (v) {
    setBrand(v);
    open('');
  }
});
