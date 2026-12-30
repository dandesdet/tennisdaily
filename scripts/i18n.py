"""Three languages on the generated pages, the same way as on index.html.

Text sits in <span data-ru>…</span><span data-uz>…</span><span data-en>…</span>; CSS shows the spans of html[lang].
The chosen language is stored in localStorage 'td-lang' (as on the main page, default Uzbek) and applies to every page.
"""
import json
import re
from html import escape, unescape
from pathlib import Path

from typo import nb, nb_html

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("ru", "uz", "en")

# Same rule as index.html: a span is shown only in its own language. Buttons look like .langs on the main page.
CSS = ('html:not([lang="uz"]) [data-uz],html:not([lang="en"]) [data-en],html[lang="uz"] [data-ru],html[lang="en"] [data-ru]{display:none!important}'
       ".langs{display:flex;gap:4px}"
       ".langs button{min-width:44px;min-height:44px;border:0;background:none;font:600 16px 'Golos Text',sans-serif;color:var(--muted);padding:6px 12px;"
       "border-radius:999px;corner-shape:squircle;cursor:pointer;transition:background .15s,color .15s}"
       ".langs button:hover{color:var(--ink);background:var(--soft)}.langs button:active{transform:scale(.96)}"
       '.langs button[aria-pressed="true"]{background:var(--ink);color:#fff}'
       "@media(max-width:520px){.langs{gap:0}.langs button{min-width:40px;padding:6px 8px}}")


def L(ru, uz=None, en=None):
    """Ready HTML in three languages; a missing translation falls back to Russian."""
    uz = ru if uz is None else uz
    en = ru if en is None else en
    ru, uz, en = (nb_html(str(x)) for x in (ru, uz, en))
    if ru == uz == en:
        return ru
    return f"<span data-ru>{ru}</span><span data-uz>{uz}</span><span data-en>{en}</span>"


def esc(x):
    return escape(nb(str(x or "")), quote=True)


def Le(ru, uz=None, en=None):
    """Plain text in three languages (escaped, with non-breaking spaces)."""
    return L(esc(ru), None if uz is None else esc(uz), None if en is None else esc(en))


def Lt(t):
    """A [ru, uz, en] list (as in COURTS, COACHES, CLUBS) as plain text."""
    t = list(t) + [None] * (3 - len(t))
    return Le(t[0], t[1] or None, t[2] or None)


def attr(**langs):
    """data-l attribute: the page script sets these attributes for the chosen language (placeholder, aria-label…)."""
    data = json.dumps({k.replace("_", "-"): v for k, v in langs.items()}, ensure_ascii=False)
    return " data-l='" + escape(data, quote=False).replace("'", "&#39;") + "'"


def alt3(ru, uz=None, en=None):
    """alt of a picture in three languages."""
    uz, en = uz or ru, en or ru
    return f' alt="{escape(str(ru), quote=True)}"' + ("" if ru == uz == en else attr(alt=[ru, uz, en]))


def ld_json(d):
    """Schema.org block. Names come from other sites (PlayOn, MatchBall): «</script>» in the data must not close the tag."""
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def head_script(titles):
    """In <head> right after <title>: the language is set before the page is drawn, so nothing flickers; the title follows it."""
    t = json.dumps(dict(zip(LANGS, titles)), ensure_ascii=False).replace("</", "<\\/")
    return ("<script>{const A=['uz','ru','en'],T=" + t + ";let l;try{l=localStorage.getItem('td-lang')}catch(e){}"
            "const q=new URLSearchParams(location.search).get('lang');if(A.includes(q)){l=q;try{localStorage.setItem('td-lang',q)}catch(e){}}"
            "if(!A.includes(l))l='uz';document.documentElement.lang=l;window.TD_T=T;document.title=T[l]}</script>")


LANG_BUTTONS = ('<div class="langs" role="group" aria-label="Til / Язык / Language">'
                '<button type="button" data-set="uz">UZ</button><button type="button" data-set="ru">RU</button><button type="button" data-set="en">EN</button></div>')

