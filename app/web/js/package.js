// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The Caption and covers step: the covers and the text for each platform.
   Gives: packageStep. */
function packageStep() {
  const cv = data.covers.length ? data.covers : data.files.covers;
  return !cv.length && !data.pieces.length
    ? old()
    : `<div class="body stack ${data.covers.length ? '' : 'wide'}"><section>` +
      `${cv.length
          ? `<h2>Covers</h2><p class="dim">` +
            `${data.covers.length
                ? data.wide ? 'Three options for the YouTube A/B test.' : 'Three options. Pick the best one when you post.'
                : 'From the output folder.'}` +
            `</p><div class="covers ${data.covers.length && !data.wide ? 'tall' : data.covers.length ? '' : 'mixed'}">` +
            `${cv.map((c, i) => `<div><img loading="lazy" src="${media(c)}" alt="${data.covers.length ? 'Cover ' + 'ABC'[i] : esc(c.split('/').pop())}">` +
                `<div class="row"><h3>${data.covers.length ? 'Cover ' + 'ABC'[i] : esc(c.split('/').pop())}</h3>` +
                `${data.stage === 4
                    ? `<button class="link" data-act="redo" data-k="${'ABC'[i]}">Make another</button>`
                    : `<a class="link" href="${media(c)}" download>Download</a>`}` +
                `</div></div>`)
                .join('')}` +
            `</div>`
          : ''}` +
      `${data.pieces.length
          ? `<h2>Text for each platform</h2><p class="dim">Each platform has its own text. Changing one does not change the others. ` +
            `<span id="saved" role="status"></span></p>${texts(false)}`
          : ''}` +
      `</section>${data.covers.length ? ask(`For example: make the ${P[tab][0]} text shorter`) : ''}</div>` +
      `${data.stage === 4 ? bar('Saved to the output folder when you approve.', approveBtn('Approve captions and covers')) : ''}`;
}
