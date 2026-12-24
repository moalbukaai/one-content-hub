# One Content Hub. Copyright (c) 2026 Mohamad Albukaai, https://mohamadalbukaai.com. See LICENSE.
"""Search across titles, notes, scripts, subtitles and captions, in Arabic and English at once.

Every word is indexed as written (normalized) and without Arabic prefixes. A typed word also finds the same
word in the other alphabet («توكن» and "token"), words with the same meaning (SAME), and, if nothing matches, close spellings.
"""
import difflib
import functools
import hashlib
import json
import re

import db

WORD = re.compile(r"[^\W_]+", re.U)
AR = dict(zip("بتثجحخدذرزسشصضطظغفقكلمنهپڤگچ", "bttjhkddrssSsdtdjfkklmnhbfjS"))
LAT = {"b": "b", "p": "b", "t": "t", "j": "j", "g": "j", "h": "h", "k": "k", "q": "k", "d": "d", "r": "r", "z": "s", "s": "s",
       "f": "f", "v": "f", "l": "l", "m": "m", "n": "n", "x": "ks"}
PREFIX = ("وال", "بال", "فال", "كال", "لل", "ال", "و", "ب", "ل", "ف")
# Same meaning, different word. Normalized spelling.
SAME = [set(x.split()) for x in (
    "ai ذكاء اصطناعي", "free مجاني مجانا", "story قصه", "website site موقع مواقع", "app application تطبيق", "news اخبار",
    "learn learning تعلم", "job work شغل عمل وظيفه", "restaurant مطعم مطاعم", "company companies شركه شركات", "data بيانات",
    "price cost سعر كلفه تكلفه", "security امان", "arabic عربي", "video videos فيديو فيديوهات")]


LONG = {"و": "ouw", "ي": "iey", "ا": "aeou"}  # an Arabic long vowel must meet one of these in the Latin word


@functools.lru_cache(50000)
def sound(w):
    """(consonants, vowels around them). «توكن» and "token" share t-k-n; the vowels tell «تكون» and «تقني» apart."""
    latin = bool(re.search(r"[a-z]", w))
    if latin:
        w = re.sub(r"c(?=[eiy])", "s", re.sub("tion", "Sn", re.sub(r"sh|ch", "S", w.replace("ph", "f").replace("ck", "k")))).replace("x", "ks")
    cons, gaps = "", [""]
    for c in w:
        k = ("S" if c == "S" else "k" if c == "c" else LAT.get(c, "")) if latin else AR.get(c, "")
        if not k:
            gaps[-1] += c
        elif not (cons and cons[-1] == k and not gaps[-1]):  # doubled letters count once
            cons += k
            gaps.append("")
    return cons, tuple(gaps), latin


def alike(a, b):
    """Same word written in the other alphabet?"""
    x, y = sound(a), sound(b)
    if x[0] != y[0] or len(x[0]) < 3 or x[2] == y[2]:
        return False
    ar, la = (y, x) if x[2] else (x, y)
    last = len(ar[1]) - 1
    for n, (g, l) in enumerate(zip(ar[1], la[1])):
        need = [LONG[c] for c in g if c in LONG and not (n == last and c == "ا")]
        if n and need and not any(set(v) & set(l) for v in need):
            return False
    return True


def bare(w):
    for p in PREFIX:
        if w.startswith(p) and len(w) - len(p) >= 3:
            return w[len(p):]
    return w


def words(text):
    return WORD.findall(db.norm(text))


def forms(w):
    return {w, bare(w)}


def known():
    return [r["term"] for r in db.rows("SELECT DISTINCT term FROM terms")]


def across(w, terms):
    """Indexed words that are this word in the other alphabet."""
    return {t for t in terms if alike(w, t) or alike(bare(w), t)}


def sources(video):
    """(where, text) pairs, in the order a match should be shown."""
    v = db.one("SELECT title, note, spoken FROM videos WHERE id=?", video)
    if not v:
        return []
    out = [("title", v["title"]), ("notes", v["note"])]
    s = db.one("SELECT lines FROM scripts WHERE video=? ORDER BY v DESC LIMIT 1", video)
    out += [("script", re.sub(r"</?u>", "", x)) for x in (json.loads(s["lines"]) if s else [])]
    for c in db.rows("SELECT platform, data FROM copy WHERE video=? ORDER BY ord", video):
        d = json.loads(c["data"])
        out += [("captions", line) for k in ("title", "text", "hash", "tags", "pin") for line in str(d.get(k) or "").splitlines() if line.strip()]
    return out + [("subtitles", x) for x in v["spoken"].splitlines()]


def index(video):
    src = sources(video) + [("id", video)]
    mark = hashlib.sha1("\n".join(t for _, t in src).encode()).hexdigest()
    with db.tx() as c:
        if (db.one("SELECT search FROM videos WHERE id=?", video) or {}).get("search") == mark:
            return
        terms = {f for _, t in src for w in words(t) for f in forms(w)}
        c.execute("DELETE FROM terms WHERE video=?", (video,))
        c.executemany("INSERT OR IGNORE INTO terms VALUES(?,?)", [(t, video) for t in terms])
        c.execute("UPDATE videos SET search=? WHERE id=?", (mark, video))


db.indexer = index  # db.touch() keeps the search words current; db.py cannot import this module, which imports it


def options(w, terms):
    """What one typed word may match: (prefixes, exact terms)."""
    same = {x for g in SAME if w in g or bare(w) in g for x in g}
    exact = across(w, terms) | same | {bare(x) for x in same}
    return {w, bare(w)}, exact


def clause(w, terms):
    pre, exact = options(w, terms)
    sql, args = [], []
    for p in pre:
        sql.append("(term>=? AND term<?)")
        args += [p, p + "\U0010ffff"]
    if exact:
        sql.append(f"term IN ({','.join('?' * len(exact))})")
        args += sorted(exact)
    return " OR ".join(sql), args


def where(q):
    """SQL condition for the whole query; every word must match. Misspelled words fall back to the closest known word."""
    out, args, used, terms = [], [], [], known()
    for w in words(q)[:8]:
        s, a = clause(w, terms)
        if len(w) >= 4 and not db.one(f"SELECT 1 FROM terms WHERE {s} LIMIT 1", *a):
            near = difflib.get_close_matches(w, terms, 1, .75)
            if near:
                w = near[0]
                s, a = clause(w, terms)
        used.append(w)
        out.append(f"id IN (SELECT video FROM terms WHERE {s})")
        args += a
    return out, args, used


def found(video, used, terms):
    """The first line that shows why this video matched, unless it is the title itself."""
    opts = [options(w, terms) for w in used]
    best = None
    for place, text in sources(video):
        fs = [forms(w) for w in words(text)]
        hit = sum(any(any(x.startswith(p) for x in f for p in pre) or f & exact for f in fs) for pre, exact in opts)
        if hit and (best is None or hit > best[0]):
            best = (hit, place, text)
            if hit == len(opts):
                break
    return {"in": best[1], "text": best[2][:180]} if best and best[1] != "title" else None