# Switch: as set() on the main page — remembers the choice, updates the title, data-l attributes and JS-built text ('langchange').
SWITCH_JS = ("<script>{const A=['ru','uz','en'],s=(l,save)=>{document.documentElement.lang=l;if(save)try{localStorage.setItem('td-lang',l)}catch(e){}"
             "document.querySelectorAll('.langs [data-set]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.set===l));"
             "if(window.TD_T)document.title=TD_T[l];"
             "document.querySelectorAll('[data-l]').forEach(e=>{const m=JSON.parse(e.dataset.l);for(const a in m)e.setAttribute(a,m[a][A.indexOf(l)]??m[a][0])});"
             "document.dispatchEvent(new Event('langchange'))};"
             "document.querySelectorAll('.langs [data-set]').forEach(b=>{b.setAttribute('aria-pressed',b.dataset.set===document.documentElement.lang);b.onclick=()=>s(b.dataset.set,1)});"
             "document.addEventListener('DOMContentLoaded',()=>s(document.documentElement.lang))}</script>")

# Client side: the current language index and a picker for [ru, uz, en] arrays.
JS_LANG = "const LI=()=>Math.max(0,['ru','uz','en'].indexOf(document.documentElement.lang)),TX=a=>Array.isArray(a)?(a[LI()]??a[0]):a;"


# ---------- names: Russian Cyrillic → Uzbek Latin and English ----------
_UZ = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l",
       "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh",
       "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o‘", "қ": "q", "ғ": "g‘", "ҳ": "h"}
_EN = {**_UZ, "ж": "zh", "х": "kh", "ы": "y", "щ": "shch", "ў": "u", "ғ": "gh"}


def _tr(s, table):
    out = []
    for i, ch in enumerate(s):
        low = ch.lower()
        if low not in table:
            out.append(ch)
            continue
        r = table[low]
        # «е» at the start of a word or after a vowel sounds «ye»: Ергашев → Yergashev
        if low == "е" and (i == 0 or not s[i - 1].isalpha() or s[i - 1].lower() in "аеёиоуыэюяъь"):
            r = "ye"
        if ch.isupper() and r:
            nxt = s[i + 1] if i + 1 < len(s) else ""
            r = r.upper() if (nxt.isupper() and len(r) > 1) else r[0].upper() + r[1:]
        out.append(r)
    return "".join(out)


def translit(s):
    """(uz, en) spelling of a name written in Cyrillic; Latin names stay as they are."""
    if not re.search("[А-Яа-яЁё]", s or ""):
        return s, s
    return _tr(s, _UZ), _tr(s, _EN)


def _memory():
    """Pairs already translated on the main page: <span data-ru>…</span><span data-uz>…</span><span data-en>…</span>."""
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    clean = lambda x: unescape(x).replace(" ", " ").strip()
    tm = {}
    for ru, uz, en in re.findall(r"<span data-ru>([^<>]{2,80})</span><span data-uz>([^<>]{1,80})</span><span data-en>([^<>]{1,80})</span>", html):
        ru, uz, en = clean(ru), clean(uz), clean(en)
        tm.setdefault(ru, (uz, en))
        # «Имя / Имя» and «Имя · Имя»: each name on its own, so a player found in a pair is spelled the same alone
        for sep in (" / ", " · "):
            parts = [x.split(sep) for x in (ru, uz, en)]
            if len(parts[0]) > 1 and len(set(map(len, parts))) == 1:
                for r, u, e in zip(*parts):
                    tm.setdefault(r.strip(), (u.strip(), e.strip()))
    return tm


TM = _memory()


def name3(ru):
    """A person's name in three spellings: the main page's own spelling when it has one, else transliteration."""
    ru = (ru or "").strip()
    if ru in TM:
        return (ru, *TM[ru])
    return (ru, *translit(ru))


def name_html(ru):
    return Le(*name3(ru))


# Chrome ждет с первой отрисовкой, пока не разобран первый экран: иначе фото некуда перелетать (scripts/coach-open.js)
FIRST = '\n<link rel="expect" href="#first" blocking="render">'
