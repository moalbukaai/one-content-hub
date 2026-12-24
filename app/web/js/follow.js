// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
'use strict';

/* Finds the place in a script from the words the speech service heard. No page code in here: tests/ runs it alone.
   Gives: Follow (words, same, follow). */
const Follow = (() => {
  const plain = s => s.normalize('NFKD').toLowerCase()
    .replace(/[\u0300-\u036f\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]/g, '')  // accents, Arabic vowel marks, stretching
    .replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
    .replace(/[٠-٩]/g, d => d.charCodeAt(0) - 0x660);
  function words(text, lang) {
    const t = plain(text);
    if (/[\u0e00-\u0eff\u1780-\u17ff\u1000-\u109f\u3040-\u30ff\u4e00-\u9fff]/.test(t) && globalThis.Intl?.Segmenter)  // written without spaces
      return [...new Intl.Segmenter(lang, { granularity: 'word' }).segment(t)].filter(x => x.isWordLike).map(x => x.segment);
    return t.replace(/['’]/g, '').match(/[\p{L}\p{N}\p{M}]+/gu) || [];
  }
  function apart(a, b, max) {  // how many letters differ, up to max
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let row = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const next = [i];
      for (let j = 1; j <= b.length; j++) next[j] = Math.min(next[j - 1] + 1, row[j] + 1, row[j - 1] + (a[i - 1] !== b[j - 1]));
      row = next;
    }
    return row[b.length];
  }
  const bare = w => w.replace(/^(?:[وفبلك]?ال|لل|[وفبل](?=..))/, '');  // Arabic "the", "and", "with" are often heard differently
  function same(a, b) {
    if (a === b) return true;
    if ((arabic(a) && latin(b)) || (latin(a) && arabic(b))) return across(a, b);
    const n = Math.min(a.length, b.length);
    if (n >= 4 && apart(a, b, n >= 8 ? 2 : 1) <= (n >= 8 ? 2 : 1)) return true;
    const x = bare(a), y = bare(b);
    return x.length >= 3 && x === y;
  }
  /* The same word in two alphabets: كلود and Claude, سكيلز and skills. Compared by their consonants only. */
  const AR = { ب: 'b', پ: 'b', ت: 't', ط: 't', ث: 's', س: 's', ص: 's', ز: 's', ذ: 's', ظ: 's', ج: 'j', غ: 'j', گ: 'j', چ: 'x', ش: 'x', ح: 'h', ه: 'h', خ: 'h',
    د: 'd', ض: 'd', ر: 'r', ف: 'f', ڤ: 'f', ق: 'k', ك: 'k', ل: 'l', م: 'm', ن: 'n' };
  const EN = { b: 'b', p: 'b', t: 't', s: 's', z: 's', j: 'j', g: 'j', d: 'd', r: 'r', f: 'f', v: 'f', k: 'k', c: 'k', q: 'k', l: 'l', m: 'm', n: 'n', h: 'h' };
  const arabic = w => /[\u0600-\u06ff]/.test(w), latin = w => /^[a-z]+$/.test(w);
  const bones = w => (arabic(w)
    ? [...w].map(c => AR[c] || '').join('')
    : w.replace(/sh|ch/g, '#').replace(/gn/g, 'n').replace(/ph/g, 'f').replace(/ck/g, 'k').replace(/c(?=[eiy])/g, 's').replace(/x/g, 'ks')
      .replace(/[^#]/g, c => EN[c] || '').replace(/#/g, 'x')).replace(/(.)\1+/g, '$1');
  const across = (a, b) => {
    if (latin(a)) [a, b] = [b, a];
    const y = bones(b);
    return [a, bare(a)].some(w => {
      const x = bones(w);
      return x.length >= 2 && (x === y || (x.length >= 4 && y.length >= 4 && apart(x, y, 1) <= 1));
    });
  };
  const NEAR = 8, FAR = 40;
  /* script: all words in order. at: the next word to be read. heard: what was said since then. Returns the new place
     and how many words were heard after the last one that fitted. */
  function track(script, at, heard) {
    const run = (s, h, n) => {
      for (let i = 0; i < n; i++) if (s + i >= script.length || h + i >= heard.length || !same(script[s + i], heard[h + i])) return false;
      return true;
    };
    let tail = 0;
    for (let h = 0; h < heard.length; h++) {
      let to = -1;
      for (let d = 0; d <= NEAR && to < 0; d++) {
        const s = at + d;
        if (s >= script.length) break;
        if (d < 2 ? run(s, h, 1) : run(s, h, 2) || (d < 5 && heard[h].length >= 5 && run(s, h, 1))) to = s;
      }
      // a jump, forwards or back to read a line again, needs three words in a row
      for (let d = 1; d <= FAR && to < 0; d++) {
        if (run(at + NEAR + d, h, 3)) to = at + NEAR + d;
        else if (at - d >= 0 && run(at - d, h, 3)) to = at - d;
      }
      if (to >= 0) {
        at = to + 1;
        tail = 0;
      } else tail++;
    }
    return [at, tail];
  }
  /* said: the words of each line. The last words of a line are often names or terms the service writes differently,
     so a line also counts as finished when as many words were heard as it had left. */
  function follow(said, at, heard) {
    let [to, tail] = track(said.flat(), at, heard), end = 0;
    for (const l of said) {
      end += l.length;
      if (to >= end) continue;
      const left = end - to;
      if (tail >= left && left <= Math.max(1, Math.floor(l.length * .34)) && left < l.length) to = end;
      break;
    }
    return to;
  }
  return { words, same, follow };
})();

if (typeof module !== 'undefined') module.exports = Follow;
