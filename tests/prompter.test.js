// One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
// node --test   The teleprompter must find the place in the script from what the speech service heard.
const { test } = require('node:test'), eq = require('node:assert').strictEqual;
const F = require('../app/web/js/follow.js');
/* reads what was heard, piece by piece, and gives the line (from 1) after each piece. A piece grows word by word, like the live results do. */
function read(lines, lang, pieces) {
  const said = lines.map(l => F.words(l, lang)), out = [];
  const line = at => { let i = 0, e = 0; for (const l of said) { e += l.length; if (at < e) break; i++; } return Math.min(i, said.length - 1) + 1; };
  let base = 0;
  for (const p of pieces) { const w = F.words(p, lang); for (let i = 1; i <= w.length; i++) F.follow(said, base, w.slice(0, i)); base = F.follow(said, base, w); out.push(line(base)); }
  return out.join(' ');
}
const EN = ['Everyone tells you to buy ten pans this year.', 'You only need one, and it is already in your kitchen.', 'Let me show you how it works with a real loaf.', 'First, warm the oven and wait ten minutes.', 'That is it, follow for the next part.'];
const AR = ['كل أسبوع منجرّب وصفة جديدة للخبز الأبيض', 'بس العجينة ما بدها غير أربع مكونات سهلة', 'اكتبها على كلود كود، واحفظها بالمطبخ', 'خلينا نشوف كيف بتصير القشرة ذهبية', 'وبالآخر اترك الرغيف يبرد نص ساعة'];

test('moves on when a line is finished', () => eq(read(EN, 'en-US', EN), '2 3 4 5 5'));
test('stays while the line is being read', () => eq(read(EN, 'en-US', ['everyone tells you to', 'buy ten']), '1 1'));
test('several lines in one breath', () => eq(read(EN, 'en-US', [EN.slice(0, 3).join(' ')]), '4'));
test('misheard and missing words', () => eq(read(EN, 'en-US', ['every one tell you to buy 10 pans this ear', 'you only need won and its already in your kitchen']), '2 3'));
test('words that are not in the script do not move it', () => eq(read(EN, 'en-US', ['everyone tells you', 'sorry wait my phone is ringing give me a second', 'to buy ten pans this year']), '1 1 2'));
test('a line read again goes back', () => eq(read(EN, 'en-US', [EN[0], EN[1], 'you only need one', EN[1]]), '2 3 2 3'));
test('a line left out', () => eq(read(EN, 'en-US', [EN[0], EN[2]]), '2 4'));
test('Arabic', () => eq(read(AR, 'ar-JO', AR), '2 3 4 5 5'));
test('Arabic written another way by the service', () => eq(read(AR, 'ar-JO', ['كل اسبوع منجرب وصفه جديده للخبز الابيض', 'بس العجينه ما بدها غير اربع مكونات سهله', 'اكتبها على Claude Code واحفضها بالمطبخ', 'خلينا نشوف كيف بتصير القشره دهبية']), '2 3 4 5'));
test('an English name at the end of an Arabic line', () => eq(read(['اليوم رح نحكي عن أداة اسمها أوبن كود', 'وهي مجانية بالكامل'], 'ar-JO', ['اليوم رح نحكي عن أداة اسمها OpenCode AI']), '2'));
test('English words heard in English letters', () => {
  const same = (a, b) => F.same(F.words(a, 'ar')[0], F.words(b, 'ar')[0]);
  for (const [a, b] of [['سكيلز', 'skills'], ['سكلز', 'Skills'], ['كلود', 'Claude'], ['كود', 'code'], ['السكيلز', 'skills'], ['ديزاين', 'design'], ['بلجن', 'plugin'], ['كيرسر', 'Cursor']]) eq(same(a, b), true, a + ' ' + b);
  for (const [a, b] of [['كلود', 'code'], ['بس', 'the'], ['كل', 'skills'], ['ما', 'me']]) eq(same(a, b), false, a + ' ' + b);
});
test('vowel marks do not matter', () => eq(F.same(F.words('مُحَمَّد')[0], F.words('محمد')[0]), true));
test('Thai, written without spaces', () => eq(read(['วันนี้เราจะมาพูดถึงเครื่องมือใหม่', 'มันช่วยให้คุณทำงานเร็วขึ้น'], 'th-TH', ['วันนี้เราจะมาพูดถึงเครื่องมือใหม่']), '2'));
test('Malay', () => eq(read(['Hari ini saya tunjuk satu alat percuma', 'Ia menjimatkan masa anda'], 'ms-MY', ['hari ini saya tunjuk satu alat percuma']), '2'));
test('a long script is quick', () => { const long = Array.from({ length: 300 }, (_, i) => `line number ${i} says something about topic ${i * 7}`), t = Date.now(); read(long, 'en-US', long.slice(0, 40)); eq(Date.now() - t < 4000, true); });
