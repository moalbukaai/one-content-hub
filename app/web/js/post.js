// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* The page of one image or text post: its texts, its image, approving and publishing.
   Gives: imagePanel, before, postPage, PV, cardBody, approvePost. */
function imagePanel() {
  const p = data.post, open = data.stage === 0, k = p.kind, c = p.card;
  const pic = p.making
    ? `<div class="pimg none"><div><p>${k === 'ai' ? 'Making the picture. This can take a few minutes.' : 'Making the image'}</p>` +
      `<progress aria-label="Making the image"></progress><button class="btn" data-act="imgstop">Stop</button></div></div>`
    : p.image
    ? `<a href="${media(p.image)}" target="_blank" rel="noopener"><img class="pimg" src="${media(p.image)}" alt="The image of this post"></a>`
    : k === 'none' ? '' : `<div class="pimg none"><p>No image yet</p></div>`;
  const ed = !open || p.making
    ? ''
    : k === 'design'
    ? `<div class="pair"><label class="f"><span>Layout</span><select data-card="layout">` +
      `${Object.entries(LAY).map(([v, t]) => `<option value="${v}" ${v === c.layout ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
    <label class="f"><span>Colours</span><select data-card="look"><option value="brand">Brand colours</option>` +
      `<option value="reversed" ${p.look === 'reversed' ? 'selected' : ''}>Swapped</option></select></label></div>
    <label class="f"><span>${c.layout === 'number' ? 'The number' : c.layout === 'quote' ? 'The quote' : 'Title'}</span>` +
      `<textarea data-card="title" dir="auto" maxlength="300" class="low">${esc(c.title)}</textarea>` +
      `<span class="small dim hint">Put *stars* around words to give them the accent colour.</span></label>
    ${c.layout === 'list'
          ? `<label class="f"><span>Items, one per line</span><textarea data-card="items" dir="auto">${esc(c.items.join('\n'))}</textarea></label>`
          : `<label class="f"><span>${c.layout === 'quote' ? 'Who said it (optional)' : 'Text'}</span>` +
            `<textarea data-card="text" dir="auto" maxlength="500" class="low">${esc(c.text)}</textarea></label>`}
    <p id="stale" class="small s-failed" ${p.stale ? '' : 'hidden'}>The image does not show your last changes yet.</p>` +
      `<button class="btn full" data-act="imgmake">${p.image ? 'Update image' : 'Make the image'}</button>`
    : k === 'ai'
    ? (p.can
        ? `<label class="f"><span>What the picture shows</span><textarea data-card="picture" dir="auto" maxlength="2000">${esc(p.picture)}</textarea></label>` +
          `<p id="stale" class="small s-failed" ${p.stale ? '' : 'hidden'}>The image does not show your last changes yet.</p>` +
          `<button class="btn full" data-act="imgmake">${p.image ? 'Make another picture' : 'Make the picture'}</button>` +
          `<p class="small dim" style="margin-top:8px">Look at it closely before you post. Turn on the platform’s label for AI content when it asks for one.` +
          `</p>`
        : `<p>${CANT}</p><p style="margin-top:10px"><a class="link" href="#/settings">Open Settings</a></p>`)
    : k === 'own'
    ? `<button class="btn full" data-act="imgpick">${p.image ? 'Choose another image' : 'Choose an image'}</button>` +
      `<p class="small dim" style="margin-top:8px">JPG, PNG or WebP, up to 25 MB. Upright pictures, 4:5, fit all four platforms.</p>` +
      `<input type="file" id="pfile" accept=".jpg,.jpeg,.png,.webp" hidden>`
    : '<p class="small dim">This post is text only.</p>';
  return `<section class="pimage"><h2>Image</h2>` +
    `${open
        ? `<label class="f"><span class="sr">Kind of image</span><select data-act2="kind" ${p.making ? 'disabled' : ''}>` +
          `${Object.entries(IMG).filter(([v]) => v !== 'none' || !p.platforms.some(x => NEEDS.includes(x)))
              .map(([v, t]) => `<option value="${v}" ${v === k ? 'selected' : ''}>${t}</option>`)
              .join('')}` +
          `</select></label>`
        : ''}
  ${p.error ? `<p class="s-failed" role="alert" style="margin-bottom:12px">${esc(p.error)}</p>` : ''}${pic}${ed}` +
    `${p.image && !p.making
        ? `<p class="small" style="margin-top:10px"><a class="link" href="${media(p.image)}" download>Download the image</a></p>`
        : !open && k === 'none' ? '<p class="dim">This post is text only.</p>' : ''}` +
    `</section>`;
}

const before = () => data.before?.length
  ? `<details class="before"><summary>What you talked about</summary>${data.before.map(m => `<p class="m ${m.role}" dir="auto">${esc(m.text)}</p>`).join('')}` +
    `</details>`
  : '';

function postPage() {
  const d = data, p = d.post, done = d.stage > 0, has = d.pieces.length > 0;
  const head = `<header class="top"><div><a class="link dim" href="#/posts">Back to posts</a></div><h1 dir="auto">${esc(d.title)}</h1><p class="small dim">` +
    `<bdi dir="ltr">${esc(d.id)}</bdi></p>` +
    `${p.source.url
        ? `<p class="small"><span>Source:</span> <a class="link" href="${esc(p.source.url)}" target="_blank" rel="noopener"><bdi>` +
          `${esc(p.source.name || new URL(p.source.url).hostname)}</bdi></a></p>`
        : ''}` +
    `</header>${failed()}`;
  const remove = d.posts.length || busy() ? '' : '<p style="margin-top:26px"><button class="link small dim" data-act="postdrop">Remove this post</button></p>';
  if (busy()) return head + working();
  if (!has) return `${head}<div class="body wide"><div><h2>No texts yet</h2><p class="lead" dir="auto">${esc(d.note)}</p>${remove}</div></div>`;
  return `${head}<div class="body postp"><div>` +
    `${done
        ? '<h2>Post it</h2><p class="lead">Choose a platform, then press Autofill. <span id="saved" role="status"></span></p>'
        : '<h2>Text for each platform</h2><p class="dim">Each platform has its own text. Changing one does not change the others. <span id="saved" ' +
          'role="status"></span></p>'}` +
    `${texts(done)}${done ? '' : `<div class="askpost">${before()}${ask('For example: make it shorter and more personal')}</div>`}${remove}</div>` +
    `${imagePanel()}</div>
  ${done
        ? bar('This post is approved.', '<button class="btn" data-act="postback">Go back to editing</button>')
        : bar('Check the texts and the image. Nothing is posted yet.', '<button class="btn main" data-act="postok">Approve post</button>')}`;
}

const PV = () => '/api/posts/' + encodeURIComponent(data.id);
const cardBody = () => ({ card: data.post.card, look: data.post.look, picture: data.post.picture });

async function approvePost(v, anyway) {
  await api('POST', V() + '/approve', { stage: 0, v, anyway });
  $('#dlg').close();
  scrollTo(0, 0);
  await go();
}

Object.assign(A, {
  postok: async () => {
    await flush();
    const v = data.pack_v;  // the version on screen: a newer one is never approved unseen
    await go();  // only the app knows whether the picture is out of date
    if (data?.post?.kind === 'ai' && data.post.stale)
      return dlg(`<h2 id="dlgt">Approve this picture?</h2><p>The picture was not made from your latest description. A new picture costs again.</p>` +
          `<div class="acts">${cancelBtn}<button class="btn main" data-act="postok2" data-k="${v}">Approve anyway</button></div>`);
    await approvePost(v);
  },
  postok2: d => approvePost(+d.k, true),
  postback: async () => {
    await flush();
    await api('POST', V() + '/back', { stage: 0 });
    scrollTo(0, 0);
    await go();
  },
  postdrop: () =>
    dlg(`<h2 id="dlgt">Remove this post?</h2><p>It leaves your lists. Its files stay in the brand’s folder.</p><div class="acts">${cancelBtn}` +
        `<button class="btn main" data-act="postdrop2">Remove</button></div>`),
  postdrop2: async () => {
    await flush();
    await api('DELETE', V());
    $('#dlg').close();
    open('posts');
  },
  imgmake: async () => {
    await flush();
    await api('PUT', PV() + '/image', cardBody());
    await api('POST', PV() + '/image');
    document.activeElement?.blur();
    await go();
  },
  imgstop: async () => {
    await api('POST', PV() + '/image/stop');
    await go();
  },
  imgpick: () => $('#pfile').click(),
});

document.addEventListener('input', e => {
  const t = e.target, k = t.dataset.card;
  if (!k || t.tagName === 'SELECT') return;
  const p = data.post, id = PV();
  if (k === 'picture') p.picture = t.value;
  else p.card[k] = k === 'items' ? t.value.split('\n') : t.value;
  if ($('#stale') && p.image) $('#stale').hidden = false;
  const body = cardBody();
  later(() => api('PUT', id + '/image', body));
});

document.addEventListener('change', async e => {
  const t = e.target;
  try {
    if (t.dataset.card && t.tagName === 'SELECT') {
      await flush();
      if (t.dataset.card === 'look') data.post.look = t.value;
      else data.post.card.layout = t.value;
      await api('PUT', PV() + '/image', cardBody());
      t.blur();
      await go();
    }
    if (t.dataset.act2 === 'kind') {
      await flush();
      const had = data.post.kind;
      data.post.kind = t.value;
      try {
        await api('PUT', PV() + '/image', { kind: t.value });
      } catch (x) {
        data.post.kind = had;
        t.value = had;
        throw x;
      }
      t.blur();
      await go();
      if (data.post.kind === 'design' && !data.post.image && data.post.card.title) await A.imgmake();
    }
    if (t.id === 'pfile' && t.files[0]) {
      await sendPicture(PV() + '/picture', t.files[0]);
      await go();
    }
  } catch (x) {
    toast(x.message);
  }
});
