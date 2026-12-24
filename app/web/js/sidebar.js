// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The menu at the side (at the bottom on a phone), with the brand switcher, the language and the theme.
   Gives: menu, NAV, nico, themeBtn, slim, side. */
const menu = '';

const NAV = { home: '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>', plan: '<path d="M5 6h14v14H5zM5 10h14M9 3v4M15 3v4"/>',
  posts: '<path d="M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4"/><circle cx="15.500" cy="9" r="1.200"/>', new: '<path d="M12 5v14M5 12h14"/>',
  brand: '<path d="M4 4h9l7 7-9 9-7-7z"/><circle cx="8.500" cy="8.500" r="1.200"/>',
  settings: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>' };

const nico = k => `<svg class="nico" viewBox="0 0 24 24" aria-hidden="true">${NAV[k]}</svg>`;

const themeBtn = () => `<button class="vid themer" data-act="theme" role="switch" aria-checked="${theme === 'dark'}"><span>Dark theme</span>` +
  `<i class="sw" aria-hidden="true"></i></button>`;

let slim = localStorage.getItem('sidebar') === 'closed';  // the closed sidebar is a strip of icons

function side() {
  document.body.classList.toggle('slim', slim);
  const n = (a, h, t, s) => `<li><a class="vid nav" href="#/${h}" ${slim && !phone.matches ? `title="${t}"` : ''} ` +
    `${page === a || (a === 'posts' && page === 'video' && data?.kind === 'post') || (a === 'brand' && (page === 'file' || (page === 'talk' && vid)))
        ? 'aria-current="page"'
        : ''}` +
    `>${nico(a)}<span>${phone.matches ? s : t}</span></a></li>`;
  if (page === 'welcome') {
    $('#side').innerHTML = '';
    return;
  }
  const add = `<button class="btn main full" data-act="new" ${slim && !phone.matches ? 'title="New video"' : ''} ${B ? '' : 'disabled'}>${nico('new')}<span>` +
    `${phone.matches ? 'New' : 'New video'}</span></button>`;
  $('#side').innerHTML = `<div class="brand"><a href="#/" title="Home">One Content Hub</a>` +
    `<button data-act="slim" aria-expanded="${!slim}" aria-label="${slim ? 'Open the sidebar' : 'Close the sidebar'}" ` +
    `title="${slim ? 'Open the sidebar' : 'Close the sidebar'}"><svg class="nico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v14H4zM9 5v14"/>` +
    `</svg></button></div>${switcher()}${add}<nav aria-label="Main"><ul>` +
    `${B
        ? n('home', '', 'Dashboard', 'Home') + n('plan', 'plan', 'Plan', 'Plan') + n('posts', 'posts', 'Posts', 'Posts') + n('brand', 'brand', 'Brand', 'Brand')
        : ''}` +
    `${n('settings', 'settings', 'Settings', 'Settings')}</ul></nav><div class="foot">${uiSel()}${themeBtn()}</div>`;
}

Object.assign(A, {
  theme: () => {
    theme = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('theme', theme);
    document.querySelectorAll('[data-act=theme]').forEach(b => b.setAttribute('aria-checked', theme === 'dark'));
  },
  slim: () => {
    slim = !slim;
    localStorage.setItem('sidebar', slim ? 'closed' : 'open');
    side();
    $('#side [data-act=slim]')?.focus();
  },
});
