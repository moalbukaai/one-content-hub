// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The steps First 30 seconds and Full video, and the choice of the video's shape.
   Gives: previewStep, fullStep, shape. */
function previewStep() {
  return data.preview
    ? `<div class="body"><section><h2>First 30 seconds, version ${data.preview_v}</h2>` +
      `<p class="lead">Check the style, captions and pace before the full video is made.</p>` +
      `${shape()}${player(data.preview, data.wide)}${fileTools(data.preview, 'this preview')}</section>${ask('For example: zoom in on this word', true)}` +
      `</div>` +
      `${data.stage === 2 ? bar('Approving this starts the full render.', approveBtn('Approve and render full video')) : ''}`
    : old();
}

function fullStep() {
  return data.full
    ? `<div class="body"><section><h2>Full video, version ${data.full_v}</h2><p class="lead">` +
      `${data.wide ? 'Wide, 16:9' : 'Vertical, 9:16'}, ${len(data.duration)} long.</p>${player(data.full, data.wide)}${fileTools(data.full, 'the video')}` +
      `</section>${ask('For example: the music is too loud here', true)}</div>` +
      `${data.stage === 3 ? bar('Approving saves it in the output folder, then captions and covers are made.', approveBtn('Approve full video')) : ''}`
    : data.files.videos.length ? `<div class="body wide"><section>${files()}</section></div>` : old();
}

const shape = () => data.stage === 2
  ? `<div class="shape"><div class="seg" role="group" aria-label="Video shape"><button data-act="shape" data-k="vertical" aria-pressed="${!data.wide}"><i>` +
    `</i>Vertical</button><button data-act="shape" data-k="wide" aria-pressed="${!!data.wide}"><i class="w"></i>Wide</button></div>` +
    `<p class="small dim">The recording is ${len(data.duration)}. Up to 3 minutes is vertical, longer is wide, unless you choose.</p></div>`
  : '';

Object.assign(A, {
  shape: async d => {
    if ((d.k === 'wide') === !!data.wide) return;
    await api('PATCH', V(), { shape: d.k });
    await api('POST', V() + '/ask', { text: `Change the video shape to ${d.k}. Keep everything else the same.` });
    await go();
  },
});
