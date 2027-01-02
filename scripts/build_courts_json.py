"""Build courts.json, courts/<id>/ pages (old court/<id>/ forward to them), the /courts/ landing page, sitemap.xml and robots.txt from COURTS in index.html.

The Telegram location bot reads https://tennisdaily.uz/courts.json, so the site
stays the single source of court coordinates. Run after editing COURTS:
    python3 scripts/build_courts_json.py
Requires Node.js (used to evaluate the COURTS literal) and Pillow (preview images).
"""

import datetime
import json
import math
import hashlib
import re
import subprocess
from urllib.parse import quote
from html import escape
from PIL import Image, ImageOps
from typo import nb, nb_html
from i18n import FIRST, L, Le, Lt, alt3, attr, head_script, ld_json, name3, LANG_BUTTONS, SWITCH_JS, JS_LANG, CSS as I18N_CSS
import fast_images
import cover_logo
import tournament_pages
import news_pages
cover_logo.sync_index()  # логотип на обложке ведет на клуб
from pathlib import Path

WJ = "\u2060"  # невидимый соединитель из typo.py: в описании для поисковиков не нужен

ROOT = Path(__file__).resolve().parents[1]
news_pages.sync_index(ROOT / "index.html")
html = (ROOT / "index.html").read_text(encoding="utf-8")
start = html.index("const COURTS = [")
end = html.index("\n];", start) + 3
literal = html[start:end].replace("const COURTS =", "", 1).rstrip(";")

raw = subprocess.run(
    ["node", "-e", f"process.stdout.write(JSON.stringify({literal}))"],
    capture_output=True, text=True, check=True,
).stdout
raw = json.dumps([c for c in json.loads(raw) if not c.get("hide")])  # hide:true — court is not shown anywhere

SITE = "https://tennisdaily.uz/"
_city = (ROOT / "scripts/city.js").read_text(encoding="utf-8")
CITIES = json.loads(_city[_city.index("const LIST = ") + 13:_city.index("\n  };") + 4])
COUNTRY = json.loads(_city[_city.index("const ALL = ") + 12:_city.index("};\n  const at =") + 1])


def city_of(c):
    """City of a court as in scripts/city.js: {"n": [ru, uz, en], "in": [ru, uz, en], "ll": [...]}."""
    return CITIES[c.get("city") or "tashkent"]


_ms = html.index("const MAP_STYLE = [")
MAP_STYLE = html[_ms + len("const MAP_STYLE = "):html.index("\n];", _ms) + 2]
# As MAP_STYLE_POI in index.html: landmarks, parks, places of worship and sports complexes stay visible; shops and cafes stay hidden.
MAP_STYLE_POI = MAP_STYLE[:-1] + "".join(f"  {{featureType: '{f}', stylers: [{{visibility: 'on'}}]}},\n" for f in ("poi.attraction", "poi.park", "poi.place_of_worship", "poi.sports_complex")) + "]"
# Google Maps labels in the reader's language (the page sets html[lang] before this runs).
GMAPS_LANG = "' + ({uz: 'uz', en: 'en'}[document.documentElement.lang] || 'ru') + '"
_BK_LINKS = ('<a href="https://playon.uz/korty-tashkent" rel="noopener">PlayOn</a>', '<a href="https://booking.playsport.uz/ru/clubs/tennis-padel-city?sport=tennis" rel="noopener">PlaySport</a>',
             '<a href="https://t.me/tennis_plusbot" rel="noopener">@tennis_plusbot</a>', '<a href="https://t.me/ace_club_courts_bot" rel="noopener">@ace_club_courts_bot</a>')
BOOK_HOW = ("Онлайн-бронь со свободным временем: {0} и {1} (Пахтакор), а также боты {2} и {3}. В остальных клубах бронь по телефону — номера в списке ниже.".format(*_BK_LINKS),
            "Bo‘sh vaqtni ko‘rsatadigan onlayn bron: {0} va {1} (Paxtakor), shuningdek {2} va {3} botlari. Boshqa klublarda bron telefon orqali — raqamlar quyidagi ro‘yxatda.".format(*_BK_LINKS),
            "Online booking with free slots: {0} and {1} (Pakhtakor), plus the bots {2} and {3}. Other clubs take bookings by phone; the numbers are in the list below.".format(*_BK_LINKS))
_ls = html.index("const LANDMARKS = [")
LANDMARKS = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[_ls + len("const LANDMARKS = "):html.index("\n];", _ls) + 2] + "))"],
                                      capture_output=True, text=True, check=True).stdout)
GMAPS_KEY = re.search(r"const GMAPS_KEY = '([^']+)'", html)[1]   # domain-restricted browser key, same as index.html


SURF = {"c": "грунт", "h": "хард", "k": "ковер", "p": "паркет", "x": ""}
KIND = {"o": "на улице", "r": "под навесом", "i": "в зале", "d": "под куполом"}
BK = {"playon": "PlayOn", "playsport": "PlaySport", "tg": "Telegram", "site": "Сайт", "resort": "Сайт санатория", "ig": "Instagram",
      "training": "Запись на тренировки", "photos": "Фото кортов"}
DAYS = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"]
SCHEMA_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
CSS = """@font-face{font-family:'Golos Text';font-weight:400;font-display:swap;src:url(/fonts/golos-text-cyrillic-400-normal.woff2) format('woff2');unicode-range:U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116}
@font-face{font-family:'Golos Text';font-weight:400;font-display:swap;src:url(/fonts/golos-text-latin-400-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Golos Text';font-weight:600;font-display:swap;src:url(/fonts/golos-text-cyrillic-600-normal.woff2) format('woff2');unicode-range:U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116}
@font-face{font-family:'Golos Text';font-weight:600;font-display:swap;src:url(/fonts/golos-text-latin-600-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
@font-face{font-family:'Literata';font-weight:200 900;font-display:swap;src:url(/fonts/literata-cyrillic-opsz-normal.woff2) format('woff2');unicode-range:U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116}
@font-face{font-family:'Literata';font-weight:200 900;font-display:swap;src:url(/fonts/literata-latin-opsz-normal.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
:root{--ink:#111;--muted:#4F4F4F;--line:#E4E4E0;--soft:#F4F4F0;--ball:#DCEB4C;--court:#1E4D3A;--clay:#B5432A;--r-card:24px;--r-img:24px;--r-inner:12px;--inset:8px;--r-nest:16px}
*{box-sizing:border-box}body{margin:0;font:400 16px/1.5 'Golos Text',-apple-system,sans-serif;color:var(--ink);background:#fff}
main{max-width:1240px;margin:0 auto;padding:20px 20px 64px}main.narrow{max-width:880px}a{color:var(--link)}a.ig{white-space:nowrap}a.ig::before{content:'';display:inline-block;width:18px;height:18px;margin-right:5px;vertical-align:-4px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.3' cy='1.07' r='1.2'%3E%3Cstop offset='0' stop-color='%23FFD776'/%3E%3Cstop offset='.25' stop-color='%23F3A554'/%3E%3Cstop offset='.5' stop-color='%23E1306C'/%3E%3Cstop offset='.8' stop-color='%23C13584'/%3E%3Cstop offset='1' stop-color='%235B51D8'/%3E%3C/radialGradient%3E%3C/defs%3E%3Crect width='24' height='24' rx='6.5' fill='url(%23g)'/%3E%3Crect x='5' y='5' width='14' height='14' rx='4.2' fill='none' stroke='%23fff' stroke-width='1.9'/%3E%3Ccircle cx='12' cy='12' r='3.3' fill='none' stroke='%23fff' stroke-width='1.9'/%3E%3Ccircle cx='16.4' cy='7.6' r='1.1' fill='%23fff'/%3E%3C/svg%3E") center/contain no-repeat}
.head{position:sticky;top:8px;z-index:20;margin-inline:-16px;padding-inline:16px;border-radius:var(--r-card);corner-shape:squircle;background:color-mix(in srgb,#fff 70%,transparent);-webkit-backdrop-filter:blur(20px) saturate(1.8);backdrop-filter:blur(20px) saturate(1.8);box-shadow:0 0 0 1px #0000000a,0 8px 28px #00000012;transition:transform .7s cubic-bezier(.22,1,.36,1),box-shadow .3s}.head .bar{border-bottom:0}.head.away{transform:translateY(calc(-100% - 16px));box-shadow:none}@media (prefers-reduced-motion:reduce){.head{transition:none}}
.bar{display:grid;grid-template-columns:auto minmax(0,1fr) auto;grid-template-areas:"logo nav r";align-items:center;gap:12px 16px;min-height:56px;padding-block:6px;border-bottom:1px solid var(--line);color:var(--muted)}
.bar .logo{grid-area:logo;justify-self:start}.bar-r{grid-area:r;justify-self:end}#today{white-space:nowrap}
@media(min-width:1521px){main .head{margin-inline:calc((100% - min(1320px, 100vw - 80px))/2 - 16px)}}
.bar.two{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"logo r" "nav nav";gap:6px 12px;padding-block:6px}.bar.two .section-nav{justify-self:stretch;padding-top:6px;border-top:1px solid var(--line)}.bar:not(:has(.section-nav)){grid-template-areas:"logo r"}
.bar .logo{font:500 26px/1 'Literata',Georgia,serif;color:var(--ink);text-decoration:none;letter-spacing:-.02em;white-space:nowrap}
.logo .i{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.logo .b{display:inline-block;width:.5em;height:.5em;border-radius:50%;background:var(--ball);vertical-align:.02em;margin:0 .02em;position:relative}
.logo .b::before,.logo .b::after{content:"";position:absolute;top:10%;bottom:10%;width:46%;border:.045em solid #fff;border-radius:50%}
.logo .b::before{left:-26%;border-left-color:transparent;border-top-color:transparent;border-bottom-color:transparent}
.logo .b::after{right:-26%;border-right-color:transparent;border-top-color:transparent;border-bottom-color:transparent}
.cempty{margin:16px 0 0;color:var(--muted)}
.cmap-wrap{isolation:isolate;position:relative}
.me-dot{position:relative;width:16px;height:16px;border-radius:50%;background:#2F6DB5;border:3px solid #fff;box-shadow:0 1px 4px #0005;transform:translate(-50%,-50%)}
.me-dot::after{content:"";position:absolute;inset:-3px;border-radius:50%;background:#2F6DB5;opacity:.5;animation:me-pulse 2s ease-out infinite;z-index:-1}
@keyframes me-pulse{from{transform:scale(1);opacity:.5}to{transform:scale(3.2);opacity:0}}
@media (prefers-reduced-motion:reduce){.me-dot::after{animation:none}}
.me-btn{max-width:calc(100% - 84px);text-align:left;position:absolute;right:12px;top:12px;z-index:500;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:8px 18px 8px 14px;border:0;border-radius:999px;corner-shape:squircle;background:var(--ball);color:var(--ink);font:600 15px 'Golos Text',sans-serif;cursor:pointer;box-shadow:0 0 0 1px #A9B82C inset,0 2px 8px #0003}
.me-btn svg{flex:none;width:18px;height:18px}
.me-btn:hover{filter:brightness(1.04)}.me-btn:active{transform:scale(.97)}
.langs{display:flex;gap:4px}.langs a{display:grid;place-items:center;min-width:44px;height:44px;border-radius:50%;color:var(--ink);font-weight:600;text-decoration:none}.langs a[aria-current]{background:var(--ink);color:#fff}
.section-nav{grid-area:nav;justify-self:center;max-width:100%;display:flex;gap:4px;overflow-x:auto}
.section-nav a{display:flex;align-items:center;justify-content:center;min-height:44px;padding:0 20px;border-radius:8px;font-weight:600;text-decoration:none;white-space:nowrap;color:var(--ink)}
.section-nav a:hover,.section-nav a[aria-current]{color:var(--court);background:#E1ECE4}
.tg-btn{display:inline-flex;align-items:center;gap:10px;height:56px;padding:0 28px 0 24px;margin:8px 0 0;border-radius:999px;corner-shape:squircle;background:var(--ball);color:var(--ink)!important;font:600 18px/1 'Golos Text',sans-serif;text-decoration:none;box-shadow:0 0 0 1px #A9B82C inset,0 6px 16px rgba(169,184,44,.35)}
.tg-btn svg{width:22px;height:22px}
@media(max-width:760px){.section-nav a{padding:0 14px}}@media(max-width:520px){.section-nav{gap:0;scrollbar-width:none}.section-nav::-webkit-scrollbar{display:none}.section-nav a{flex:1 0 auto;padding:0 4px;font-size:14px}}
h1{font:500 clamp(36px,6vw,64px)/1.05 'Literata',Georgia,serif;margin:32px 0 12px;letter-spacing:-.01em;overflow-wrap:break-word;hyphens:none}
h2{font:500 clamp(26px,3vw,36px)/1.15 'Literata',Georgia,serif;margin:48px 0 12px}
h3{font:500 22px/1.2 'Literata',Georgia,serif;margin:0 0 6px}h3 a{color:var(--ink);text-decoration:none}
.lead{font-size:18px;color:var(--muted);margin:0 0 24px;max-width:760px}
.closed{display:inline-block;margin:0 0 16px;padding:8px 16px;border-radius:999px;corner-shape:squircle;background:var(--ink);color:#fff;font-weight:600;font-size:18px}
.ph{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:var(--r-img);corner-shape:squircle}
dl{display:grid;grid-template-columns:minmax(120px,max-content) 1fr;gap:8px 20px;margin:20px 0}dt{color:var(--muted)}dd{margin:0}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:8px 18px;border-radius:999px;corner-shape:squircle;background:var(--ball);color:var(--ink);font-weight:600;text-decoration:none}
.btn:hover{background:#D0E03A}
.btn-alt{background:none;box-shadow:inset 0 0 0 1.5px var(--line)}.btn-alt:hover{background:var(--soft)}
.map{height:560px;border-radius:var(--r-img);corner-shape:squircle;background:var(--soft);z-index:0}
.lm{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px}.lm button{display:block;width:100%;height:100%;padding:0;border:0;border-radius:50%;background:none;cursor:zoom-in}
.lm img{width:100%;height:100%;object-fit:cover;border:2px solid #fff;border-radius:50%;box-shadow:0 1px 4px #0004;transition:transform .15s}
.map:not(.zoomed) .lm{width:24px;height:24px;margin:-12px 0 0 -12px}
@media(hover:hover){.lm:hover img{transform:scale(1.35)}}
.court-map-label{pointer-events:none;color:var(--ink)!important;font:600 12px 'Golos Text',sans-serif!important;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}
.court-preview{width:280px;max-width:100%;font:400 15px/1.4 'Golos Text',sans-serif}.court-preview>b{display:block;font:500 22px/1.2 'Literata',Georgia,serif;padding-right:32px}
.court-preview img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px;margin:10px 0 8px}.court-preview .more{font-weight:600;color:var(--link);text-decoration:none}
.court-marker-type{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 0}
.tg{display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:14px;background:var(--soft);border-radius:999px;corner-shape:squircle;padding:2px 10px 2px 8px}
.tg::before{content:'';width:8px;height:8px;border-radius:50%}.tg.c::before{background:#C2683A}.tg.h::before{background:#2F6DB5}.tg.k::before{background:#4F7A4A}.tg.p::before{background:#A98B3A}
dialog.lb{margin:auto;border:0;padding:0;background:none;max-width:min(1100px,94vw)}dialog.lb::backdrop{background:#000c}
dialog.lb img{display:block;max-width:100%;max-height:84vh;border-radius:12px}dialog.lb figcaption{color:#fff;font:600 16px 'Golos Text',sans-serif;margin-top:10px}
dialog.lb form{position:absolute;top:10px;right:10px}dialog.lb form button{width:44px;height:44px;border:0;border-radius:50%;background:#fffd;font-size:22px;cursor:pointer}
.lm span{position:absolute;left:50%;bottom:calc(100% + 3px);transform:translateX(-50%);font:600 13px 'Golos Text',sans-serif;white-space:nowrap;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff;opacity:0;transition:opacity .15s}
.lm:hover span,.map.zoomed .lm span{opacity:1}.lm[hidden]{display:none}
.court-marker{background:none;border:0}.court-dot{display:block;width:100%;height:100%;border:2px solid #fff;border-radius:50%;background:var(--c);box-shadow:0 1px 4px #0005}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0 0;color:var(--muted);font-size:14px}.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
.grid{list-style:none;padding:0;margin:0;display:grid}
.grid li{display:grid;align-content:start;gap:8px}.grid .ph{margin-bottom:8px}.grid p{margin:0;color:var(--muted)}.grid .meta{color:var(--ink)}
.grid .ph.none{display:block;background:var(--soft) url(/img/ball.png) center/40px no-repeat}
.club-logo{position:relative;aspect-ratio:16/9;border-radius:var(--r-img);corner-shape:squircle;overflow:hidden;isolation:isolate}
.club-logo::after{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;border-radius:inherit;background:rgba(17,17,17,.035);box-shadow:inset 0 0 0 1px rgba(17,17,17,.08)}
.club-logo img{position:absolute;inset:0;margin:auto;height:100%;width:auto;aspect-ratio:1}
.club-logo.logo-cover img{width:100%;height:100%;aspect-ratio:auto;object-fit:cover}.grid .club-logo{margin-bottom:8px}
.club-coaches{margin:48px 0 20px}.club-coaches+.grid{margin-bottom:40px}
.grid li.coach-glass{position:relative;display:flex;flex-direction:column;justify-content:flex-end;gap:0;aspect-ratio:2/3;--panel-inset:12px;padding:var(--panel-inset);overflow:hidden;border-radius:var(--r-card);corner-shape:squircle;isolation:isolate}.coach-glass .coach-bg{position:absolute;inset:0;z-index:-2;width:100%;height:100%;object-fit:cover}.coach-glass .coach-fill{z-index:-3;filter:blur(18px) saturate(110%);transform:scale(1.2)}.coach-glass .coach-fade{-webkit-mask-image:linear-gradient(#000 78%,transparent);mask-image:linear-gradient(#000 78%,transparent)}.coach-glass::before{content:'';position:absolute;inset:0;z-index:-1;background:linear-gradient(180deg,transparent 33%,rgba(0,0,0,.03) 50%,rgba(0,0,0,.27) 100%)}.coach-panel{display:grid;gap:4px;padding:14px;color:#fff;background:rgba(22,27,30,.6);-webkit-backdrop-filter:blur(23px) saturate(120%);backdrop-filter:blur(23px) saturate(120%);border:1px solid rgba(255,255,255,.27);border-radius:calc(var(--r-card) - var(--panel-inset));corner-shape:squircle}.grid .coach-glass p,.grid .coach-glass .meta{margin:0;color:#fff}.coach-glass .coach-rate{display:block;height:18px;line-height:18px;overflow:hidden;font-size:13px}.coach-glass .coach-rate b{color:#fff}.coach-glass .coach-rate .coach-n{position:relative;z-index:1;margin-left:4px;color:rgba(255,255,255,.72)}.coach-glass .coach-rate .coach-n:hover{color:#fff}.coach-glass h3{height:2.4em;margin:0;display:flex;align-items:flex-end;overflow:hidden;font-size:clamp(20px,1.8vw,26px);line-height:1.2;color:#fff}.coach-open,.coach-open:hover,.coach-open:visited{color:#fff;text-decoration:none}.coach-hit{position:absolute;inset:0;z-index:0;border-radius:var(--r-card);corner-shape:squircle}.coach-hit:focus-visible{outline:2px solid var(--ball);outline-offset:-3px}.coach-glass .coach-panel{position:relative;z-index:1;pointer-events:none}.coach-glass .coach-where{pointer-events:auto}.grid .coach-glass .coach-sub{height:3.2em;font:400 16px/1.6 'Golos Text',-apple-system,sans-serif;color:rgba(255,255,255,.8);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.coach-glass .coach-where{height:20px;line-height:20px;font-size:13px}.coach-glass .coach-where::before{background:#fff}.coach-glass .coach-where.none::before{display:none}.coach-glass .coach-where a{position:relative;z-index:1;color:#fff;text-decoration-color:rgba(255,255,255,.4)}.coach-glass .coach-where a:hover,.coach-glass .coach-where a:visited{color:#fff}.coach-glass .coach-where a:hover{text-decoration-color:#fff}.coach-bottom{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:52px;margin-top:4px;padding-top:10px;border-top:1px solid rgba(255,255,255,.22);font-size:13px;color:rgba(255,255,255,.82)}.coach-pill{margin-left:auto;display:inline-flex;align-items:center;min-height:40px;padding:8px 15px;border-radius:999px;corner-shape:squircle;background:#fff;color:var(--ink);font-weight:600;white-space:nowrap;transition:transform .2s}.coach-glass:hover .coach-pill{transform:translateY(-2px)}.grid .coach-add-li a.coach-add{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;aspect-ratio:2/3;padding:16px;border:1px dashed #c9c9c4;border-radius:var(--r-card);corner-shape:squircle;background:var(--soft);text-align:center}.coach-add-li .coach-add-ph{display:block;border:0;background:none;font-size:36px;line-height:1;color:#77766f}.coach-add-li .coach-add h3{margin:0}.coach-add-li .coach-add-btn{margin:0;white-space:nowrap}@media(max-width:759px){.grid li.coach-glass{--panel-inset:var(--inset)}.coach-panel{padding:10px}.coach-glass h3{font-size:17px}.coach-glass .coach-rate,.coach-glass .coach-where{font-size:12px}.grid .coach-glass .coach-sub,.coach-bottom{display:none}.coach-add-li .coach-add-btn{padding:6px 12px;font-size:14px;white-space:normal}.grid .coach-add-li a.coach-add{min-width:0;padding:12px 6px}.coach-add-li .coach-add h3{font-size:18px}}.grid a.card{display:block;color:inherit;text-decoration:none}.grid a.card:hover h3{color:var(--court)}.coach-add-ph{display:grid;place-items:center;border:1px dashed var(--line);background:var(--soft);color:#77766f;font-size:32px;line-height:1}.coach-add-btn{display:inline-flex;align-items:center;min-height:44px;margin-top:4px;padding:6px 16px;border-radius:999px;corner-shape:squircle;background:var(--ball);color:var(--ink);font-weight:600}.grid a.coach-add:hover h3{color:inherit}.grid a.coach-add:hover .coach-add-btn{background:#D0E03A}
@media(min-width:1100px){.coach-glass .coach-panel h3{height:auto;max-height:2.4em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
.leaflet-popup-content{font:600 15px/1.35 'Golos Text',sans-serif;margin:10px 14px}.leaflet-popup-content a{color:var(--link)}
.note{color:var(--muted);font-size:14px}.grid+.note{margin-top:64px;padding-top:24px;border-top:1px solid var(--line)}
.rev{list-style:none;padding:0;margin:0}.rev li{border-top:1px solid var(--line);padding:16px 0}.rev li p{margin:0}.rev .meta{margin:0;color:var(--muted);font-size:14px}.rev .rt{margin-top:8px}
.rev li.pending>.rt,.rev li.pending .meta{opacity:.6}.rev li.pending .note{margin:6px 0 0}
.rf{margin:16px 0}.rf summary{list-style:none;cursor:pointer;width:max-content}.rf summary::-webkit-details-marker{display:none}.rf[open] summary{display:none}
.rf-form{display:grid;gap:14px;max-width:560px}.rf-form p{margin:0}.rf-form label{display:grid;gap:6px;font-size:14px;color:var(--muted)}
.rf-form input:not([type=radio]),.rf-form textarea{font:inherit;font-size:16px;color:var(--ink);padding:10px 12px;border:1px solid var(--line);border-radius:var(--r-inner);corner-shape:squircle;background:#fff}
.rf-form input:focus-visible,.rf-form textarea:focus-visible{outline:2px solid var(--court);outline-offset:-1px}.rf-form button{border:0;font:inherit;font-weight:600;cursor:pointer}.rf-form button:disabled{opacity:.5}
.stars{--v:0;display:inline-block;width:160px;height:32px;vertical-align:middle;background:linear-gradient(90deg,var(--court) calc(var(--v)*10%),var(--line) 0);-webkit-mask:var(--star) 0 0/32px 32px repeat-x;mask:var(--star) 0 0/32px 32px repeat-x;--star:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 2.5l2.8 6.4 6.9.6-5.2 4.6 1.6 6.8L12 17.3l-6.1 3.6 1.6-6.8-5.2-4.6 6.9-.6z'/%3E%3C/svg%3E")}
.stars.sm{width:80px;height:16px;-webkit-mask-size:16px 16px;mask-size:16px 16px;display:block;margin:6px 0 0}
.coach-rate{display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px}.coach-rate b{color:var(--ink);font-weight:600}
.coach-where{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}.coach-where::before{content:"";display:inline-block;width:14px;height:14px;margin-right:5px;vertical-align:-2px;background:var(--muted);-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 21s-6.5-7-6.5-11.5a6.5 6.5 0 0 1 13 0C18.5 14 12 21 12 21z' fill='none' stroke='%23000' stroke-width='1.5' stroke-linejoin='round'/%3E%3Ccircle cx='12' cy='9.5' r='2.3' fill='none' stroke='%23000' stroke-width='1.5'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 21s-6.5-7-6.5-11.5a6.5 6.5 0 0 1 13 0C18.5 14 12 21 12 21z' fill='none' stroke='%23000' stroke-width='1.5' stroke-linejoin='round'/%3E%3Ccircle cx='12' cy='9.5' r='2.3' fill='none' stroke='%23000' stroke-width='1.5'/%3E%3C/svg%3E") center/contain no-repeat}
.coach-rate .coach-n{color:var(--muted);font-weight:400;text-decoration:none}.coach-rate .coach-n:hover{color:var(--clay)}
.rf-rate{display:grid;gap:6px;font-size:14px;color:var(--muted)}.rf-rate .rf-val{min-height:1.4em}.rate{position:relative;width:max-content;border-radius:4px}.rate .stars{cursor:pointer;touch-action:manipulation}
.rate input{position:absolute;inset:0;width:100%;margin:0;opacity:0;pointer-events:none}.rate:has(input:focus-visible){outline:2px solid var(--court);outline-offset:4px}
.coach-videos{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;padding:0 0 12px;margin:20px 0}.coach-videos figure{flex:0 0 min(140px,85%);min-width:0;margin:0;scroll-snap-align:start}.coach-video-open{position:relative;display:block;border-radius:var(--r-img);corner-shape:squircle;overflow:hidden}.coach-video-open img{display:block;width:100%;aspect-ratio:9/16;object-fit:contain}.coach-video-open svg{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:44px;height:44px;border-radius:50%;background:#0009;color:#fff;padding:12px;box-sizing:border-box;pointer-events:none}.coach-video-open:focus-visible{outline:3px solid var(--court);outline-offset:3px}.coach-videos figcaption{margin-top:8px;color:var(--muted);font-size:14px}
.rev-ph{display:flex;gap:8px;margin-top:10px}.rev-ph img{width:96px;height:96px;object-fit:cover;border-radius:var(--r-inner);corner-shape:squircle;display:block;cursor:zoom-in}.rf-ph{margin-top:-6px}
.rf-add{display:flex;align-items:center;gap:12px;font-size:14px;color:var(--muted)}.rf-btn{display:inline-flex!important;align-items:center;gap:8px;min-height:44px;padding:8px 18px;border-radius:999px;corner-shape:squircle;background:var(--soft);color:var(--ink)!important;font-size:16px!important;font-weight:600;cursor:pointer;transition:background .15s}.rf-btn:hover{background:var(--line)}.rf-btn:has(input:focus-visible){outline:2px solid var(--court);outline-offset:2px}
.rf-btn input{position:absolute;width:1px;height:1px;opacity:0}
.hp{position:absolute;left:-9999px;width:1px;height:1px}
.gal{position:relative}.gal figure{margin:0}.gal figure[hidden]{display:none}.gal figcaption{margin-top:8px;color:var(--muted)}
.gal .nav{position:absolute;top:calc(50% - 40px);display:grid;place-items:center;width:44px;height:44px;padding:0;border:0;border-radius:50%;background:#fffd;color:var(--ink);cursor:pointer;box-shadow:0 1px 6px #0003}
.gal .nav:hover{background:#fff}.gal .prev{left:12px}.gal .next{right:12px}
.thumbs{display:flex;gap:8px;margin:12px 0 0;padding:0;list-style:none;overflow-x:auto}
.thumbs li{flex:none}.thumbs button{width:112px;padding:0;border:2px solid transparent;border-radius:var(--r-inner);corner-shape:squircle;background:none;cursor:pointer;overflow:hidden}
.thumbs button[aria-current="true"]{border-color:var(--ink)}.thumbs img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.ckm{color:var(--muted)}
.grid li[hidden]{display:none}
.bar-r{display:flex;align-items:center;gap:8px}.dm{display:none}.bar[data-date=mid] .dl{display:none}.bar[data-date=mid] .dm{display:inline}.bar[data-date=none] #today{display:none}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.sm{margin:40px 0}.sm h2{margin:0 0 12px}.sm ul{list-style:none;padding:0;margin:0;columns:2;column-gap:32px}.sm li{break-inside:avoid;padding:6px 0}.sm .meta{color:var(--muted);white-space:nowrap}.sm ul.sm-posts{columns:1}@media (max-width:640px){.sm ul{columns:1}}
@media(max-width:600px){.map{height:420px}dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:8px}}
/* Цвета и состояния ссылок — в styles/editorial.css */a{transition:color .15s,background-color .15s,border-color .15s,opacity .15s}a:active{opacity:.6}"""


# Языки: правило показа текста и кнопки UZ/RU/EN; блок ссылок остаётся последним.
LINKS = "/* Цвета и состояния ссылок"
assert LINKS in CSS, "нет метки для правил языка: на страницах будут видны все три языка сразу"
CSS = CSS.replace(LINKS, I18N_CSS + "\n" + LINKS, 1)


def ru_plural(n, one, few, many):
    n = abs(n) % 100
    if 11 <= n <= 14:
        return many
    return {1: one, 2: few, 3: few, 4: few}.get(n % 10, many)


def upfirst(s):
    """Upper-case the first letter only; str.capitalize() would lower the rest («December», «Wi-Fi»)."""
    return s[:1].upper() + s[1:]


def esc(x):
    return escape(nb(str(x or "")), quote=True)


def court_alt(c, lab=None):
    ru, uz, en = c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")
    tail = [": " + (x[:1].lower() + x[1:]) for x in lab] if lab else [""] * 3
    n = city_of(c)["n"]
    return alt3(f"Теннисный корт «{ru}», {n[0]}{tail[0]}", f"«{uz}» tennis korti, {n[1]}{tail[1]}", f"{en} tennis court, {n[2]}{tail[2]}")


def gallery_items(c):
    out, seen = [], set()
    now = season_types(c)  # первым — то же фото, что на карточке в каталоге
    for t in now + [t for t in c.get("t", []) if t not in now]:
        if len(t) > 2 and t[2] and t[2] not in seen and (ROOT / t[2]).exists():
            seen.add(t[2])
            ru = upfirst(" ".join(x for x in [SURF.get(t[0], ""), KIND.get(t[1], "")] if x))
            label = type3(t[0] + (t[1] or ""), ru)
            if len(t) > 3 and t[3]:  # own caption; a missing translation keeps the type name
                own = list(t[3])
                label = (own[0],) + tuple(own[i] if len(own) > i and own[i] else (label[i] if len(own) == 1 else own[0]) for i in (1, 2))
            out.append((t[2], label))
    if c.get("img") and c["img"] not in seen and (ROOT / c["img"]).exists():
        out.append((c["img"], GENERAL_VIEW))
    return out


GENERAL_VIEW = ("Общий вид", "Umumiy ko‘rinish", "General view")


# только на страницах кортов с роликом
COURT_VIDEO_CSS = """<style>.court-video{position:relative}.court-video video.ph{display:block;background:#111;object-fit:contain}.court-play{position:absolute;inset:0;margin:auto;width:64px;height:64px;border:0;border-radius:50%;background:rgba(17,17,17,.72);color:#fff;display:grid;place-items:center;cursor:pointer;transition:background .15s}.court-play:hover{background:var(--court)}.court-play svg{width:28px;height:28px;margin-left:3px}</style>"""

GALLERY_JS = """<script>
(() => {
  const g = document.querySelector('.gal'); if (!g) return;
  const figs = g.querySelectorAll('figure'), th = document.querySelectorAll('.thumbs button');
  let cur = 0;
  const show = i => { cur = (i + figs.length) % figs.length;
    figs.forEach((f, k) => { f.hidden = k !== cur; if (f.hidden) f.querySelector('video')?.pause(); }); th.forEach((b, k) => b.setAttribute('aria-current', k === cur)); };
  g.querySelector('.prev')?.addEventListener('click', () => show(cur - 1));
  g.querySelector('.next')?.addEventListener('click', () => show(cur + 1));
  th.forEach((b, k) => b.addEventListener('click', () => show(k)));
  g.querySelectorAll('.court-play').forEach(b => b.addEventListener('click', () => {  // как в карточке корта на главной
    const box = b.parentElement, v = document.createElement('video');
    Object.assign(v, {src: box.dataset.video, controls: true, autoplay: true, muted: true, playsInline: true, loop: true, poster: box.querySelector('img').src, className: 'ph'});
    box.replaceChildren(v);
  }));
  try {  // пришли из каталога: открываем фото, на которое нажали
    const s = JSON.parse(sessionStorage.getItem('td-court-photo')); sessionStorage.removeItem('td-court-photo');
    const i = s && location.pathname.includes(`/courts/${s.id}/`) ? [...figs].findIndex(f => f.querySelector('img')?.getAttribute('src') === s.src) : -1;
    if (i > 0) show(i);
  } catch (e) {}
  document.addEventListener('keydown', e => {
    if (e.target.closest('input,textarea')) return;
    if (e.key === 'ArrowLeft') show(cur - 1); else if (e.key === 'ArrowRight') show(cur + 1);
  });
})();
</script>"""


def photos_of(c):
    return [t[2] for t in c.get("t", []) if len(t) > 2 and t[2] and (ROOT / t[2]).exists()] + \
           ([c["img"]] if c.get("img") and (ROOT / c["img"]).exists() else [])


def court_thumbs(c):
    """Копии, пути к которым собирает скрипт на странице (courtThumb и courtBig в index.html)."""
    for p in photos_of(c):
        fast_images.copy(p, "t", force=True)
        fast_images.copy(p, "l", force=True)


NUM_RU = ["", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять", "десять",
          "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать", "шестнадцать", "семнадцать",
          "восемнадцать", "девятнадцать", "двадцать"]
NOUN_RU = {"c": ("грунт", "грунта", "грунтов"), "h": ("хард", "харда", "хардов"), "k": ("ковер", "ковра", "ковров"), "p": ("паркетный корт", "паркетных корта", "паркетных кортов"),
           "x": ("корт", "корта", "кортов")}


def types_text(c, photo=False):
    """«Три грунта», «шесть грунтов на улице, два харда и два ковра в зале».
    Где корты, говорим только когда их несколько видов или фото нет."""
    counts = c.get("counts") or {}
    seen, groups = set(), {}
    for t in c.get("t", []):
        key = t[0] + (t[1] or "")
        if key in seen:
            continue
        seen.add(key)
        n = counts.get(key)
        nouns = NOUN_RU.get(t[0], NOUN_RU["x"])
        word = (f"{NUM_RU[n] if n <= 20 else n} {ru_plural(n, *nouns)}" if n and n > 1 else nouns[0] if t[0] != "x" or n else "")
        groups.setdefault(t[1] or "", []).append(word)
    kinds = [k for k in groups if k]
    say_kind = len(kinds) > 1 or not photo
    out = []
    for k, words in groups.items():
        words = [w for w in words if w] or ["корт"]
        part = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " и " + words[-1]
        out.append(part + (f" {KIND[k]}" if say_kind and k in KIND else ""))
    return ", ".join(out)


# Uzbek and English for the same rows: «2 ta yopiq hard», «two indoor hard courts».
NUM_EN = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
          "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
SURF_UZ, SURF_EN = {"c": "grunt", "h": "hard", "k": "gilam", "p": "parket", "x": "kort"}, {"c": "clay", "h": "hard", "k": "carpet", "p": "parquet", "x": ""}
KIND_UZ, KIND_EN = {"o": "ochiq", "r": "ayvonli", "i": "yopiq", "d": "gumbazli"}, {"o": "outdoor", "r": "covered", "i": "indoor", "d": "air-dome"}


def types3(c, photo=False):
    """types_text in three languages: (ru, uz, en)."""
    ru = types_text(c, photo)
    counts = c.get("counts") or {}
    seen, keys = set(), []
    for t in c.get("t", []):
        k = t[0] + (t[1] or "")
        if k not in seen:
            seen.add(k)
            keys.append(k)
    say_kind = len({k[1:] for k in keys if k[1:]}) > 1 or not photo
    uz, en = [], []
    for k in keys:
        n = counts.get(k)
        kind = k[1:] if say_kind else ""
        su = " ".join(x for x in (KIND_UZ.get(kind, ""), SURF_UZ.get(k[0], "kort")) if x)
        se = " ".join(x for x in (KIND_EN.get(kind, ""), SURF_EN.get(k[0], ""), "court" + ("s" if n and n > 1 else "")) if x)
        uz.append(f"{n} ta {su}" if n and n > 1 else su)
        en.append(f"{NUM_EN[n] if n <= 20 else n} {se}" if n and n > 1 else se)
    join = lambda xs, a: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + f" {a} " + xs[-1] if xs else ""
    return ru, join(uz, "va"), join(en, "and")


DAYS_UZ = ["yak", "du", "se", "cho", "pa", "ju", "sha"]
DAYS_EN = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def hours_text(c):
    if c.get("st") == "off":
        return c.get("stRu") or "закрыт"
    if c.get("day"):
        return "от рассвета до заката, фонарей нет"
    h = c.get("h") or ""
    if not h and c.get("hT"):
        h = next(iter(c["hT"].values()))
    if not h:
        return ""
    if h == "00:00–24:00":
        h = "круглосуточно"
    off = c.get("offDays") or []
    return h + (f", выходной: {', '.join(DAYS[d] for d in off)}" if off else "")


def hours3(c):
    """hours_text in three languages: (ru, uz, en); empty strings when unknown."""
    ru = hours_text(c)
    if not ru:
        return "", "", ""
    if c.get("st") == "off":
        return ru, c.get("stUz") or "yopiq", c.get("stEn") or "closed"
    if c.get("day"):
        return ru, "tongdan shomgacha, chiroqlar yo‘q", "sunrise to sunset, no floodlights"
    h = c.get("h") or next(iter((c.get("hT") or {}).values()), "")
    uz, en = ("kecha-kunduz", "open 24/7") if h == "00:00–24:00" else (h, h)
    off = c.get("offDays") or []
    if off:
        uz += ", dam olish kuni: " + ", ".join(DAYS_UZ[d] for d in off)
        en += ", closed on " + ", ".join(DAYS_EN[d] for d in off)
    return ru, uz, en


def hours_board(c):
    """Hours of a court: the time, «Открыто сейчас» and a 24-hour bar (scripts/court-hours.js), discount hours, days off, clay closed for the winter."""
    keys = {t[0] + (t[1] or "") for t in c.get("t", [])}
    shut = [] if c.get("city") else sorted(keys & set(SEASON_OFF))
    note = f'<p>{L("Грунт на улице закрыт на зиму", "Ochiq grunt qishga yopiq", "Outdoor clay is closed for the winter")}</p>' if shut else ""
    h = c.get("h") or next(iter((c.get("hT") or {}).values()), "")
    m = re.fullmatch(r"(\d\d):(\d\d)–(\d\d):(\d\d)", h)
    if c.get("day") or not m or (shut and len(shut) == len(keys)):  # играть сейчас негде или точных часов нет: без шкалы
        return note if shut and len(shut) == len(keys) else Lt(hours3(c)) + note if hours_text(c) else note

    def spans(x):
        a, b = (int(x[i:i + 2]) * 60 + int(x[i + 3:i + 5]) for i in (0, 6))
        return [[a, b]] if b > a else [[a, 1440], [0, b]]
    work, disc = spans(h), [s for x in c.get("disc", []) for s in spans(x)]
    bars = "".join(f'<i{cl} style="left:{a / 14.4:.2f}%;width:{(b - a) / 14.4:.2f}%"></i>' for cl, ss in (("", work), (' class="d"', disc)) for a, b in ss)
    live = keys - set(shut)
    data = {"spans": work, "disc": disc, "off": c.get("offDays", []), "rain": c["ll"] if live and all(k[1:] == "o" for k in live) and c.get("ll") else 0}
    time = L("Круглосуточно", "Kecha-kunduz", "Open 24/7") if h == "00:00–24:00" else h.replace("–", " – ")
    days = [", ".join(d[x] for x in c.get("offDays", [])) for d in (DAYS, DAYS_UZ, DAYS_EN)]
    return (f'<div class="hb" data-hours="{esc(json.dumps(data))}"><div class="hb-top"><b class="hb-time">{time}</b><span class="hb-now"></span></div>'
            f'<div class="hb-bar" aria-hidden="true">{bars}<u hidden></u></div><div class="hb-scale" aria-hidden="true"><span>0</span><span>6</span><span>12</span><span>18</span><span>24</span></div>'
            + (f'<p>{L("Выходной: " + days[0], "Dam olish kuni: " + days[1], "Closed on " + days[2])}</p>' if days[0] else "")
            + (f'<p><i></i>{L("Скидочные часы", "Chegirma soatlari", "Discount hours")}: {", ".join(c["disc"])}</p>' if disc else "") + note + "</div>")


def _ctypes():
    """Court type names from CTYPES on the main page: {'hi': ('Хард в зале', 'Zalda hard', 'Indoor hard'), …}."""
    i = html.index("const CTYPES = ")
    rows = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[i + len("const CTYPES = "):html.index("];", i) + 1] + "))"],
                                     capture_output=True, text=True, check=True).stdout)
    return {r[0]: tuple(r[1:4]) for r in rows}


CTYPE3 = _ctypes()


def type3(key, ru):
    """Court type name (ru given) in three languages: from CTYPES on the main page, else built from surface and kind."""
    if key in CTYPE3:
        return (ru, *CTYPE3[key][1:])
    sf, kd = key[:1], key[1:]
    uz = " ".join(x for x in (KIND_UZ.get(kd, ""), SURF_UZ.get(sf, "")) if x)
    en = " ".join(x for x in (KIND_EN.get(kd, ""), SURF_EN.get(sf, "")) if x)
    return (ru, up1(uz) or ru, up1(en) or ru)


def price_lines(c):
    """Price rows and their source, each (ru, uz, en)."""
    pT = c.get("pT") or {}
    src = tuple((pT.get("src") or ["", "", ""]) + ["", ""])[:3]
    out = []
    # Тип корта перед ценой нужен, только когда цен несколько: при одной он повторяет строку «Корты».
    vals = [list(v) for k, v in pT.items() if k != "src"]
    if vals and all(v == vals[0] for v in vals):  # одна цена на все корты — одна строка
        pT = {"all": vals[0]}
    multi = len(pT.keys() - {"src"}) > 1
    for k, v in pT.items():
        if k == "src":
            continue
        v = list(v) + [v[0]] * (3 - len(v))
        label = " ".join(x for x in [SURF.get(k[0], ""), KIND.get(k[1:], "")] if x) if multi else ""
        lab3 = type3(k, upfirst(label)) if label else None
        out.append(tuple(f"{lab3[i]}: {v[i]}" for i in range(3)) if lab3 else tuple(v[:3]))
    return out, src


BK3 = {"site": ("Сайт", "Sayt", "Website"), "resort": ("Сайт санатория", "Sanatoriy sayti", "Resort website"),
       "training": ("Запись на тренировки", "Mashg‘ulotga yozilish", "Sign up for training"), "photos": ("Фото кортов", "Kortlar surati", "Court photos")}


def booking_links(c):
    """[(url, name)], name a string or (ru, uz, en)."""
    out = []
    for b in c.get("bk", []):
        u = b.get("u", "")
        if not u.startswith("http"):
            continue
        name = b.get("t") if b.get("t") and b.get("k") in ("tg", "ig") else BK3.get(b.get("k")) or BK.get(b.get("k")) or b.get("t") or \
            ("@" + u.rsplit("/", 1)[-1] if "t.me/" in u else u.split("/")[2].removeprefix("www."))
        out.append((u, name))
    return out


def tel_list(t):
    """A court's tel is one number or a list of them."""
    return [t] if isinstance(t, str) else list(t or [])


def tel_links(t):
    return "\u00a0· ".join(f'<a href="tel:{esc(x)}">{fmt_tel(x)}</a>' for x in tel_list(t))


def fmt_tel(t):
    """+998 90 013-01-40 — как на главной."""
    m = re.fullmatch(r"\+998(\d\d)(\d{3})(\d\d)(\d\d)", t)
    return f"+998\u00a0{m[1]}\u00a0{m[2]}-{m[3]}-{m[4]}" if m else esc(t)


# Регалии в описании тренера — со ссылкой на подтверждение: [текст](url).
MD_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def plain(s):
    return MD_LINK.sub(r"\1", s)


def rich(s):
    out, pos = [], 0
    for m in MD_LINK.finditer(s):
        out += [esc(s[pos:m.start()]), f'<a href="{esc(m[2])}" rel="noopener">{esc(m[1])}</a>']
        pos = m.end()
    return "".join(out) + esc(s[pos:])


def link_html(u, n):
    """Ссылка брони; у Instagram — цветная иконка, как на главной. n — строка или (ru, uz, en)."""
    cls = ' class="ig"' if "instagram.com/" in u else ""
    if cls:  # «@» не нужен: иконка уже говорит, что это Instagram
        n = n.removeprefix("@") if isinstance(n, str) else tuple(x.removeprefix("@") for x in n)
    t = Lt(n) if isinstance(n, (tuple, list)) else esc(n)
    if not cls and isinstance(n, str) and len(n) > 18:  # длинное имя переносится после «_», а не посреди слова
        t = t.replace("_", "_<wbr>")
    return f'<a{cls} href="{esc(u)}" rel="noopener">{t}</a>'


def rows_dl(rows):
    """<dl> from rows (label as (ru, uz, en), value as ready HTML)."""
    return "".join(f"<dt>{Lt(k)}</dt><dd>{v}</dd>" for k, v in rows)


TG_DM = '<a href="https://t.me/dandesdet" rel="noopener">@dandesdet</a>'
R = {  # row labels, the same everywhere
    "courts": ("Корты", "Kortlar", "Courts"), "hours": ("Часы работы", "Ish vaqti", "Opening hours"), "price": ("Цена", "Narx", "Price"),
    "terms": ("Условия", "Shartlar", "Terms"), "amen": ("Удобства", "Qulayliklar", "Amenities"), "tel": ("Телефон", "Telefon", "Phone"),
    "book": ("Бронь и связь", "Bron va aloqa", "Booking and contacts"), "school": ("Школа", "Maktab", "School"), "clubs": ("Клубы", "Klublar", "Clubs"),
    "route": ("Как добраться", "Qanday borish", "Getting there"), "club": ("Клуб", "Klub", "Club"), "contact": ("Связь", "Aloqa", "Contact"),
    "lessons": ("Занятия", "Mashg‘ulotlar", "Lessons"), "free": ("Свободное время", "Bo‘sh vaqt", "Free slots"), "src": ("Источник", "Manba", "Source"),
    "addr": ("Адрес", "Manzil", "Address"), "where": ("Где", "Qayerda", "Where"), "hrs": ("Часы", "Ish vaqti", "Hours"),
}
def note_edit(ru, uz, en):
    """«Данные о корте собирает редакция…»: ru — «корте», uz — «Kort», en — «court»."""
    return L(f"Данные о {ru} собирает редакция Tennis Daily; если что-то изменилось, напишите ",
             f"{uz} ma’lumotlarini Tennis Daily tahririyati to‘playdi; biror narsa o‘zgargan bo‘lsa, yozing: ",
             f"Tennis Daily’s editors collect {en} data; if anything has changed, write to ") + TG_DM + "."


def court_jsonld(c, url, image):
    d = {"@context": "https://schema.org", "@type": "SportsActivityLocation", "name": c.get("ru"),
         "description": c.get("dRu"), "url": url, "sport": "Tennis",
         "address": {"@type": "PostalAddress", "addressLocality": city_of(c)["n"][0], "addressCountry": "UZ"}}
    ll = c.get("ll") or []
    if len(ll) == 2:
        d["geo"] = {"@type": "GeoCoordinates", "latitude": ll[0], "longitude": ll[1]}
    if c.get("tel"):
        d["telephone"] = tel_list(c["tel"])[0]
    if image:
        d["image"] = image
    m = re.fullmatch(r"(\d\d:\d\d)–(\d\d:\d\d)", c.get("h") or "")
    if m and c.get("st") != "off":
        days = [SCHEMA_DAYS[i] for i in range(7) if i not in (c.get("offDays") or [])]
        d["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": days,
                                           "opens": m[1], "closes": "23:59" if m[2] in ("24:00", "00:00") else m[2]}]
    return ld_json(d)


def head(title, desc, url, image):
    """title: one string or (ru, uz, en); the Russian one is the static <title> and og:title, the script switches it with the language."""
    titles = (title,) * 3 if isinstance(title, str) else tuple(title)
    title = titles[0]
    img = (f'<meta property="og:image" content="{image}">\n<meta property="og:image:width" content="1200">\n'
           f'<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">\n') if image else ""
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.add('js');/* Картинка не загрузилась (например, во время публикации сайта) — через 1,5 с пробуем ещё раз, один раз; если её onerror уже сменил src, не мешаем */addEventListener('error',e=>{{const i=e.target,s=i.src;if(i.tagName!=='IMG'||!s||s.startsWith('data:')||i.dataset.retry===s)return;i.dataset.retry=s;setTimeout(()=>{{if(i.srcset)i.removeAttribute('srcset');if(i.src===s)i.dataset.retry=i.src=s+(s.includes('?')?'&':'?')+'retry=1'}},1500)}},true)</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
{head_script(titles)}
<meta name="description" content="{esc(desc).replace(WJ, "")}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Tennis Daily">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc).replace(WJ, "")}">
<meta property="og:url" content="{url}">
{img}<link rel="canonical" href="{url}">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<style>{CSS}</style>
<link rel="stylesheet" href="/styles/site-header.css?v=14">
<link rel="stylesheet" href="/styles/editorial.css?v=49">
<script src="/scripts/coach-cards.js?v=1" defer></script>
<script src="/scripts/fit-words.js?v=3" defer></script>
<link rel="stylesheet" href="/styles/winter.css?v=3">
<script src="/scripts/winter.js?v=4" defer></script>
<link rel="preload" as="script" href="/scripts/site-header.js?v=5">
<script src="/scripts/glass.js?v=5" defer></script>
<script src="/scripts/coach-open.js?v=5"></script>
"""


def _fresh():
    """Последний день, когда в разделе «Что нового» на главной есть карточки: итоги стоят день турнира и следующий, новости — неделю. Потом ссылка в меню уходит."""
    i = html.find('<section id="news">')
    if i < 0:
        return ""
    j = html.find("\n<section", i + 10)
    ds = re.findall(r'<article class="(res|nw)"[^>]*\bdata-d="(\d{4}-\d\d-\d\d)"', html[i:j if j > 0 else None])
    return max((str(datetime.date.fromisoformat(d) + datetime.timedelta(1 if c == "res" else 7)) for c, d in ds), default="")


# The same menu as on the main page. «Видео» comes first, as on the main page, and always stays: the main page keeps at least
# the 6 newest shorts. «Что нового» goes from the menu when the section on the main page is empty (_fresh, Tashkent time).
NAV = (f'<nav class="section-nav" aria-label="Tennis Daily"><a href="/#video">{L("Видео", "Video", "Video")}</a>'
       f'<a href="/tournaments/">{L("Турниры", "Turnirlar", "Tournaments")}</a>'
       f'<a href="/#news" data-fresh="{_fresh()}">{L("Что нового", "Nima yangi", "What’s new")}</a>'
       f'<a aria-current="page" href="/courts/">{L("Корты", "Kortlar", "Courts")}</a><a href="/clubs/">{L("Клубы", "Klublar", "Clubs")}</a>'
       f'<a href="/trainers/">{L("Тренеры", "Murabbiylar", "Coaches")}</a></nav>\n')
TOP = """<div class="head flat">
<div class="bar"><a class="logo" href="/" aria-label="Tennis Daily">Tennis Da<span class="b" aria-hidden="true"></span><span class="i">i</span>ly</a>{NAV}<span class="bar-r"><button type="button" class="ss-open"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><span class="vh">""" + L("Поиск по сайту", "Saytdan qidirish", "Search the site") + """</span></button>""" + LANG_BUTTONS + """</span></div>
</div>
<script src="/scripts/city.js?v=3"></script>
<script>City.paint()</script>
<script src="/scripts/site-header.js?v=5"></script>
<script>{const day=d=>Date.parse(d+'T00:00:00+05:00'),today=day(new Date(Date.now()+5*36e5).toISOString().slice(0,10));document.querySelectorAll('.section-nav a[data-fresh]').forEach(a=>{if(a.dataset.fresh&&day(a.dataset.fresh)<today)a.remove()})}</script>
""" + SWITCH_JS + """
<script src="/search.js" defer></script>
<script src="/scripts/stat.js?v=2" defer></script>
<script>{const h=document.querySelector(".head");let last=scrollY,off=0,idle;const put=()=>{h.style.transform=off?`translateY(${-off}px)`:"";h.classList.toggle("away",off>=h.offsetHeight+16);h.classList.toggle("flat",off>=scrollY-4)};put();addEventListener("scroll",()=>{const y=scrollY,d=y-last;last=y;const H=h.offsetHeight+16;off=Math.min(H,Math.max(0,off+d),Math.max(0,y));h.style.transition="none";put();clearTimeout(idle);idle=setTimeout(()=>{if(off>0&&off<H){off=Math.min(off>H/2?H:0,Math.max(0,scrollY));h.style.transition="";put()}},120)},{passive:true});h.addEventListener("focusin",()=>{off=0;h.style.transition="";put()})}</script>
"""
# One footer for the whole site: the markup is in index.html between the «footer» comments.
FOOT = html[html.index('<footer class="foot">'):html.index("<!-- /footer -->")].rstrip()


DOT = {"h": "#2F6DB5", "c": "#C2683A", "k": "#4F7A4A", "p": "#A98B3A", "x": "#77746D"}  # as COURT_DOT_COLORS in index.html


def court_map(c):
    """Map on the court page (scripts/court-map.js): this court is a pin, the 8 nearest working courts of the city are dots."""
    def dist(x):
        return math.hypot(x["ll"][0] - c["ll"][0], (x["ll"][1] - c["ll"][1]) * math.cos(math.radians(c["ll"][0])))

    def point(x):
        surf = {t[0] for t in x.get("t", [])}
        tt = types3(x)
        return {"id": x["id"], "n": [x["ru"], x.get("uz") or x["ru"], x.get("en") or x["ru"]], "ll": x["ll"],
                "t": [upfirst(i) for i in tt] if tt[0] != "корт" else ["", "", ""], "c": "#285A47" if len(surf) > 1 else DOT[next(iter(surf), "x")]}

    near = sorted((x for x in json.loads(raw) if x["id"] != c["id"] and x.get("city") == c.get("city") and x.get("st") != "off" and len(x.get("ll") or []) == 2), key=dist)[:8]
    data = json.dumps([point(x) for x in [c, *near]], ensure_ascii=False, separators=(",", ":"))
    return f"""<div class="map court-map" id="map" role="region" aria-label="Корт на карте"{attr(aria_label=["Корт на карте", "Kort xaritada", "The court on the map"])} data-key="{GMAPS_KEY}" data-courts="{escape(data)}"></div>
<style>.map.court-map{{height:360px;margin:24px 0}}.court-map .court-preview p{{margin:4px 0 8px}}</style>
<script src="/scripts/map-controls.js?v=2"></script>
<script>window.COURT_MAP_STYLE = {MAP_STYLE_POI}</script>
<script src="/scripts/court-map.js?v=1"></script>"""


def hero(top, pic, data):
    """First screen of a court, coach or club page: the name, one action and the facts on the left, the picture on the right (styles: «Первый экран» in editorial.css)."""
    return f'<div class="pf">\n<div class="pf-top">\n{top}</div>\n{f"""<div class="pf-pic">{pic}</div>""" if pic else ""}\n{data}\n</div>'


def cta(url, text, cls="pf-cta"):
    return f'<p class="{cls}"><a class="btn" href="{esc(url)}" rel="noopener">{L(*text)}</a></p>\n' if url else ""


def court_cta(c):
    """The main action on a court page: online booking, else a message, else a call. No button when the court does not take bookings now."""
    if c.get("st") == "off" or c.get("ask") or not season_types(c):
        return ""
    by = {b["k"]: b["u"] for b in reversed(c.get("bk", [])) if b.get("u", "").startswith("http")}
    url = by.get("playon") or by.get("playsport") or by.get("bot") or by.get("tg")
    if url:
        return cta(url, ("Забронировать", "Bron qilish", "Book a court"))
    if c.get("tel"):
        return cta(f'tel:{tel_list(c["tel"])[0]}', ("Позвонить", "Qo‘ng‘iroq qilish", "Call"))
    return cta(by.get("ig"), ("Написать в Instagram", "Instagramda yozish", "Message on Instagram"))


SHARE = ('<button type="button" class="btn btn-alt pf-share"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
         f'<path d="M12 15V3m-4 4 4-4 4 4M8 11H5v10h14V11h-3"/></svg><span>{L("Поделиться", "Ulashish", "Share")}</span></button>')


def court_video(url):
    """A short of our channel plays on our own page of the post; other videos open at their address."""
    m = re.search(r"youtube\.com/shorts/([\w-]+)", url)
    i = html.find(f'data-id="{m[1]}"') if m else -1
    pid = re.findall(r' id="(post-[\w-]+)"', html[:i])[-1:] if i > 0 else []
    return f"/post/{pid[0]}/" if pid else url


def court_page(c):
    """Static, indexable court page (RU). It also serves as the share link for the court card."""
    cid = c["id"]
    folder = ROOT / "courts" / cid
    folder.mkdir(parents=True, exist_ok=True)
    photos = photos_of(c)
    image = ""
    if photos:
        with Image.open(ROOT / photos[0]) as im:
            ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (1200, 630)).save(folder / "preview.jpg", quality=82)
        image = f"{SITE}courts/{cid}/preview.jpg"
    name = c.get("ru", cid)
    name3_ = (name, c.get("uz") or name, c.get("en") or name)
    desc = c.get("dRu") or "Теннисный корт в Ташкенте: часы работы, бронь, как добраться."
    desc3 = (desc, c.get("dUz") or desc, c.get("dEn") or desc)
    ct = city_of(c)
    title = (f"Теннисный корт «{name}» {ct['in'][0]} — часы, цены, бронь · Tennis Daily",
             f"«{name3_[1]}» tennis korti, {ct['n'][1]} — ish vaqti, narxlar, bron · Tennis Daily",
             f"{name3_[2]} tennis court, {ct['n'][2]} — hours, prices, booking · Tennis Daily")
    if c.get("city") or not c.get("t"):  # часов и цен там пока нет (другой город, стройка): обещаем только то, что есть
        title = (f"Теннисные корты «{name}» {ct['in'][0]} · Tennis Daily", f"«{name3_[1]}» tennis kortlari, {ct['n'][1]} · Tennis Daily", f"{name3_[2]} tennis courts, {ct['n'][2]} · Tennis Daily")
    url = f"{SITE}courts/{cid}/"
    rows = [(("Город", "Shahar", "City"), f'<a href="/courts/{c.get("city") or "tashkent"}/">{Lt(ct["n"])}</a>')]
    tt = types3(c, photo=bool(photos))
    if tt[0] and tt[0] != "корт":  # одно «Корт» ничего не добавляет
        rows.append((R["courts"], Lt([x[:1].upper() + x[1:] for x in tt])))
    # Закрытый корт: статус сразу под названием, строка часов его бы повторила
    closed = c.get("st") == "off"
    board = "" if closed else hours_board(c)
    if board:
        rows.append((R["hours"], board))
    prices, src = price_lines(c)
    if prices:
        rows.append((R["price"], "<br>".join(Lt(x) for x in prices) + (f'<br><span class="note">{Lt(src)}</span>' if src[0] else "")))
    if c.get("access"):
        rows.append((R["terms"], Lt(c["access"])))
    am = [AMENITY3[k] for k in c.get("am", []) if k in AMENITY3]
    if am:
        rows.append((R["amen"], Lt([upfirst(", ".join(a[i] for a in am)) for i in range(3)])
                     + (f'<br><span class="note">{Lt(c["amSrc"])}</span>' if c.get("amSrc") and not src[0] else "")))
    if c.get("tel"):
        rows.append((R["tel"], tel_links(c["tel"])))
    scheme = next((b["u"] for b in c.get("bk", []) if b.get("k") == "scheme"), "")
    if scheme:
        rows.append((("Схема кортов", "Kortlar sxemasi", "Court layout"), f'<a href="/{scheme}">{L("Открыть", "Ochish", "Open")}</a>'))
    links = booking_links(c)
    if links:
        rows.append((R["book"], "\u00a0· ".join(link_html(u, n) for u, n in links)))
    for sc in c.get("schools", []):
        ls = "\u00a0· ".join(f'<a href="{esc(b["u"])}" rel="noopener">{esc(b["t"]) if b.get("t") else Le("Пост в Instagram", "Instagramdagi post", "Instagram post") if b.get("k") == "post" else esc(b["u"])}</a>'
                        for b in sc.get("l", []))
        txt = esc(sc["n"]) + (f' — {Lt(sc["d"])}' if sc.get("d") else "") + (f"<br>{ls}" if ls else "") + \
            (f'<br><span class="note">{Lt(sc["src"])}</span>' if sc.get("src") else "")
        rows.append((R["school"], txt))
    tr = [t for t in TRAINERS if cid in t.get("courts", [])]
    cl = [k for k in CLUBS if cid in k.get("courts", [])]
    if cl:
        rows.append((R["clubs"], "\u00a0· ".join(f'<a href="/clubs/{k["id"]}/">{club_n(k)}</a>' for k in cl)))
    ll = c.get("ll") or []
    if len(ll) == 2:
        rows.append((R["route"], route_links(ll, cid)))
    if c.get("news"):
        rows.append((("Новость", "Yangilik", "News"), f'<a href="/post/{c["news"]}/">{L("Об открытии", "Ochilish haqida", "About the opening")}</a>'))
    if c.get("videos"):
        rows.append((("Видео", "Video", "Videos"), "<br>".join(f'<a href="{esc(court_video(v[0]))}" rel="noopener">{Lt(v[1:4])}</a>' for v in c["videos"])))
    dl = rows_dl(rows)
    items = gallery_items(c)
    if len(items) > 1:
        vids = {t[2]: t[4] for t in c.get("t", []) if len(t) > 4 and t[4]}

        def with_play(src, img):
            if src not in vids:
                return img
            return (f'<div class="court-video" data-video="/{vids[src]}">{img}<button type="button" class="court-play" aria-label="Смотреть видео"{attr(aria_label=["Смотреть видео", "Videoni ko‘rish", "Watch video"])}>'
                    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/></svg></button></div>')

        figs = "".join(f'<figure{" hidden" if i else ""}>' + with_play(src, f'<img class="ph" data-w="l" src="/{src}"{court_alt(c, lab)}{" loading=\"lazy\"" if i else ""}>') + f'<figcaption>{Lt(lab)} · {L(f"{i + 1} из {len(items)}", f"{i + 1} / {len(items)}", f"{i + 1} of {len(items)}")}</figcaption></figure>'
                       for i, (src, lab) in enumerate(items))
        thumbs = "".join(f'<li><button type="button" aria-label="{esc(lab[0])}"{attr(aria_label=list(lab))} aria-current="{str(i == 0).lower()}"><img src="/{src}"{alt3(*lab)} loading="lazy"></button></li>'
                         for i, (src, lab) in enumerate(items))
        pic = ((COURT_VIDEO_CSS if vids else "") + f'<div class="gal">{figs}<button type="button" class="nav prev" aria-label="Предыдущее фото"{attr(aria_label=["Предыдущее фото", "Oldingi surat", "Previous photo"])}><svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>'
               f'<button type="button" class="nav next" aria-label="Следующее фото"{attr(aria_label=["Следующее фото", "Keyingi surat", "Next photo"])}><svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button></div><ul class="thumbs">{thumbs}</ul>')
    elif items:
        # Одно фото единственного вида кортов: подпись повторила бы строку «Корты». Своя подпись (автор, спутник) видна всегда
        own = any(len(t) > 3 and t[3] and t[2] == items[0][0] for t in c.get("t", []))
        one_type = len({t[0] + (t[1] or "") for t in c.get("t", [])}) <= 1
        cap = "" if one_type and not own and (items[0][1] != GENERAL_VIEW or not c.get("t")) else f"<figcaption>{Lt([upfirst(x) for x in items[0][1]])}</figcaption>"
        pic = f'<figure class="gal" style="margin:0"><img class="ph" src="/{items[0][0]}"{alt3(*c["imgAlt"]) if c.get("imgAlt") else court_alt(c)}>{cap}</figure>'
    else:
        pic = ""
    status = (c.get("stRu") or "закрыто", c.get("stUz") or "yopiq", c.get("stEn") or "closed")
    top = (f"<h1>{Lt(name3_)}</h1>\n" + (f'<p class="closed">{Lt([upfirst(s) for s in status])}</p>\n' if closed else "")
           + f'<p class="lead">{Lt(desc3)}</p>\n<p class="pf-cta">' + re.sub(r"</?p[^>]*>|\n", "", court_cta(c)) + SHARE + "</p>\n")
    (folder / "index.html").write_text(head(title, desc, url, image) + court_jsonld(c, url, image) + FIRST + f"""
</head>
<body>
<main class="prof">
{TOP.replace("{NAV}", NAV)}
{hero(top, pic, f"<dl>{dl}</dl>")}
{GALLERY_JS if len(items) > 1 else ""}
<script id="first" src="/scripts/court-hours.js?v=1" defer></script>
{court_map(c) if len(ll) == 2 else ""}
{club_trainers(tr)}
<p class="note">{L("Свободное время уточняйте при брони.", "Bo‘sh vaqtni bron qilishda aniqlang.", "Check the free time when you book.") + " " if (c.get("tel") or links) and not closed and not c.get("ask") else ""}{note_edit("корте", "Kort", "court")}</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


def search_js():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    a = src.index("// Поиск: запрос на любом"); b = src.index("\nconst courtViewPoints", a)
    return src[a:b]


def court_panel():
    """Разметка панели поиска кортов: одна на главную и /courts/."""
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    a = src.index('<div class="cpanel"'); b = src.index("<!-- /court-panel -->", a)
    return re.sub(r"\n\s+", "", src[a:b]).strip()


def court_add():
    """Плашка «Знаете ещё корты?» и окно «Предложить корт»: те же, что на главной, берутся из index.html."""
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    a = src.index('<button type="button" class="crow court-suggestion"'); b = src.index("</button>", a) + len("</button>")
    c = src.index('<dialog class="court-dialog court-suggestion-dialog" id="court-suggestion-dialog"'); d = src.index("</dialog>", c) + len("</dialog>")
    return tuple(re.sub(r"\n\s+", "", x) for x in (src[a:b], src[c:d]))


def coach_add_css(*more):
    """Стили окна с формой — те же правила, что у «Предложить новость» на главной; берутся из index.html, второй копии нет."""
    css = (ROOT / "index.html").read_text(encoding="utf-8").split("</style>")[0]
    want = (".post-share-label{", ".share-close{", ".share-close svg", ".share-close,", ".share-close:hover", ".court-dialog{", ".court-dialog::backdrop", ".court-dialog-head", ".court-dialog :is(",
            ".coach-level,.coach-timezone", ".coach-slot,.coach-submit", ".coach-form", ".coach-submit{", ".court-suggestion-dialog{", "#coach-add-dialog", ".ca-photo{") + more
    rules = [r for r in css.splitlines() if r.startswith(want)]
    missing = [w for w in want if not any(r.startswith(w) for r in rules)]
    if missing:
        raise SystemExit(f"coach_add_css: в index.html нет правил {missing}")
    return (":root{--paper:#fff;--court-soft:#E1ECE4;--r-small:8px;--pill:999px;--serif:\"Literata\",Georgia,serif;--body:\"Golos Text\",-apple-system,sans-serif}\n"
            + "\n".join(rules) + "\n#coach-add-dialog [hidden]{display:none}\n@media(max-width:640px){.court-dialog-head{padding:16px 16px 12px}}@media(max-width:620px){.coach-form{padding:16px}}")


def price_note():
    """Строка о ценах под сортировкой «Дешевле» — та же, что renderNote на главной; % — число кортов с ценой."""
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    m = re.search(r"st\.sort === 'price' && priced \? L_\(`(.*?)`, `(.*?)`, `(.*?)`\)", src)
    return [t.replace("${priced}", "%") for t in m.groups()]


def min_price(c):
    """Самая низкая цена часа из тарифов, как minPrice на главной."""
    v = [int(re.sub(r"\D", "", m)) for k, t in (c.get("pT") or {}).items() if k != "src" and k not in SEASON_OFF
         for m in re.findall(r"(\d{1,3}(?:[ \u00a0]\d{3})+) сум", t[0])]
    return min(v) if v else None


SEASON_OFF = {"co"}  # как SEASON_OFF на главной: уличный грунт закрыт на зиму; весной очистить в обоих местах


def season_types(c):
    """Types played now, covered ones first in winter (same rules as courtRank / courtPhoto on the main page)."""
    ts = [t for t in c.get("t", []) if (c.get("city") or t[0] + (t[1] or "") not in SEASON_OFF) and t[0] + (t[1] or "") not in (c.get("full") or [])]
    return sorted(ts, key=lambda t: bool(SEASON_OFF) and (t[1] or "-") not in "idr")


def court_rank(c):
    ts = [] if c.get("st") == "off" or c.get("far") else season_types(c)
    return 2 if not ts else 1 if SEASON_OFF and (ts[0][1] or "-") not in "idr" else 0


def landing_page(all_courts, city=None):
    """/courts/<city>/ — корты города, /courts/ — вся страна."""
    here = [c for c in all_courts if city in (None, c.get("city") or "tashkent")]
    if not here:
        raise SystemExit(f"В городе {city} нет кортов: уберите его из LIST в scripts/city.js")
    all_courts = sorted(here, key=lambda c: (bool(c.get("city")), court_rank(c)))
    home, n = city == "tashkent", len(all_courts)
    ru, uz, en = (x.replace(" ", "\u00a0") for x in (CITIES[city] if city else COUNTRY)["in"])
    url = f"{SITE}courts/{city}/" if city else f"{SITE}courts/"
    SEARCH_JS = search_js()
    h1 = (f"Корты {ru}", f"{uz} kortlar", f"Courts {en}")
    if home:
        title = (f"Теннисные корты {ru} — часы, цены и бронь · Tennis Daily", f"{uz} tennis kortlari — ish vaqti, narxlar va bron · Tennis Daily", f"Tennis courts {en} — hours, prices and booking · Tennis Daily")
        places = f"{n} {ru_plural(n, 'теннисный клуб и площадка', 'теннисных клуба и площадки', 'теннисных клубов и площадок')}"
        lead = (f"Где поиграть в теннис {ru}: {places} — часы работы, цены, телефоны и ссылки на бронь.",
                f"{uz} qayerda tennis o‘ynash mumkin: {n} ta tennis klubi va maydoni — ish vaqti, narxlar, telefonlar va bron havolalari.",
                f"Where to play tennis {en}: {n} tennis clubs and venues with opening hours, prices, phones and booking links.")
    else:
        title = (f"Теннисные корты {ru} · Tennis Daily", f"{uz} tennis kortlari · Tennis Daily", f"Tennis courts {en} · Tennis Daily")
        lead = ((f"Где поиграть в теннис {ru}: адреса, фото и карта.", f"{uz} qayerda tennis o‘ynash mumkin: manzillar, suratlar va xarita.",
                 f"Where to play tennis {en}: addresses, photos and a map.") if city else
                (f"Где поиграть в теннис {ru}: {n} {ru_plural(n, 'место', 'места', 'мест')} в {len(CITIES)} городах.",
                 f"{uz} qayerda tennis o‘ynash mumkin: {len(CITIES)} shaharda {n} ta joy.", f"Where to play tennis {en}: {n} places in {len(CITIES)} cities."))
    desc = lead[0]
    if city:  # другой город — в переключателе; здесь одна ссылка на всю страну
        cities, more = "", f'<p><a href="/courts/" data-all>{L("Корты в других городах Узбекистана", "O‘zbekistonning boshqa shaharlaridagi kortlar", "Courts in other cities of Uzbekistan")}</a></p>'
    else:
        cnt = {k: sum((c.get("city") or "tashkent") == k for c in all_courts) for k in CITIES}
        cities, more = '<p class="cat-cities">' + " ".join(f'<span><a href="/courts/{k}/">{Lt(v["n"])}</a>&nbsp;<small>{cnt[k]}</small></span>' for k, v in CITIES.items()) + "</p>", ""
    booking = f"""<h2>{L("Как забронировать корт в Ташкенте", "Toshkentda kortni qanday bron qilish mumkin", "How to book a court in Tashkent")}</h2>
<p>{L(BOOK_HOW[0], BOOK_HOW[1], BOOK_HOW[2])}</p>
""" if home else ""
    cemetery = f"""<p>{L('<a href="/courts/cemetery/">Кладбище кортов</a>: какие корты снесли или закрыли', '<a href="/courts/cemetery/">Kortlar qabristoni</a>: qaysi kortlar buzilgan yoki yopilgan', '<a href="/courts/cemetery/">Court graveyard</a>: courts that were demolished or closed')}</p>""" if home or not city else ""
    items, pts, F = [], [], []
    for c in all_courts:
        photos = [t[2] for t in season_types(c) if len(t) > 2 and t[2] and (ROOT / t[2]).exists()] or photos_of(c)
        img = (f'<img class="ph" src="/{photos[0]}"{court_alt(c)} loading="lazy">'
               if photos else '<span class="ph none"></span>')
        meta = ["\u00a0· ".join(x for x in xs if x) for xs in zip(types3(c), hours3(c))]
        meta = [m[:1].upper() + m[1:] for m in meta]
        links = booking_links(c)
        bk = "\u00a0· ".join(link_html(u, n) for u, n in links)
        tel = tel_links(c.get("tel"))
        contact = "\u00a0· ".join(x for x in [tel, bk] if x)
        items.append(f'<li data-id="{c["id"]}"><a class="card" href="/courts/{c["id"]}/">{img}<h3><span>{Lt([c.get("ru"), c.get("uz"), c.get("en")])}</span></h3></a>'
                     + ("" if city else f'<p class="ct">{Lt(city_of(c)["n"])}</p>') +
                     f'<p>{Lt([c.get("dRu"), c.get("dUz"), c.get("dEn")])}</p>' + (f'<p class="meta">{Lt(meta)}</p>' if meta[0] else "") +
                     (f"<p>{contact}</p>" if contact else "") + "</li>")
        ll = c.get("ll") or []
        if len(ll) == 2:
            surf = {t[0] for t in c.get("t", [])} - {"x"}
            color = "#2F6DB5" if surf == {"h"} else "#C2683A" if surf == {"c"} else "#1E4D3A"
            types = {}
            for t in c.get("t", []):
                k = t[0] + (t[1] or "")
                img = t[2] if len(t) > 2 and t[2] and (ROOT / t[2]).exists() else ""
                if k not in types or (img and not types[k][2]):
                    types[k] = [t[0], t[1] or "", "/" + img if img else ""]
            short = (c.get("short") or [None])[0] or re.split(r"\s+(?:\(|·)", c.get("ru", ""), maxsplit=1)[0]
            short3 = [s or short for s in (c.get("short") or [short, short, short])]
            pts.append({"id": c["id"], "n": [c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")], "s": short3, "ll": ll, "far": bool(c.get("far")),
                        "t": list(types.values()), "cnt": c.get("counts") or {},
                        "img": "/" + photos_of(c)[0] if photos_of(c) else ""})
        # Per court type: phrase, hours and photo, so a filtered card names and shows only the matching types, as on the main page.
        sub = {}
        for t in c.get("t", []):
            k = t[0] + (t[1] or "")
            img = t[2] if len(t) > 2 and t[2] and (ROOT / t[2]).exists() else ""
            if k in sub:
                sub[k]["ph"] = sub[k]["ph"] or ("/" + img if img else "")
                continue
            one = {**c, "t": [x for x in c["t"] if x[0] + (x[1] or "") == k]}
            if c.get("hT", {}).get(k):
                one["h"] = c["hT"][k]
            # Outdoor clay is closed for the winter (SEASON_OFF on the main page and below): say so instead of the hours.
            winter = k == "co" and not c.get("city") and (c.get("st") != "off" or "зим" in (c.get("stRu") or ""))
            sub[k] = {"tx": list(types3(one)), "h": ["закрыт на зиму", "qishda yopiq", "closed for the winter"] if winter else list(hours3(one)),
                      "ph": "/" + img if img else ""}
        F.append({"id": c["id"], "t": sorted({t[0] + (t[1] or "") for t in c.get("t", [])}), "h": c.get("h") or "",
                  "hT": c.get("hT") or {}, "off": c.get("offDays") or [], "st": c.get("st") or "", "full": c.get("full") or [],
                  "day": bool(c.get("day")), "ll": c.get("ll") or [], "sub": sub, "p": min_price(c), "far": bool(c.get("far")), "city": c.get("city") or "",
                  **{k: c[k] for k in ("ru", "uz", "en", "short", "dRu", "dUz", "dEn") if c.get(k)}})
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"Теннисные корты {ru}",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}courts/{c['id']}/", "name": c.get("ru")}
                              for i, c in enumerate(all_courts)]}
    folder = ROOT / "courts" / (city or "")
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        ld_json(ld) + f"""
<style>#cgrid .ph{{aspect-ratio:4/3}}
{coach_add_css(".crow,.crow-open{", ".crow-open{width", ":is(.crow-open,button.crow):hover b", ".crow b{", ".court-suggestion-", ".court-suggestion:hover", ".crows .court-suggestion", "@media (max-width:759px){.crows .court-suggestion")}
</style>
</head>
<body>
<main class="cat">
{TOP.replace("{NAV}", NAV)}
<h1>{L(*h1)}</h1>
<p class="lead">{L(*lead)}</p>
{cities}
</div>
<div class="cp-scope">
{court_panel()}
<div class="cmap-wrap"><div class="map" id="map"></div><button type="button" class="me-btn" id="me-btn"></button></div>
<dialog class="lb" id="lm-photo"><form method="dialog"><button aria-label="Закрыть"{attr(aria_label=["Закрыть", "Yopish", "Close"])}>×</button></form><figure style="margin:0"><img alt=""><figcaption></figcaption></figure></dialog>
<p class="legend"><span><i style="background:#2F6DB5"></i>{L("хард", "hard", "hard")}</span><span><i style="background:#C2683A"></i>{L("грунт", "grunt", "clay")}</span><span><i style="background:#285A47"></i>{L("хард и грунт", "hard va grunt", "hard and clay")}</span></p>
{booking}<h2>{L("Все корты", "Barcha kortlar", "All courts")}</h2>
<p class="note" id="cnote" hidden></p>
<ul class="grid" id="cgrid">{"".join(items)}<li class="crows">{court_add()[0]}</li></ul>
</div>
{court_add()[1]}
{cemetery}{more}
<p class="note">{L("Цены публикуем только с источником и датой проверки. Видите ошибку — напишите ", "Narxlarni faqat manba va tekshirilgan sana bilan e’lon qilamiz. Xato ko‘rsangiz, yozing: ", "We publish prices only with a source and the date they were checked. See a mistake? Write to ")}{TG_DM}.</p>
{FOOT}
</main>
<script src="/scripts/court-panel.js?v=5"></script>
<script src="/scripts/court-add.js?v=1"></script>
<script src="/scripts/map-controls.js?v=2"></script>
<script src="/scripts/map-cluster.js?v=1"></script>
<script>
(() => {{
  const P = {json.dumps(pts, ensure_ascii=False)};
  const F = {json.dumps(F, ensure_ascii=False)};
  const STYLE = {MAP_STYLE_POI};
  {JS_LANG}
  const SEASON_OFF = {json.dumps(sorted(SEASON_OFF))};
  const span = t => {{ const m = (t || '').match(/^(\\d\\d):(\\d\\d)–(\\d\\d):(\\d\\d)$/); return m && [+m[1] * 60 + +m[2], +m[3] * 60 + +m[4]]; }};
  // Same rules as «Открыто сейчас» on the main page: winter clay, booked types, days off, courts without floodlights
  // (sunrise to sunset) and rain: outdoor courts are wet during rain, 3 hours after it and an hour before it (Open-Meteo).
  let WET = false;
  const sunHours = ([lat, lng]) => {{
    const rad = Math.PI / 180, e = rad * 23.4397, J0 = 0.0009, lw = rad * -lng, phi = rad * lat;
    const d = Date.now() / 864e5 - 0.5 + 2440588 - 2451545, n = Math.round(d - J0 - lw / (2 * Math.PI));
    const ds = J0 + lw / (2 * Math.PI) + n, M = rad * (357.5291 + 0.98560028 * ds);
    const L = M + rad * (1.9148 * Math.sin(M) + 0.02 * Math.sin(2 * M) + 0.0003 * Math.sin(3 * M)) + rad * 102.9372 + Math.PI;
    const dec = Math.asin(Math.sin(e) * Math.sin(L)), transit = j => 2451545 + j + 0.0053 * Math.sin(M) - 0.0069 * Math.sin(2 * L);
    const noon = transit(ds), w = Math.acos((Math.sin(rad * -0.833) - Math.sin(phi) * Math.sin(dec)) / (Math.cos(phi) * Math.cos(dec)));
    const set = transit(J0 + (w + lw) / (2 * Math.PI) + n), rise = noon - (set - noon);
    const hm = j => {{ const t = new Date((j + 0.5 - 2440588) * 864e5 + 5 * 3600e3); return String(t.getUTCHours()).padStart(2, '0') + ':' + String(t.getUTCMinutes()).padStart(2, '0'); }};
    return hm(rise) + '–' + hm(set);
  }};
  const typeOpen = (c, k) => {{
    const d = new Date(Date.now() + 5 * 3600e3), now = d.getUTCHours() * 60 + d.getUTCMinutes();
    if ((SEASON_OFF.includes(k) && !c.city) || c.full.includes(k) || (k[1] === 'o' && WET)) return false;
    const s = span(c.hT[k] || c.h || (c.day && c.ll.length ? sunHours(c.ll) : '')); if (!s) return false;
    return s[1] > s[0] ? now >= s[0] && now < s[1] : now >= s[0] || now < s[1];
  }};
  const openNow = c => {{
    if (c.st === 'off' || c.off.includes(new Date(Date.now() + 5 * 3600e3).getUTCDay())) return false;
    return (c.t.length ? c.t : ['']).some(k => typeOpen(c, k));
  }};
  // Покрытие, тип и «открыто сейчас» сходятся на одной и той же площадке, как на главной (courtTypes, cMatch).
  const CF = CourtPanel.f, kinds = CourtPanel.kinds;
  const typed = () => CF.S.size + CF.K.size > 0 || CQ && CQ.S.size + CQ.K.size > 0;
  const typesOf = c => c.t.filter(k => (!(CF.now || CQ?.now) || typeOpen(c, k)) && kinds(k[0], k[1] || null) && (!CQ || kinds(k[0], k[1] || null, CQ)));
  const match = c => City.has(c) && qMatch(c) && (!CF.now || openNow(c)) && (!CF.h24 || c.h === '00:00–24:00' && c.st !== 'off') && (!typed() || typesOf(c).length > 0);
  // A filtered card names and shows only the matching court types; with every type matching it keeps its full text and photo.
  const cardTypes = li => {{
    const c = F.find(x => x.id === li.dataset.id), meta = li.querySelector('.meta'), ph = li.querySelector('img.ph');
    if (meta && !('full' in meta.dataset)) meta.dataset.full = meta.innerHTML;
    if (ph && !ph.dataset.full) ph.dataset.full = ph.getAttribute('src');
    const keys = typesOf(c), part = keys.length && keys.length < c.t.length;
    const sel = i => {{ const hs = new Set(keys.map(k => c.sub[k].h[i]));
      const t = hs.size > 1 ? keys.map(k => [c.sub[k].tx[i], c.sub[k].h[i]].filter(Boolean).join(' · ')).join('; ')
        : [keys.map(k => c.sub[k].tx[i]).join(', '), c.sub[keys[0]]?.h[i]].filter(Boolean).join(' · ');
      return t.charAt(0).toUpperCase() + t.slice(1); }};
    if (meta) meta.innerHTML = part ? ['ru', 'uz', 'en'].map((l, i) => `<span data-${{l}}>${{esc(sel(i))}}</span>`).join('') : meta.dataset.full;
    if (ph) {{ if (!('set' in ph.dataset)) ph.dataset.set = ph.getAttribute('srcset') || ''; const alt = part && keys.map(k => c.sub[k].ph).find(Boolean);
      ph.srcset = alt ? alt.replace('/img/', '/img/thumbs/').replace(/\.\w+$/, '.webp') : ph.dataset.set; ph.src = alt || ph.dataset.full; }}
  }};
  const weather = () => {{
  if (City.id === 'uz') return;   // у страны нет одной погоды
  const was = WET;
  fetch('https://api.open-meteo.com/v1/forecast?latitude=' + City.ll[0] + '&longitude=' + City.ll[1] + '&current=precipitation,weather_code&hourly=precipitation,weather_code&past_hours=3&forecast_hours=1&timezone=Asia%2FTashkent')
    .then(r => r.json()).then(d => {{
      const wet = (p, w) => p > 0 || w >= 51, {{precipitation: p, weather_code: w}} = d.current || {{}}, h = d.hourly || {{}};
      WET = wet(p, w) || (h.precipitation || []).some((x, i) => wet(x, h.weather_code[i]));
      if (WET || was) apply();
    }}).catch(() => {{}});
  }};
  weather();
  const esc = v => String(v).replace(/[&<>"]/g, ch => ({{'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}})[ch]);
  const COURTS = F;
{SEARCH_JS}
  let groups = [], clusters = null, clustered = new Set(), lmShow = () => {{}}, map = null, shownIds = null, fitTimer = 0;
  const cards = [...document.querySelectorAll('.grid li[data-id]')], rank = new Map(cards.map((li, i) => [li.dataset.id, i])), byId = new Map(F.map(c => [c.id, c]));
  // На карте страны близкие корты собраны в кластеры (scripts/map-cluster.js), как на главной
  const refreshMarks = () => {{
    if (!groups.length) return;
    clusters ||= CourtClusters(map);
    clustered = clusters.update(F.filter(c => c.ll.length && match(c)));
    lmShow(); groups.forEach(g => g.refresh());
  }};
  const apply = () => {{
    const found = F.filter(match);
    cards.sort((a, b) => CourtPanel.compare(byId.get(a.dataset.id), byId.get(b.dataset.id)) || rank.get(a.dataset.id) - rank.get(b.dataset.id));
    const grid = document.getElementById('cgrid');
    if (cards.some((li, i) => grid.children[i] !== li)) grid.prepend(...cards);   // плашка «Знаете ещё корты?» остается последней
    cards.forEach(li => {{
      const c = byId.get(li.dataset.id), ok = found.includes(c), km = ok ? CourtPanel.extra(c) : '';
      li.hidden = !ok; if (ok) cardTypes(li);
      let el = li.querySelector('.ckm-row');
      if (km && !el) {{ el = document.createElement('p'); el.className = 'ckm-row'; li.querySelector('.card').after(el); }}
      if (el) {{ el.innerHTML = km; el.hidden = !km; }}
    }});
    CourtPanel.render(found.length);
    const note = document.getElementById('cnote'), priced = found.filter(c => c.p).length;
    note.hidden = CourtPanel.st.sort !== 'price' || !priced;
    note.textContent = note.hidden ? '' : TX(PRICE_NOTE).replace('%', priced);
    refreshMarks();
    const ids = CQ || CourtPanel.active() ? found.map(c => c.id).join() || shownIds : '';
    if (ids !== shownIds) {{ const first = shownIds === null; shownIds = ids; clearTimeout(fitTimer); if (!first || ids) fitTimer = setTimeout(fit, 300); }}
  }};
  // Без поиска и фильтров — весь город, с ними — найденные корты, как fitCourtView на главной.
  const fit = () => {{
    if (!map) return;
    const all = F.filter(c => City.has(c) && c.ll.length), idle = !CQ && !CourtPanel.active();
    if (idle && cityView()) {{ map.setCenter({{lat: CITY_VIEW[0][0], lng: CITY_VIEW[0][1]}}); map.setZoom(CITY_VIEW[1]); return; }}
    const found = idle ? all : all.filter(match), near = found.filter(c => !c.far), list = near.length ? near : found, b = new google.maps.LatLngBounds();
    const da = idle && City.home ? 0 : .012, db = idle && City.home ? 0 : .016;   // один корт не должен занять всю карту
    list.forEach(c => {{ b.extend({{lat: c.ll[0] - da, lng: c.ll[1] - db}}); b.extend({{lat: c.ll[0] + da, lng: c.ll[1] + db}}); }});
    if (list.length) map.fitBounds(b, City.id === 'uz' && innerWidth < 760 ? 20 : 40);
  }};
  const PRICE_NOTE = {json.dumps(price_note(), ensure_ascii=False)};
  CourtPanel.init({{tx: TX, apply, query: text => {{ CQ = parseQ(text); }}, list: 'cgrid', hints: text => courtHints(text, TX, match), point: () => CQ?.pt, dist: kmTo, price: c => c.p,
    pool: () => F.filter(City.has).map(c => ({{t: c.t, h: !!(c.h || c.day), h24: c.h === '00:00–24:00', p: !!c.p}}))}});
  CourtPanel.restore();
  apply();
  document.addEventListener('langchange', apply);
  // Map behaves like the one on the main page: one small dot per venue when zoomed out (mixed colour if hard + clay),
  // separate dots per court type with a short label from zoom 14, a popup with the type photo, landmark photos open large.
  const COL = {{h: '#2F6DB5', c: '#C2683A', k: '#4F7A4A', p: '#A98B3A', x: '#77746D'}}, DETAIL = 14;
  const SURF = {json.dumps(js_obj("SURF"), ensure_ascii=False)}, KIND = {json.dumps(js_obj("KIND"), ensure_ascii=False)};
  const typeLabel = (sf, k) => [SURF[sf]?.[LI()], KIND[k]?.[LI()]].filter(Boolean).join(' · ');
  const nCourts = n => n + ' ' + [({{one: 'корт', few: 'корта', many: 'кортов', other: 'корта'}})[new Intl.PluralRules('ru').select(n)], 'ta kort', n === 1 ? 'court' : 'courts'][LI()];
  const popup = (p, types) => {{
    const pills = types.map(([sf, k]) => {{ const n = p.cnt[sf + k];
      return sf === 'x' ? '' : `<span class="tg ${{sf}}">${{typeLabel(sf, k)}}${{n ? ' · ' + nCourts(n) : ''}}</span>`; }}).join('');
    const img = types.map(t => t[2]).find(Boolean) || p.img;
    return `<div class="court-preview"><b>${{esc(TX(p.n))}}</b>${{pills ? `<div class="court-marker-type">${{pills}}</div>` : ''}}`
      + (img ? `<img src="${{img}}" alt="${{esc(TX(p.n))}}">` : '') + `<a class="more" href="/courts/${{p.id}}/">${{TX(['Подробнее о корте →', 'Kort haqida batafsil →', 'More about the court →'])}}</a></div>`;
  }};
  window.initMap = () => {{
    const g = google.maps;
    map = new g.Map(document.getElementById('map'), {{center: {{lat: 41.33, lng: 69.28}}, zoom: 12, gestureHandling: 'cooperative',
      disableDefaultUI: true, clickableIcons: false, styles: STYLE}});
    mapControls(g, map);
    const info = new g.InfoWindow({{maxWidth: 320}});
    let cur = null;
    info.addListener('close', () => {{ cur = null; }});
    map.addListener('click', () => info.close());
    groups = P.map(p => {{
      const fc = F.find(c => c.id === p.id), types = p.t.length ? p.t : [['x', '', '']];
      const entries = types.map(type => {{
        const marker = new g.Marker({{position: {{lat: p.ll[0], lng: p.ll[1]}}, map, zIndex: 10, visible: false}});
        let offset = 0, radius = 9, color = COL[type[0]], shownTypes = [type];
        const draw = sc => marker.setIcon({{path: g.SymbolPath.CIRCLE, scale: sc, anchor: new g.Point(-offset / sc, 0),
          labelOrigin: new g.Point(-offset / sc, -20 / sc), fillColor: color, fillOpacity: 1, strokeColor: '#fff', strokeWeight: 2}});
        marker.addListener('mouseover', () => {{ draw(radius + 2); marker.setZIndex(11); }});
        marker.addListener('mouseout', () => {{ draw(radius); marker.setZIndex(10); }});
        marker.addListener('click', () => {{
          if (cur === marker) return info.close();
          cur = marker; info.setContent(popup(p, shownTypes)); info.open({{map, anchor: marker, shouldFocus: false}});
        }});
        return {{type, update: (visible, off, label, compact, all, col) => {{
          marker.setVisible(visible);
          if (!visible) {{ if (cur === marker) info.close(); return; }}
          offset = off; radius = compact ? 5 : 9; color = col; shownTypes = compact ? all : [type]; draw(radius);
          marker.setTitle(compact ? TX(p.n) : `${{TX(p.n)}} · ${{typeLabel(type[0], type[1])}}`);
          marker.setLabel(label ? {{text: TX(p.s), className: 'court-map-label'}} : null);
        }}}};
      }});
      return {{refresh: () => {{
        const ok = fc ? match(fc) && !clustered.has(fc) : true, now = fc ? typesOf(fc) : [];
        const vis = entries.filter(e => ok && (!now.length || now.includes(e.type[0] + e.type[1])));
        const compact = map.getZoom() < DETAIL;
        const mixed = compact && vis.length > 1 && vis.some(e => e.type[0] !== vis[0].type[0]);
        entries.forEach(e => {{
          const i = vis.indexOf(e), shown = i >= 0 && (!compact || i === 0);
          e.update(shown, compact ? 0 : (i - (vis.length - 1) / 2) * 17, !compact && i === 0, compact,
            vis.map(v => v.type), mixed ? '#285A47' : COL[e.type[0]]);
        }});
      }}}};
    }});
    const LM = {json.dumps([{"n": [l["ru"], l.get("uz") or l["ru"], l.get("en") or l["ru"]], "ll": l["ll"], "img": "/" + l["img"], "z": l.get("minZoom", 0)} for l in LANDMARKS], ensure_ascii=False)};
    const lb = document.getElementById('lm-photo');
    lb.addEventListener('click', e => {{ if (e.target === lb) lb.close(); }});
    const lms = LM.map(l => {{
      const el = document.createElement('div'); el.className = 'lm';
      el.innerHTML = `<button type="button" aria-label="${{TX(l.n)}}" aria-haspopup="dialog"><img src="${{l.img}}" alt="${{TX(l.n)}}"></button><span>${{TX(l.n)}}</span>`;
      document.addEventListener('langchange', () => {{ el.querySelector('button').setAttribute('aria-label', TX(l.n)); el.querySelector('span').textContent = TX(l.n); el.querySelector('img').alt = TX(l.n); }});
      el.querySelector('button').addEventListener('click', e => {{ e.stopPropagation();
        lb.querySelector('img').src = l.img.replace('/img/landmarks/', '/img/landmarks/full/'); lb.querySelector('img').alt = TX(l.n);
        lb.querySelector('figcaption').textContent = TX(l.n); lb.showModal(); }});
      const pos = new g.LatLng(...l.ll), ov = new g.OverlayView();
      ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(el);
      ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ el.style.left = pt.x + 'px'; el.style.top = pt.y + 'px'; }} }};
      ov.onRemove = () => el.remove(); ov.setMap(map);
      return [el, l.z];
    }});
    const zoomed = () => {{ document.getElementById('map').classList.toggle('zoomed', map.getZoom() >= DETAIL); refreshMarks(); }};
    lmShow = () => {{ const z = map.getZoom(), on = clusters.landmarks(); lms.forEach(([el, mz]) => el.hidden = !on || z < mz); }};
    map.addListener('zoom_changed', zoomed);
    fit();
    zoomed(); apply(); window.meReady();
  }};
  let meMark = null, meWatch = null, meLast = null, meTimer = 0;
  const meBtn = document.getElementById('me-btn');
  const meLabel = text => {{ clearTimeout(meTimer); if (text) meBtn.textContent = text;
    else meBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21 3 3 10.6l7.6 2.8L13.4 21z"/></svg>' + TX(['Где я', 'Men qayerda', 'My location']); }};
  const meSay = (text, ms) => {{ meLabel(text); if (text && ms) meTimer = setTimeout(() => meLabel(''), ms); }};
  const placeMe = (lat, lng, pan) => {{
    if (!map) return;
    const g = google.maps;
    if (!meMark) {{
      const el = document.createElement('div'); el.className = 'me-dot'; el.style.zIndex = 1000;
      meMark = new g.OverlayView(); meMark.pos = new g.LatLng(lat, lng);
      meMark.onAdd = () => meMark.getPanes().overlayMouseTarget.append(el);
      meMark.draw = () => {{ const pt = meMark.getProjection()?.fromLatLngToDivPixel(meMark.pos);   // карта еще не готова — нарисует сама
        if (pt) {{ el.style.position = 'absolute'; el.style.left = pt.x + 'px'; el.style.top = pt.y + 'px'; }} }};
      meMark.onRemove = () => el.remove(); meMark.setMap(map);
    }} else {{ meMark.pos = new g.LatLng(lat, lng); meMark.draw(); }}
    if (pan) {{ map.panTo({{lat, lng}}); if (map.getZoom() < 13) map.setZoom(13); }}
  }};
  const startWatch = () => {{
    if (meWatch !== null || !navigator.geolocation) return;
    meWatch = navigator.geolocation.watchPosition(p => {{ meLast = p.coords; placeMe(p.coords.latitude, p.coords.longitude, false); }},
      () => {{ navigator.geolocation.clearWatch(meWatch); meWatch = null; }}, {{enableHighAccuracy: true, maximumAge: 60000}});
  }};
  const locateMe = pan => {{
    if (!navigator.geolocation) {{ if (pan) meSay(TX(['Браузер не умеет определять место', 'Brauzer joylashuvni aniqlay olmaydi', 'This browser can’t share location']), 4000); return; }}
    if (!pan) return startWatch();
    if (meLast) placeMe(meLast.latitude, meLast.longitude, true);
    meSay(TX(['Ищу вас…', 'Qidiryapman…', 'Locating…']));
    navigator.geolocation.getCurrentPosition(p => {{ meLast = p.coords; placeMe(p.coords.latitude, p.coords.longitude, true); meSay(''); startWatch(); }},
      err => meSay(TX(err.code === 1 ? ['Разрешите доступ к местоположению в настройках браузера', 'Brauzer sozlamalarida joylashuvga ruxsat bering', 'Allow location access in your browser settings']
        : ['Не удалось определить место', 'Joylashuvni aniqlab bo‘lmadi', 'Couldn’t find your location']), 5000),
      {{enableHighAccuracy: false, timeout: 15000, maximumAge: 60000}});
  }};
  meLabel(''); meBtn.onclick = () => locateMe(true); document.addEventListener('langchange', () => meLabel(''));
  window.gm_authFailure = () => {{ document.querySelector('.cmap-wrap').hidden = true; }};   // Google отказал (лимит, ключ) — без серой плашки с ошибкой, список кортов на месте
  window.meReady = () => navigator.permissions?.query({{name: 'geolocation'}}).then(r => {{ if (r.state === 'granted') locateMe(false); }}).catch(() => {{}});
  const sc = document.createElement('script');
  sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language={GMAPS_LANG}&callback=initMap&loading=async';
  sc.async = true; document.head.append(sc);
}})();
</script>
</body>
</html>
""", encoding="utf-8")


# Адрес Cloudflare Worker (worker/reviews.js), который пересылает отзыв редакции в Telegram.
# Пока пусто — кнопка открывает черновик сообщения в Telegram, как раньше.
REVIEW_URL = "https://delicate-cloud-ab08.danya2a01.workers.dev/"
REVIEW_JS = """(()=>{const f=document.querySelector('.rf-form');if(!f)return;const S=a=>a.map((x,i)=>'<span data-'+['ru','uz','en'][i]+'>'+x+'</span>').join('');const K='rev:'+f.dataset.coach,day=864e5;
const list=()=>{let u=document.querySelector('.rev');if(!u){u=document.createElement('ul');u.className='rev';f.closest('details').before(u)}return u};
const mk=(r,pend)=>{const li=document.createElement('li');li.innerHTML='<p class="meta"></p><p class="rt"></p><p class="note">'+S(['На модерации: отзыв будет опубликован на сайте, как только будет проверен.','Moderatsiyada: tekshirilgach, sharh saytda e’lon qilinadi.','Under review: the review will appear on the site once it is checked.'])+'</p>';
li.children[1].textContent=r.text;const m=li.children[0];if(r.ig){const a=document.createElement('a');a.href='https://www.instagram.com/'+r.ig+'/';a.rel='noopener';a.textContent=r.name;m.append(a)}else m.append(r.name||'');if(r.when)m.append(' · '+r.when);
if(+r.rating){const s=document.createElement('span');s.className='stars sm';s.style.setProperty('--v',r.rating);m.after(s)}
if(r.ph&&r.ph.length){const g=document.createElement('div');g.className='rev-ph';r.ph.forEach(u=>{const i=new Image();i.src=u;i.alt=RA();g.append(i)});li.querySelector('.note').before(g)}if(pend)li.className='pending';else li.querySelector('.note').remove();return li};
const RA=()=>({uz:'Sharhga surat',en:'Review photo'})[document.documentElement.lang]||'Фото к отзыву';const show=r=>list().prepend(mk(r,1));const igh=v=>((String(v||'').trim().match(/^(?:https?:\/\/)?(?:www\.)?(?:instagram\.com\/)?@?([A-Za-z0-9._]{1,30})\/?(?:\?.*)?$/)||[])[1]||'');let mine=[];
const shrink=(file,max,q)=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>{const k=Math.min(1,max/Math.max(i.width,i.height)),c=document.createElement('canvas');
c.width=Math.round(i.width*k);c.height=Math.round(i.height*k);c.getContext('2d').drawImage(i,0,0,c.width,c.height);URL.revokeObjectURL(i.src);ok(c.toDataURL('image/jpeg',q))};i.onerror=no;i.src=URL.createObjectURL(file)});
const sb=f.querySelector('button[type=submit]'),chk=()=>{sb.disabled=!(f.name.value.trim()&&f.text.value.trim().length>=10)};f.addEventListener('input',chk);chk();const fi=f.querySelector('input[type=file]'),pv=f.querySelector('.rf-ph');let files=[];
const hint=f.querySelector('.rf-add>span'),UP3=['С тренером на тренировке, до трёх','Mashg‘ulotda murabbiy bilan, uchtagacha','With the coach at practice, up to three'];
fi.addEventListener('change',()=>{files=[...fi.files].slice(0,3);hint.innerHTML=fi.files.length>3?S(['Взяли первые три','Dastlabki uchtasi olindi','We took the first three']):S(UP3);pv.replaceChildren(...files.map(x=>{const i=new Image();i.src=URL.createObjectURL(x);i.alt=RA();return i}));pv.hidden=!files.length});
const rt=f.querySelector('.rate'),st=rt.querySelector('.stars'),rg=rt.querySelector('input'),out=f.querySelector('.rf-val');
const paint=v=>{st.style.setProperty('--v',v);{const x=String(v/2);out.innerHTML=+v?S([x.replace('.',',')+' из 5',x+' / 5',x+' of 5']):''}};
const at=e=>Math.max(1,Math.min(10,Math.ceil((e.clientX-st.getBoundingClientRect().left)/st.offsetWidth*10)));
rg.addEventListener('input',()=>paint(rg.value));st.addEventListener('pointermove',e=>{if(e.pointerType==='mouse')paint(at(e))});
st.addEventListener('pointerleave',()=>paint(rg.value));st.addEventListener('click',e=>{rg.value=at(e);paint(rg.value)});
fetch('/reviews.json?'+Date.now(),{cache:'no-store'}).then(x=>x.ok?x.json():[]).catch(()=>[]).then(all=>{
const nt=t=>t.replace(/\s+/g,' ').trim(),have=new Set([...document.querySelectorAll('.rev li>.rt')].map(p=>nt(p.textContent)));
all.filter(r=>r.coach===f.dataset.coach&&!have.has(nt(r.t))).forEach(r=>{list().append(mk({text:r.t,name:r.n,ig:r.ig,when:r.w,rating:r.r,ph:(r.ph||[]).map(p=>'/'+p)},0));have.add(nt(r.t))});
mine=JSON.parse(localStorage.getItem(K)||'[]').filter(r=>!have.has(nt(r.text))&&Date.now()-r.at<30*day);
localStorage.setItem(K,JSON.stringify(mine));mine.forEach(show);heads(have.size||mine.length);mode()});
const dt=f.closest('details'),sm=dt.querySelector('summary'),D='revd:'+f.dataset.coach,EDIT=15*6e4;let tm;
const heads=n=>{const h=document.querySelector('.rev-h');if(h&&n){h.innerHTML=S(['Отзывы','Sharhlar','Reviews']);document.querySelector('.rev-ask')?.remove()}};
const mode=()=>{const me=JSON.parse(localStorage.getItem(D)||'null');clearTimeout(tm);if(!me)return;const left=me.at+EDIT-Date.now();
if(left<=0||!mine.some(r=>r.id===me.id)){dt.open=false;dt.hidden=true;return}sm.innerHTML=S(['Отредактировать отзыв','Sharhni tahrirlash','Edit your review']);tm=setTimeout(mode,left)};
dt.addEventListener('toggle',()=>{const me=JSON.parse(localStorage.getItem(D)||'null'),x=me&&mine.find(r=>r.id===me.id);if(!dt.open||!x)return;
f.name.value=x.name;f.ig.value=x.ig||'';f.when.value=x.when;f.rating.value=x.rating||0;paint(f.rating.value);f.text.value=x.text;chk();hint.innerHTML=x.ph&&x.ph.length?S(['Прежние фото останутся, если не выбрать новые','Yangi surat tanlanmasa, avvalgilari qoladi','The earlier photos stay unless you pick new ones']):S(UP3)});
f.closest('details').addEventListener('toggle',e=>{if(e.target.open)f.querySelector('input,textarea').focus()});
f.addEventListener('submit',async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(f)),b=f.querySelector('button'),err=f.querySelector('.rf-err');delete d.photos;
d.coach=f.dataset.coach;d.coachName=f.dataset.name;b.disabled=true;err.hidden=true;const me=JSON.parse(localStorage.getItem(D)||'null');if(me)d.edit=me.id;
try{d.photos=await Promise.all(files.map(x=>shrink(x,1600,.82)));const th=await Promise.all(files.map(x=>shrink(x,320,.7)));
const r=await fetch(f.action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
if(r.status===409){err.innerHTML=S(['Отзыв уже проверен редакцией, изменить его нельзя.','Sharh tahririyat tomonidan tekshirilgan, uni o‘zgartirib bo‘lmaydi.','The editors have already checked this review; it can’t be changed.']);localStorage.setItem(D,JSON.stringify({...me,at:0}));mine=mine.filter(q=>q.id!==me.id);localStorage.setItem(K,JSON.stringify(mine));err.hidden=false;chk();return}if(!r.ok)throw 0;const id=(await r.json()).id;
const prev=me&&mine.find(q=>q.id===me.id);const x={id,name:d.name.trim(),ig:igh(d.ig),when:d.when.trim(),rating:d.rating||'',text:d.text.trim(),ph:th.length?th:(prev?prev.ph:[]),at:prev?prev.at:Date.now()};
if(prev){mine=mine.filter(q=>q!==prev);document.querySelector('.rev li.pending')?.remove()}else localStorage.setItem(D,JSON.stringify({id,at:x.at}));mine.push(x);try{localStorage.setItem(K,JSON.stringify(mine))}catch{x.ph=[];localStorage.setItem(K,JSON.stringify(mine))}
show(x);heads(1);f.reset();paint(0);files=[];hint.innerHTML=S(UP3);pv.replaceChildren();pv.hidden=true;f.closest('details').open=false;mode();list().scrollIntoView({behavior:'smooth',block:'nearest'})}catch{err.hidden=false}chk()})})();"""


def court_tiny(c):
    """Coach catalog: the court in a word — short name without the part after «·» and the brackets; the full name is on the court card."""
    sh = c.get("short") or [c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")]
    return Le(*[re.sub(r"\s*\(.*\)$", "", x.split(" · ")[0]) for x in sh])


def court_n(c):
    """Court name in three languages, escaped."""
    return Le(c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru"))


CLUB_N3 = {"Бойцовский клуб": ("Бойцовский клуб", "Boytsovskiy klub", "Fight Club"),
           "Школа Ироды Тулягановой": ("Школа Ироды Тулягановой", "Iroda To‘laganova tennis maktabi", "Iroda Tulyaganova Tennis School"),
           "Теннисный клуб Карши": ("Теннисный клуб Карши", "Qarshi tennis klubi", "Karshi Tennis Club"),
           "Теннисный клуб Навои": ("Теннисный клуб Навои", "Navoiy tennis klubi", "Navoi Tennis Club"),
           "Спорткомплекс «Юнусабад»": ("Спорткомплекс «Юнусабад»", "Yunusobod sport majmuasi", "Yunusabad Sports Complex"),
           "Клуб социального предпринимательства": ("Клуб социального предпринимательства", "Ijtimoiy tadbirkorlik klubi", "Social Entrepreneurship Club")}


def club_n3(k):
    return CLUB_N3.get(k["n"], (k["n"],) * 3)


def club_n(k):
    return Le(*club_n3(k))


def stars_html(v):
    """Оценка из 10 = звёзды с половинками: 9 — четыре с половиной звезды."""
    if not v:
        return ""
    s = f"{v / 2:g}".replace(".", ",")
    return f'<span class="stars sm" style="--v:{v}" role="img" aria-label="Оценка {s} из 5"{attr(aria_label=[f"Оценка {s} из 5", f"Baho: {s} / 5", f"Rating {s} of 5"])}></span>'


VIDEO_LABEL = {"Занятие в зале": ("Занятие в зале", "Zaldagi mashg‘ulot", "Indoor lesson"), "Занятие на открытом корте": ("Занятие на открытом корте", "Ochiq kortdagi mashg‘ulot", "Lesson on an outdoor court"),
               "Тренировка в зале": ("Тренировка в зале", "Zaldagi trenirovka", "Indoor practice"), "Занятие на корте": ("Занятие на корте", "Kortdagi mashg‘ulot", "Lesson on court"),
               "На открытом корте": ("На открытом корте", "Ochiq kortda", "On an outdoor court")}
REV_ALT = ("Фото к отзыву", "Sharhga surat", "Review photo")


def rev_photos(ph):
    """До трёх фото к отзыву: img/reviews/<файл>."""
    return f'<div class="rev-ph">{"".join(f"<a href=\"/{esc(p)}\"><img src=\"/{esc(p)}\"{alt3(*REV_ALT)} loading=\"lazy\"></a>" for p in ph)}</div>' if ph else ""


# Одобренные отзывы: Worker дописывает их в reviews.json по кнопке «Опубликовать» в Telegram.
REVIEWS = json.loads((ROOT / "reviews.json").read_text(encoding="utf-8")) if (ROOT / "reviews.json").exists() else []


# Фото к отзывам (опубликованным, на модерации и в форме) открываются крупно в том же окне, что и фото ориентиров на картах.
REV_LB = ('<dialog class="lb" id="rev-photo"><form method="dialog"><button aria-label="Закрыть"' + attr(aria_label=["Закрыть", "Yopish", "Close"]) + '>×</button></form><img alt=""></dialog>'
          "<script>{const lb=document.getElementById('rev-photo'),im=lb.querySelector('img');"
          "lb.addEventListener('click',e=>{if(e.target===lb||e.target===im)lb.close()});"
          "document.addEventListener('click',e=>{const i=e.target.closest('.rev-ph img');if(!i)return;e.preventDefault();"
          "im.src=i.closest('a')?.href||i.src;im.alt=i.alt;lb.showModal()})}</script>")


def rev_who(r):
    """Reviewer name, linked to their Instagram when they gave it, then when they trained."""
    n = esc(r.get("n") or "")
    if r.get("ig"):
        n = f'<a href="https://www.instagram.com/{esc(r["ig"])}/" rel="noopener">{n}</a>'
    return "\u00a0· ".join(x for x in (n, esc(r.get("w") or "")) if x)


def coach_rate(t):
    """Catalog line: stars, average and number of reviews (COACHES[].reviews and reviews.json). The page script refreshes it from reviews.json."""
    revs = t.get("reviews", []) + [r for r in REVIEWS if r.get("coach") == t["id"]]
    rated = [float(r["r"]) for r in revs if r.get("r")]
    n = len(revs)
    if not n:
        return ""
    out = ""
    if rated:
        avg = sum(rated) / len(rated)
        s = f"{avg / 2:.1f}"
        out += f'<b>★ {L(s.replace(".", ","), s.replace(".", ","), s)}</b>'
    word = ru_plural(n, "отзыв", "отзыва", "отзывов")
    en = "review" if n == 1 else "reviews"
    out += f'<a class="coach-n" href="/trainers/{esc(t["id"])}/#reviews" aria-label="{n} {word}"{attr(aria_label=[f"{n} {word}", f"{n} ta sharh", f"{n} {en}"])}>({n})</a>'
    return f'<p class="meta coach-rate">{out}</p>'


def reviews_html(t):
    """Reviews block: approved reviews (COACHES[].reviews and reviews.json); the form sends a new one to the editors via REVIEW_URL."""
    name = t["n"][0]
    revs = t.get("reviews", []) + [r for r in REVIEWS if r.get("coach") == t["id"]]
    items = "".join(f'<li><p class="meta">{rev_who(r)}</p>{stars_html(r.get("r"))}<p class="rt">{esc(r["t"])}</p>{rev_photos(r.get("ph"))}</li>' for r in revs)
    body = (f'<h2 id="reviews">{L("Отзывы", "Sharhlar", "Reviews")}</h2><ul class="rev">{items}</ul>' if items else
            f'<h2 class="rev-h">{L("Занимались у тренера?", "Shu murabbiy bilan shug‘ullanganmisiz?", "Trained with this coach?")}</h2>'
            f'<p class="rev-ask">{L("Расскажите, как прошло.", "Qanday o‘tganini aytib bering.", "Tell us how it went.")}</p>')
    body += REV_LB
    if not REVIEW_URL:
        draft = quote(f"Отзыв о тренере: {name}\nМоё имя:\nКогда занимались:\nОценка от 1 до 5:\nОтзыв:")
        return (f'{body}<p><a class="btn" href="https://t.me/dandesdet?text={draft}" rel="noopener">Оставить отзыв</a></p>'
                '<p class="note">В Telegram откроется черновик. Нажмите «Отправить». Отзыв появится здесь после проверки редакцией.</p>')
    alt = " btn-alt" if t.get("book") or t.get("tel") or t.get("links") else ""  # главная кнопка — «Связаться с тренером», отзыв вторичен
    return (f'{body}<details class="rf"><summary class="btn{alt}">{L("Оставить отзыв", "Sharh qoldirish", "Leave a review")}</summary>'
            f'<form class="rf-form" action="{esc(REVIEW_URL)}" method="post" data-coach="{esc(t["id"])}" data-name="{esc(name)}">'
            f'<label><span>{L("Ваше имя", "Ismingiz", "Your name")}</span><input name="name" required maxlength="80" autocomplete="name"></label>'
            f'<label><span>{L("Instagram, по желанию", "Instagram, xohishga ko‘ra", "Instagram, optional")}</span><input name="ig" maxlength="80" placeholder="@username" autocomplete="off" autocapitalize="off" spellcheck="false"></label>'
            f'<label><span>{L("Когда занимались", "Qachon shug‘ullangansiz", "When you trained")}</span><input name="when" maxlength="80" placeholder="Например, осенью 2026"{attr(placeholder=["Например, осенью 2026", "Masalan, 2026-yil kuzida", "For example, autumn 2026"])}></label>'
            f'<div class="rf-rate"><span>{L("Оценка", "Baho", "Rating")}</span><span class="rate"><span class="stars"></span>'
            f'<input type="range" name="rating" min="0" max="10" step="1" value="0" aria-label="Оценка, звёзды от половины до пяти"{attr(aria_label=["Оценка, звёзды от половины до пяти", "Baho: yarimtadan beshtagacha yulduz", "Rating, from half a star to five"])}></span>'
            '<span class="rf-val"></span></div>'
            f'<label><span>{L("Отзыв", "Sharh", "Review")}</span><textarea name="text" required minlength="10" maxlength="2000" rows="5"></textarea></label>'
            '<div class="rf-add"><label class="rf-btn"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>' + L("Добавить фото", "Surat qo‘shish", "Add photos") + '<input type="file" name="photos" accept="image/*" multiple></label><span>' + L("С тренером на тренировке, до трёх", "Mashg‘ulotda murabbiy bilan, uchtagacha", "With the coach at practice, up to three") + '</span></div><div class="rev-ph rf-ph" hidden></div>'
            '<input class="hp" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">'
            f'<p><button class="btn" type="submit">{L("Отправить", "Yuborish", "Send")}</button></p>'
            f'<p class="note rf-err" hidden>{L("Не получилось отправить. Попробуйте ещё раз чуть позже.", "Yuborib bo‘lmadi. Birozdan keyin qayta urinib ko‘ring.", "Couldn’t send. Please try again a little later.")}</p>'
            f'<p class="note">{L("Отзыв появится на сайте после проверки редакцией.", "Sharh tahririyat tekshiruvidan keyin saytda paydo bo‘ladi.", "The review will appear on the site after the editors check it.")}</p></form></details>'
            f'<script>{REVIEW_JS}</script>')


LANG3 = {"ru": ("русский", "rus tili", "Russian"), "uz": ("узбекский", "o‘zbek tili", "Uzbek"), "en": ("английский", "ingliz tili", "English")}
KIND3 = {"women": ("для женщин", "ayollar uchun", "for women"), "men": ("для мужчин", "erkaklar uchun", "for men"), "kids": ("для детей", "bolalar uchun", "for kids"),
         "adults": ("для взрослых", "kattalar uchun", "for adults"), "group": ("группы", "guruhda", "group"), "private": ("индивидуально", "yakka tartibda", "private"),
         "sparring": ("спарринг", "sparring", "sparring"),
         "visit": ("выезд в клуб ученика", "o‘quvchi klubiga borish", "visits to the student’s club")}
up1 = lambda x: x[:1].upper() + x[1:]


def coach_media_url(path):
    """Version replaced videos and posters so browser caches cannot keep the old edit."""
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
    return "/" + esc(path) + "?v=" + digest


COACH_CSS = """/* Профиль тренера: сетка коротких фактов, разделы с заголовками, крупные цифры, кнопка связи */
.coach-page h2{font-size:22px;font-weight:600;line-height:1.25;margin:0 0 10px}.coach-page #reviews,.coach-page .rev-h{margin-top:36px;padding-top:36px;border-top:1px solid var(--line)}
.coach-portrait{object-position:50% var(--y)}@media(min-width:901px){.coach-portrait{object-position:50% var(--y43)}}
.coach-prof{margin-top:28px;display:grid;gap:36px}.coach-prof>*{margin:0;min-width:0}.coach-prof :is(p,li){max-width:66ch;line-height:1.55;text-wrap:pretty}.coach-prof section{padding:0}.coach-prof section p{margin:0 0 12px}.coach-prof section>:last-child{margin-bottom:0}
.coach-facts{grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:24px;padding-bottom:28px;border-bottom:1px solid var(--line)}.coach-facts dt{font-size:14px;line-height:1.4;margin-bottom:4px}.coach-facts dd{margin:0;line-height:1.5;text-wrap:pretty}
.coach-nums{list-style:none;display:flex;flex-wrap:wrap;gap:16px 40px;margin:0 0 16px;padding:0}.coach-nums li{flex:0 1 180px}.coach-nums b{display:block;font:500 44px/1.1 'Literata',Georgia,serif;letter-spacing:-.02em;font-variant-numeric:lining-nums}.coach-nums li>span{display:block;margin-top:4px;font-size:14px;line-height:1.4;color:var(--muted)}
.coach-contact ul{list-style:none;display:flex;flex-wrap:wrap;gap:8px 28px;margin:0;padding:0}.coach-prof .coach-videos{margin:0}.coach-prof .coach-contact{margin-bottom:-16px}.coach-cta .btn{min-height:48px;padding-inline:24px}
@media(max-width:600px){.coach-prof{gap:32px}.coach-facts{grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 16px;padding-bottom:24px}.coach-facts dd{hyphens:none}.coach-nums{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px 16px}.coach-contact ul{display:grid;gap:10px}.coach-cta{position:sticky;bottom:0;z-index:5;background:#fff;padding:10px 0 calc(10px + env(safe-area-inset-bottom))}.coach-cta .btn{width:100%;justify-content:center}}
"""

# Разделы профиля в порядке показа. Ключ задают t["dh"] (по одному на абзац d) и sections[].k; у раздела со своим h порядок — как в данных, после этих.
COACH_H = {
    "about": ("О тренере", "Murabbiy haqida", "About the coach"),
    "edu": ("Квалификация", "Malakasi", "Qualifications"),
    "career": ("Достижения", "Yutuqlari", "Achievements"),
    "students": ("Результаты учеников", "Shogirdlari natijalari", "Students’ results"),
    "work": ("Тренерская работа", "Murabbiylik faoliyati", "Coaching work"),
    "approach": ("Подход к тренировкам", "Mashg‘ulotlarga yondashuv", "Coaching approach"),
    "where": ("Где тренирует", "Qayerda mashq qildiradi", "Location"),
}


def coach_paras(x3):
    """Three languages; an empty line inside starts a new paragraph."""
    p3 = [(x or x3[0]).split("\n\n") for x in x3]
    return "".join(f'<p>{L(*[rich(p3[i][k] if k < len(p3[i]) else "") for i in range(3)])}</p>\n' for k in range(max(map(len, p3)))) if x3[0] else ""


def coach_facts(t, by_id):
    """Short facts beside the photo (<dl> grid), the subtitle with the club linked, and contact links. Skips what the subtitle already says."""
    sub = t.get("sub") or []
    said = plain(sub[0]).lower() if sub else ""
    items = []
    if t.get("y") and re.match(r"\d+", str(t["y"])).group() not in re.findall(r"\d+", said):
        yv = str(t["y"])
        items.append((("Стаж", "Tajriba", "Experience"), L(yv + " " + ru_plural(int(re.match(r"\d+", yv).group()), "год", "года", "лет"), yv + " yil", yv + " years")))
    club = next((k for k in CLUBS if k["id"] == t.get("club")), None)
    head3 = [rich(x) for x in sub]
    if club:
        link = lambda n: f'<a href="/clubs/{club["id"]}/">{esc(n)}</a>'
        if sub and all(esc(n) in x for n, x in zip(club_n3(club), head3)):  # клуб назван в подзаголовке — ссылка там же
            head3 = [x.replace(esc(n), link(n), 1) for n, x in zip(club_n3(club), head3)]
        elif f'/clubs/{club["id"]}/' not in t["d"][0]:
            items.append((R["club"], f'<a href="/clubs/{club["id"]}/">{club_n(club)}</a>'))
    # A court named like the club (TENS.Club) would repeat the «Клуб» row; the club page links to it.
    courts = [by_id[i] for i in t.get("courts", []) if i in by_id and not (club and by_id[i].get("ru") == club["n"])]
    place = [f'<a href="/courts/{c["id"]}/">{court_n(c)}</a>' for c in courts]
    if t.get("place"):  # корт без своей страницы на сайте: [ru, uz, en]
        place.append(L(*t["place"]))
    if place:
        items.append((("Основные корты", "Asosiy kortlar", "Main courts") if len(place) > 1 else ("Основной корт", "Asosiy kort", "Main court"), "<br>".join(place)))
    who = t.get("for", [])
    if "women" in who and "men" in who:  # both: «взрослые», not two separate words
        who = [x for x in who if x not in ("women", "men")] + ["adults"]
    stems = {"kids": ("дет", "юниор", "подрост"), "adults": ("взросл",), "women": ("женщин",), "men": ("мужчин",)}
    if who and not all(any(w in said + " " + plain(t["d"][0]).lower() for w in stems[x]) for x in who):  # сказано в подзаголовке или описании
        names = {"kids": ("дети", "bolalar", "children"), "adults": ("взрослые", "kattalar", "adults"), "women": ("женщины", "ayollar", "women"), "men": ("мужчины", "erkaklar", "men")}
        items.append((("Ученики", "O‘quvchilar", "Students"), Lt([up1(j.join(names[x][i] for x in who)) for i, j in enumerate((" и ", " va ", " and "))])))
    if t.get("fmt"):
        items.append((("Формат", "Format", "Format"), Lt([up1(", ".join(KIND3[x][i] for x in t["fmt"])) for i in range(3)])))
    if t.get("lang"):
        items.append((("Языки", "Tillar", "Languages") if len(t["lang"]) > 1 else ("Язык", "Til", "Language"), Lt([up1(", ".join(LANG3[x][i] for x in t["lang"])) for i in range(3)])))
    if t.get("free"):
        items.append((R["free"], Lt(t["free"]) if isinstance(t["free"], list) else esc(t["free"])))
    items += [(tuple(lab), L(*[rich(v) for v in val])) for lab, val in t.get("facts", [])]  # ([ru, uz, en], [ru, uz, en]), ссылки как в d
    if t.get("src"):
        items.append((R["src"], Lt(t["src"]) if isinstance(t["src"], list) else esc(t["src"])))
    grid = '<dl class="coach-facts">' + "".join(f"<div><dt>{Lt(k)}</dt><dd>{v}</dd></div>" for k, v in items) + "</dl>\n" if items else ""
    return grid, L(*head3) if head3 else "", [(u, ("Telegram " if k == "tg" else "") + n) for u, k, n in t.get("links", [])]


def coach_story(t):
    """Long texts as titled sections; figures (nums) are set large. d paragraphs take their section from dh; without dh and sections d stays a plain lead."""
    d3 = [(t["d"][i] if len(t["d"]) > i and t["d"][i] else t["d"][0]).split("\n\n") for i in range(3)]
    dh, secs = t.get("dh", []), t.get("sections", [])
    if not dh and not secs:
        return coach_paras(["\n\n".join(x) for x in d3])
    groups = {}  # ключ раздела -> [заголовок, цифры, абзацы]
    for k in range(len(d3[0]) if d3[0][0] else 0):
        h = dh[k] if k < len(dh) else "about"
        key, nums = (h["k"], h.get("nums", [])) if isinstance(h, dict) else (h, [])
        if key == "contact":  # показывает coach_contact
            continue
        g = groups.setdefault(key, [COACH_H[key], [], ""])
        g[1] += nums
        g[2] += "" if nums else coach_paras([x[k] for x in d3])  # цифры заменяют свой абзац
    for n, x in enumerate(secs):
        g = groups.setdefault(x.get("k") or f"own{n}", [COACH_H[x["k"]] if x.get("k") else x["h"], [], ""])
        g[1] += x.get("nums", [])
        g[2] += coach_paras(x["t"]) if x.get("t") else ""
    order = list(COACH_H)
    out = ""
    for key, (h, nums, text) in sorted(groups.items(), key=lambda kv: order.index(kv[0]) if kv[0] in order else len(order)):
        figs = '<ul class="coach-nums">' + "".join(f'<li><b>{esc(v)}</b> <span>{L(*[rich(c) for c in cap])}</span></li>' for v, cap in nums) + "</ul>\n" if nums else ""
        out += f"<section>\n<h2>{L(*h)}</h2>\n{figs}{text}</section>\n"
    return out


COACH_CTA = ("Связаться с тренером", "Murabbiy bilan bog‘lanish", "Contact the coach")


def coach_main(t):
    """The main way to reach a coach."""
    by = {k: u for u, k, _ in reversed(t.get("links", []))}
    return t.get("book") or by.get("tg") or by.get("wa") or (f'tel:{t["tel"][0]}' if t.get("tel") else "") or by.get("ig")


def coach_contact(t, links):
    """Contacts and the main action. On phones the button stays at the bottom of the screen while the profile is read."""
    tels = t.get("tel") or []
    main = coach_main(t)
    if not main:
        return ""
    ways = [f'<a href="tel:{esc(x)}">{fmt_tel(x)}</a>' for x in tels] + [link_html(u, n) for u, n in links]
    dh = t.get("dh", [])
    d3 = [x.split("\n\n") for x in t["d"]]
    note = "".join(coach_paras([x[k] for x in d3]) for k, h in enumerate(dh) if h == "contact")
    return (f'<section class="coach-contact">\n<h2>{L("Контакты", "Aloqa", "Contacts")}</h2>\n{note}'
            + '<ul>' + "".join(f"<li>{w}</li>" for w in ways) + "</ul>\n</section>\n"
            + cta(main, COACH_CTA, "coach-cta"))


def trainer_page(t, by_id):
    """Static trainer page /trainers/<id>/ (RU), the trainer's own address."""
    tid = t["id"]
    folder = ROOT / "trainers" / tid
    folder.mkdir(parents=True, exist_ok=True)
    name, desc = t["n"][0], plain(t["d"][0] or (t.get("sub") or [""])[0]).replace("\n\n", " ")
    image = ""
    portrait = ""
    page_photo = t.get("photo_page") or t.get("photo")  # широкое фото для страницы тренера, если вертикальное не влезает
    if page_photo and (ROOT / page_photo).is_file():
        with Image.open(ROOT / page_photo) as im:
            ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (1200, 630), centering=(0.5, face_y(page_photo, 1200 / 630))).save(folder / "preview.jpg", quality=82)
        image = f"{SITE}trainers/{tid}/preview.jpg"
    url = f"{SITE}trainers/{tid}/"
    city, city_n, back, back_t = t.get("city") or ("Ташкенте", "Ташкент", "/trainers/", ("Все тренеры", "Barcha murabbiylar", "All coaches"))
    if image:
        styles = (["max-width:412px"] if t.get("small_photo") else []) + [f"--y:{face_y(page_photo):.0%}", f"--y43:{face_y(page_photo, 4 / 3):.0%}"]
        small = ' style="' + ";".join(styles) + '"' if styles else ""
        portrait = f'<img class="ph coach-portrait" decoding="sync" src="/{page_photo}"{coach_alt(t["n"], city_n)}{small}>'

    videos = ""
    if t.get("videos"):
        cards = "".join(f'<figure><a class="coach-video-open" href="{coach_media_url(v["src"])}" data-poster="{coach_media_url(v["poster"])}" aria-label="Смотреть видео: {esc(v["label"])}"{attr(aria_label=["Смотреть видео: " + v["label"], "Videoni ko‘rish: " + VIDEO_LABEL.get(v["label"], (v["label"],) * 3)[1], "Watch the video: " + VIDEO_LABEL.get(v["label"], (v["label"],) * 3)[2]])}><img src="{coach_media_url(v["poster"])}"{alt3(*VIDEO_LABEL.get(v["label"], (v["label"],) * 3))} width="140" height="249" loading="lazy"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 3v18l15-9z"/></svg></a></figure>' for v in t["videos"])
        videos = ('<section aria-label="Видео занятий"' + attr(aria_label=["Видео занятий", "Mashg‘ulot videolari", "Lesson videos"]) + '><div class="coach-videos">' + cards + '</div></section>'
                  '<script src="/scripts/coach-video.js?v=1" defer></script>')

    n3 = [t["n"][i] if len(t["n"]) > i and t["n"][i] else name for i in range(3)]
    title = (f"{name} — тренер по теннису в {city} · Tennis Daily",) + (
        (f"{n3[1]} — Toshkentdagi tennis murabbiyi · Tennis Daily", f"{n3[2]}, tennis coach in Tashkent · Tennis Daily") if not t.get("city") else (f"{name} — тренер по теннису в {city} · Tennis Daily",) * 2)
    facts, after, links = coach_facts(t, by_id)
    sub = f'<p class="lead">{after}</p>\n' if after else ""
    profile = f'<div class="coach-prof">\n{coach_story(t)}{videos}{coach_contact(t, links)}</div>'
    ld = {"@context": "https://schema.org", "@type": "Person", "name": name, "jobTitle": "Тренер по теннису",
          "description": desc, "url": url, "image": image or None, "telephone": (t.get("tel") or [None])[0],
          "sameAs": [u for u, _, _ in t.get("links", [])]}
    (folder / "index.html").write_text(head(title, desc, url, image) +
        ld_json({k: v for k, v in ld.items() if v}) + f"""
<style>{COACH_CSS}</style>
{FIRST.strip()}
</head>
<body>
<main class="prof coach-page">
{TOP.replace("{NAV}", NAV_T)}
{hero(f"""<h1 class="coach-name">{coach_n(t, page=True)}</h1>
{sub}{cta(coach_main(t), COACH_CTA, "pf-cta pf-coach")}""", portrait, facts)}
<div id="first"></div>
{profile}
{reviews_html(t)}
<p><a href="{back}">{Lt(back_t) if isinstance(back_t, tuple) else back_t}</a></p>
<p class="note">{note_edit("тренерах", "Murabbiylar", "coach")}</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Каталоги показывают только главное — первую фразу описания; детали на странице тренера или клуба.
# Где первая фраза слабая, задаём свою; пустая строка — описания в каталоге нет.
CATALOG_SHORT = {  # (ru, uz, en)
    "timur-salikhov": ("КМС, 8 лет тренерского опыта. Дети и взрослые любого уровня.", "Sport ustaligiga nomzod, 8 yillik murabbiylik tajribasi. Har qanday darajadagi bolalar va kattalar.", "Candidate Master of Sport, 8 years of coaching. Kids and adults of any level."),
    "samandar-azamatov": ("КМС, тренирует подростков и взрослых любого уровня.", "Sport ustaligiga nomzod, har qanday darajadagi o‘smirlar va kattalarni o‘qitadi.", "Candidate Master of Sport, coaches teenagers and adults of any level."),
    "zaynab-djalilova": ("Дети и взрослые: индивидуально и в группах.", "Bolalar va kattalar: yakka tartibda va guruhda.", "Kids and adults, private and group lessons."),
    "djanibek-orazaliev": ("Чемпион Узбекистана, готовит юниоров к профессиональной карьере.", "O‘zbekiston chempioni, yoshlarni professional faoliyatga tayyorlaydi.", "Champion of Uzbekistan, prepares juniors for a professional career."),
    "alexander-beglaryan": ("Дети и взрослые: с нуля до подготовки к соревнованиям.", "Bolalar va kattalar: noldan musobaqalarga tayyorgarlikkacha.", "Kids and adults, from scratch to competition prep."),
    "abbos-sadykov": ("Призёр республиканских и международных юниорских турниров, работает с игроками любого уровня.", "Respublika va xalqaro yoshlar turnirlari sovrindori, har qanday darajadagi o‘yinchilar bilan ishlaydi.", "Medallist at national and international junior events, works with players of any level."),
    "farkhod-gulyamov": ("Играл за сборную Узбекистана на Кубке Дэвиса 1994, тренирует больше 35 лет.", "1994-yilgi Devis kubogida O‘zbekiston terma jamoasida o‘ynagan, 35 yildan ortiq murabbiylik qiladi.", "Played for Uzbekistan at the 1994 Davis Cup, coaching for over 35 years."),
    "igor-shelyakin": ("Тренер ITF Level 3, основатель Smart Tennis School.", "ITF Level 3 murabbiyi, Smart Tennis School asoschisi.", "ITF Level 3 coach, founder of Smart Tennis School."),
    "sardor-madrakhimov": ("Учит с нуля до уверенной игры, больше 7 лет опыта.", "Noldan ishonchli o‘yingacha o‘rgatadi, 7 yildan ortiq tajriba.", "Teaches from scratch to confident play, over 7 years of experience."),
    "crown": ("Тренирует Олег Ким, занятия на нескольких площадках города.", "Murabbiy — Oleg Kim, mashg‘ulotlar shaharning bir nechta maydonida.", "Coached by Oleg Kim, lessons at several venues in the city."),
    "kamila-erkhodzhaeva": ("Сертифицированный тренер, играет турниры.", "Sertifikatlangan murabbiy, turnirlarda o‘ynaydi.", "Certified coach, plays tournaments."),
    "smart-tennis": ("Школа для юниоров и взрослых любителей, первое занятие бесплатно.", "Yoshlar va havaskor kattalar uchun maktab, birinchi mashg‘ulot bepul.", "School for juniors and adult amateurs, the first lesson is free."),
    "saida-urinbaeva": ("Тренирует детей с 5 лет и женщин. Стаж 14 лет, высшая тренерская категория.", "5 yoshdan bolalar va ayollarni o‘qitadi. 14 yillik tajriba, oliy toifali murabbiy.", "Coaches kids from 5 and women. 14 years of experience, top coaching grade."),
}


def catalog_line(i, d):
    """d: (ru, uz, en) descriptions; the catalog and the site search show the first sentence of each."""
    d = list(d) + [d[0]] * (3 - len(d))
    first = lambda x: re.split(r"(?<=[.!?])\s+(?=[А-ЯЁA-Z«‘O‘G‘])", plain(x))[0]
    return list(CATALOG_SHORT[i]) if i in CATALOG_SHORT else [first(x or d[0]) for x in d]


def catalog_text(i, d):
    t = catalog_line(i, d)
    return f"<p>{Le(*t)}</p>" if t and t[0] else ""


CITY3 = {"Ташкент": ("Ташкент", "Toshkent", "Tashkent"), "Фергана": ("Фергана", "Farg‘ona", "Fergana")}


def coach_alt(n, city):
    n, c = (n if isinstance(n, (list, tuple)) else t3(n)), CITY3[city]
    return alt3(f"{n[0]}, тренер по теннису, {c[0]}", f"{n[1]}, tennis murabbiyi, {c[1]}", f"{n[2]}, tennis coach, {c[2]}")


FACES = json.loads((ROOT / "scripts" / "faces.json").read_text(encoding="utf-8"))


def face_y(photo, ratio=16 / 9):
    """Доля object-position по вертикали, при которой лицо в блоке ratio видно целиком, с волосами и подбородком."""
    if photo not in FACES:
        raise SystemExit(f"{photo}: нет рамки лица, запустите scripts/faces.py")
    with Image.open(ROOT / photo) as im:
        view = im.width / ratio / im.height  # какая часть высоты фото видна
    if view >= 1:
        return 0.5
    _, y, _, h = FACES[photo]
    top, bottom = max(0, y - 0.25 * h), min(1, y + 1.08 * h)
    if bottom - top > view:
        raise SystemExit(f"{photo}: лицо не помещается в блок целиком, нужно более широкое фото (photo_page)")
    start = min(max(y + h / 2 - 0.45 * view, bottom - view, 0), top, 1 - view)
    return start / (1 - view)


def face_frame(photo, ratio=3 / 4):
    """Кадр карточки в выдаче поиска: [ширина, левый край, верх] картинки в % блока. Лицо целиком, головы у всех примерно одного размера."""
    with Image.open(ROOT / photo) as im:
        W, H = im.size
    x, y, w, h = FACES[photo]
    ch = min(max(h * H / 0.34, 480), H, W / ratio)  # высота кадра в пикселях снимка; мельче 480 не режем — будет мыло
    cw = ch * ratio
    left = min(max((x + w / 2) * W - cw / 2, 0), W - cw)
    top = min(max((y + h / 2) * H - 0.42 * ch, 0), H - ch)
    return [round(100 * W / cw, 1), round(-100 * left / cw, 1), round(-100 * top / ch, 1)]


def coach_n(t, page=False):
    """Coach name (HTML); on the coach page the verified badge follows the last word, with a tooltip on hover and tap. Cards have no badge."""
    n3 = [t["n"][i] if len(t["n"]) > i and t["n"][i] else t["n"][0] for i in range(3)]
    if not page:
        return Le(*n3)
    out = []
    for n, v in zip(n3, ("Проверенный профиль", "Tasdiqlangan profil", "Verified profile")):
        first, _, last = esc(n).rpartition(" ")
        out.append(f'{first} <span class="ver-w">{last}<span class="ver" role="img" aria-label="{v}" tabindex="0"></span></span>')
    return L(*out)


def coach_thumb(t):
    photo = t.get("photo_page") or t.get("photo")
    if not photo or not (ROOT / photo).is_file():
        return ""
    return f'<img class="ph" src="/{esc(photo)}"{alt3(*t["n"])} loading="lazy" style="object-position:50% {face_y(photo):.0%}">'


# Поиск, фильтры и сортировка каталога тренеров; поведение — scripts/coach-filter.js, стили — styles/editorial.css.
# Вариант фильтра появляется, только если подходит хотя бы одному тренеру. Третье поле — подпись на выбранном фильтре.
COACH_FOR = [("adults", ("Взрослые", "Kattalar", "Adults"), ("Для взрослых", "Kattalar uchun", "For adults")),
             ("kids", ("Дети", "Bolalar", "Kids"), ("Для детей", "Bolalar uchun", "For kids")),
             ("men", ("Мужчины", "Erkaklar", "Men"), ("Для мужчин", "Erkaklar uchun", "For men")),
             ("women", ("Женщины", "Ayollar", "Women"), ("Для женщин", "Ayollar uchun", "For women"))]
COACH_FMT = [("private", ("Индивидуальные", "Yakka", "Private"), None), ("group", ("Групповые", "Guruh", "Group"), None), ("sparring", ("Спарринг", "Sparring", "Sparring"), None)]
COACH_VISIT = [("1", ("Выезжает на корт клиента", "Siz aytgan kortga boradi", "Travels to your court"), ("Выезд на корт", "Kortga boradi", "Travels to you"))]
ICON_SEARCH = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
# Lucide sliders-horizontal
ICON_SLIDERS = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 4h-7M10 4H3M21 12h-9M8 12H3M21 20h-5M12 20H3M14 2v4M8 10v4M16 18v4"/></svg>'


def coach_for(t):
    """Взрослые — тренер занимается и с мужчинами, и с женщинами; только с женщинами — это «Женщины»."""
    f = set(t.get("for", []))
    if "adults" in f or {"men", "women"} <= f:
        f |= {"adults", "men", "women"}
    return f


def coach_places(trainers, by_id):
    """Корты и клубы тренеров одним списком: место с тем же названием (клуб Tens и корт Tens) — один вариант. Чаще встречается — выше."""
    places = {}
    for t in trainers:
        own = [(i, [re.sub(r"\s*\(.*\)$", "", x.split(" · ")[0]) for x in (c.get("short") or [c["ru"], c.get("uz") or c["ru"], c.get("en") or c["ru"]])])
               for i in t.get("courts", []) if (c := by_id.get(i))]
        own += [(k["id"], list(CLUB_N3.get(k["n"], (k["n"],) * 3))) for k in CLUBS if k["id"] == t.get("club")]
        for i, n in own:
            places.setdefault(n[0].lower().replace("ё", "е"), {"id": i, "n": n, "t": set()})["t"].add(t["id"])
    return sorted(places.values(), key=lambda x: (-len(x["t"]), x["n"][0].lower()))


def coach_hints(places, by_id):
    """Примеры запросов под полем поиска: самый частый корт, самый частый клуб и по одному запросу на остальные темы. Число тренеров и показ — coach-filter.js."""
    court = next(p["n"] for p in places if p["id"] in by_id)
    club = next(p["n"] for p in places if p["id"] not in by_id)
    words = [court, club, ("для детей", "bolalar uchun", "for kids"), ("в группе", "guruhda", "group"),
             ("на английском", "ingliz tilida", "in English"), ("спарринг", "sparring", "sparring")]
    return (f'<div class="cf-hints" role="group"{attr(aria_label=["Примеры запросов", "So‘rov namunalari", "Example searches"])} hidden><p>{L("Например", "Masalan", "For example")}</p><div class="cf-opts">'
            + "".join(f'<button type="button" class="cf-hint">{Le(*w)} <b></b></button>' for w in words) + "</div></div>")


def coach_find(t, by_id):
    """По чему ищут тренера, кроме условий фильтра: имя, корты и клуб полностью, после «||» — строка карточки и подзаголовок; всё на трех языках."""
    found = [*t["n"]]
    for i in t.get("courts", []):
        if c := by_id.get(i):
            found += [c["ru"], c.get("uz") or "", c.get("en") or "", *(c.get("short") or [])]
    for k in CLUBS:
        if k["id"] == t.get("club"):
            found += club_n3(k)
    return " | ".join(dict.fromkeys(x for x in found if x)) + " || " + " | ".join(plain(x) for x in [*t["f"], *t.get("sub", [])])


def coach_tools(trainers, places, data, by_id):
    def option(name, value, label, chip, far=False):
        return (f'<label class="cf-o{" far" if far else ""}"><input type="checkbox" name="{name}" value="{value}"><span>{Le(*label)}</span>'
                + (f"<template>{Le(*chip)}</template>" if chip else "") + "</label>")

    def group(name, legend, options, short=0):
        options = [o for o in options if any(o[0] in d[name] for d in data.values())]
        more = len(options) - short if short else 0
        return (f'<fieldset class="cf-g {name}"><legend>{L(*legend)}</legend><div class="cf-opts{" short" if more > 0 else ""}">'
                + "".join(option(name, *o, far=more > 0 and i >= short) for i, o in enumerate(options))
                + (f'<button type="button" class="cf-more">{L(f"Ещё {more}", f"Yana {more} ta", f"{more} more")}</button>' if more > 0 else "") + "</div></fieldset>")

    langs = [(k, tuple(upfirst(x) for x in (v[0], {"ru": "rus", "uz": "o‘zbek", "en": "ingliz"}[k], v[2])), None) for k, v in LANG3.items()]
    n = len(trainers)
    count = L(f"{n}\u00a0{ru_plural(n, 'тренер', 'тренера', 'тренеров')}", f"{n}\u00a0nafar murabbiy", f"{n}\u00a0coaches")
    orders = [("", ("По умолчанию", "Odatiy tartib", "Default order")), ("years", ("По тренерскому стажу", "Murabbiylik staji bo‘yicha", "By coaching experience")),
              ("merit", ("По достижениям", "Yutuqlar bo‘yicha", "By achievements"))]
    return f"""<form class="cf" id="coach-find" role="search">
<div class="cf-bar">
<label class="cf-q">{ICON_SEARCH}<input type="search" name="q" autocomplete="off" enterkeyhint="search"{attr(aria_label=["Поиск по имени, корту, клубу или языку", "Ism, kort, klub yoki til bo‘yicha qidirish", "Search by name, court, club or language"])} placeholder=" "><span class="cf-ph" aria-hidden="true"><span class="s">{L("Имя или корт", "Ism yoki kort", "Name or court")}</span><span class="l">{L("Имя, корт, клуб или язык", "Ism, kort, klub yoki til", "Name, court, club or language")}</span></span></label>
{coach_hints(places, by_id)}
<button type="button" class="cf-open" aria-haspopup="dialog" aria-expanded="false" aria-controls="cf-panel">{ICON_SLIDERS}{L("Фильтры", "Filtrlar", "Filters")}<b class="cf-n" hidden></b></button>
<dialog class="cf-panel" id="cf-panel" aria-labelledby="cf-title" tabindex="-1"><div class="cf-in">
<div class="cf-head"><h2 id="cf-title">{L("Фильтры", "Filtrlar", "Filters")}</h2><button type="button" class="cf-reset" hidden>{L("Сбросить всё", "Tozalash", "Reset all")}</button><button type="button" class="cf-x"{attr(aria_label=["Закрыть", "Yopish", "Close"])}><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div>
<div class="cf-body">
{group("place", ("Клуб или корт", "Klub yoki kort", "Club or court"), [(p["id"], p["n"], None) for p in places], 8)}
{group("for", ("Кого тренирует", "Kimlar uchun", "Who they coach"), COACH_FOR)}
{group("fmt", ("Формат тренировок", "Mashg‘ulot turi", "Lesson format"), COACH_FMT)}
{group("speaks", ("Язык общения", "Muloqot tili", "Language"), langs)}
{group("visit", ("Дополнительно", "Qo‘shimcha", "Extra"), COACH_VISIT)}
</div>
<div class="cf-foot"><button type="button" class="cf-show">{count}</button></div>
</div></dialog>
</div>
<div class="cf-row"><p class="cf-count" role="status">{count}</p><div class="cf-chips"></div>
<label class="cf-sort"><span class="vh">{L("Сортировка", "Saralash", "Sort by")}</span><select name="sort">{"".join(f'<option value="{v}"{attr(label=list(t))}>{t[0]}</option>' for v, t in orders)}</select></label></div>
</form>"""


def trainers_landing(trainers, by_id):
    url = f"{SITE}trainers/"
    title = ("Тренеры по теннису в Ташкенте · Tennis Daily", "Toshkentdagi tennis murabbiylari · Tennis Daily", "Tennis coaches in Tashkent · Tennis Daily")
    desc = "Тренеры по теннису в Ташкенте: на каких кортах занимаются и как записаться."
    items = []
    places = coach_places(trainers, by_id)
    data = {t["id"]: {"place": [p["id"] for p in places if t["id"] in p["t"]], "for": sorted(coach_for(t)), "speaks": t.get("lang", []),
                      "fmt": [f for f in t.get("fmt", []) if f != "visit"], "visit": ["1"] if "visit" in t.get("fmt", []) else []} for t in trainers}
    for t in trainers:
        # Карточка как на главной: фото на всю карточку, стеклянная панель одной высоты; вся карточка — ссылка на страницу тренера.
        courts = ", ".join(f'<a href="/courts/{i}/">{court_tiny(by_id[i])}</a>' for i in t.get("courts", []) if i in by_id)
        photo = ""
        if t.get("photo") and (ROOT / t["photo"]).is_file():
            pos = "top" if t.get("photo_top") else "30%"
            frame = (f'inset:auto;left:{t["photo_card"][1]}%;top:{t["photo_card"][2]}%;width:{t["photo_card"][0]}%;height:auto;max-width:none' if t.get("photo_card")
                     else f'object-position:center {pos};transform:scale({float(t.get("photo_zoom") or 1)})')
            fill = t.get("photo_card") and len(t["photo_card"]) > 3
            photo = ((f'<img class="coach-bg coach-fill" src="/{esc(t["photo"])}" alt="" loading="lazy">' if fill else '')
                     + f'<img class="coach-bg{" coach-fade" if fill else ""}" src="/{esc(t["photo"])}"{alt3(*t["n"])} loading="lazy" style="{frame}">')
        years = ""
        if t.get("y"):
            yv = str(t["y"])
            yn = int(re.match(r"\d+", yv).group())
            years = f'<span>{L(yv + " " + ru_plural(yn, "год", "года", "лет") + " стажа", yv + " yil tajriba", yv + " years coaching")}</span>'
        items.append(f'<li class="coach-glass" data-coach="{esc(t["id"])}" data-find="{esc(coach_find(t, by_id))}" data-years="{coach_years(t)}" data-merit="{t.get("m", 0)}"{"".join(f' data-{g}="{" ".join(v)}"' for g, v in data[t["id"]].items())}>{photo}<a class="coach-hit" href="/trainers/{t["id"]}/" aria-label="{esc(t["n"][0])}"></a><div class="coach-panel">'
                     f'<h3>{coach_n(t)}</h3><p class="coach-sub">{Le(*t["f"])}</p>'
                     f'<p class="meta coach-where{"" if courts else " none"}">{courts}</p>'
                     f'<div class="coach-bottom">{years}<span class="coach-pill" aria-hidden="true">{L("Профиль", "Profil", "Profile")}&nbsp;→</span></div></div></li>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Тренеры по теннису в Ташкенте",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}trainers/{t['id']}/", "name": t["n"][0]}
                              for i, t in enumerate(trainers)]}
    folder = ROOT / "trainers"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        ld_json(ld) + f"""
<link rel="preload" as="script" href="/scripts/coach-filter.js?v=4">
<script>if(/[?&](q|place|for|fmt|speaks|visit|sort)=/.test(location.search))document.documentElement.classList.add('cf-wait')</script>
<style>
{coach_add_css()}
</style>
</head>
<body>
<main class="cat">
{TOP.replace("{NAV}", NAV_T)}
<h1>{L("Тренеры в Ташкенте", "Toshkentdagi murabbiylar", "Coaches in Tashkent")}</h1>
<p class="lead">{L("На каких кортах занимаются и как записаться.", "Qaysi kortlarda mashg‘ulot o‘tkazishadi va qanday yozilish mumkin.", "Where they teach and how to sign up.")}</p>
{coach_tools(trainers, places, data, by_id)}
<div class="cf-list">
<div class="cf-empty" id="coach-empty" hidden><h2>{L("Никого не нашлось", "Hech kim topilmadi", "No coaches found")}</h2><p>{L("Измените запрос или фильтры.", "So‘rov yoki filtrlarni o‘zgartiring.", "Change the search or the filters.")}</p><button type="button" class="btn btn-alt cf-reset">{L("Сбросить всё", "Tozalash", "Reset all")}</button></div>
<ul class="grid coach-cat">{"".join(items)}<li class="coach-add-li"><a class="card coach-add" href="#add-coach" aria-haspopup="dialog"><span class="coach-add-ph" aria-hidden="true">+</span><h3>{L("Вы тренер?", "Murabbiymisiz?", "Are you a coach?")}</h3><span class="coach-add-btn">{L("Добавить себя", "O‘zingizni qo‘shing", "Add yourself")}</span></a></li></ul>
</div>
<script src="/scripts/coach-filter.js?v=4" onerror="document.documentElement.classList.remove('cf-wait')"></script>
{COACH_ADD}
<script src="/scripts/coach-add.js?v=1"></script>
{'<p><a href="/trainers/fergana/">Тренеры в Фергане</a></p>' if FERGANA else ''}
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Окно «Добавить тренера»: только на /trainers/, поведение в scripts/coach-add.js.
COACH_ADD = """<dialog class="court-dialog court-suggestion-dialog" id="coach-add-dialog" aria-labelledby="coach-add-title">
  <div class="court-dialog-head">
    <h2 id="coach-add-title"><span data-ru>Добавить тренера</span><span data-uz>Murabbiy qo‘shish</span><span data-en>Add a coach</span></h2>
    <form method="dialog">
      <button type="submit" class="share-close">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m5 5 14 14M19 5 5 19"/></svg>
        <span class="post-share-label" data-ru>Закрыть</span><span class="post-share-label" data-uz>Yopish</span><span class="post-share-label" data-en>Close</span>
      </button>
    </form>
  </div>
  <form class="coach-form" action="https://delicate-cloud-ab08.danya2a01.workers.dev/" method="post" novalidate>
    <label class="ca-photo"><span data-ru>Фото</span><span data-uz>Surat</span><span data-en>Photo</span><input id="coach-add-photo" type="file" accept="image/*" required><img alt="Выбранное фото" data-l='{"alt": ["Выбранное фото", "Tanlangan surat", "Selected photo"]}' hidden><b class="ca-pick"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg><span data-ru>Выбрать фото</span><span data-uz>Surat tanlash</span><span data-en>Choose a photo</span></b></label>
    <label><span data-ru>Имя и фамилия</span><span data-uz>Ism va familiya</span><span data-en>Full name</span><input id="coach-add-name" type="text" required maxlength="80" autocomplete="name"></label>
    <label><span data-ru>Где тренируете</span><span data-uz>Qayerda mashg‘ulot o‘tkazasiz</span><span data-en>Where you coach</span><input id="coach-add-where" type="text" required maxlength="200"></label>
    <label><span data-ru>Цена за час</span><span data-uz>Bir soat narxi</span><span data-en>Price per hour</span><input id="coach-add-price" type="text" maxlength="60"></label>
    <label><span data-ru>Telegram или телефон</span><span data-uz>Telegram yoki telefon</span><span data-en>Telegram or phone</span><input id="coach-add-contact" type="text" required maxlength="80"></label>
    <label><span data-ru>Соцсети</span><span data-uz>Ijtimoiy tarmoqlar</span><span data-en>Social media</span><input id="coach-add-social" type="text" maxlength="200" placeholder="Instagram, YouTube"></label>
    <label><span data-ru>О себе</span><span data-uz>O‘zingiz haqingizda</span><span data-en>About you</span><textarea id="coach-add-about" maxlength="900"></textarea></label>
    <p class="coach-timezone"><span data-ru>Заявка придёт в редакцию, мы свяжемся с вами по указанному контакту.</span><span data-uz>Ariza tahririyatga keladi, ko‘rsatilgan aloqa orqali siz bilan bog‘lanamiz.</span><span data-en>Your application goes to the editors; we will reach you via the contact you gave.</span></p>
    <p class="ca-err" hidden><span data-ru>Не получилось отправить. Попробуйте ещё раз или напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</span><span data-uz>Yuborib bo‘lmadi. Qayta urinib ko‘ring yoki <a href="https://t.me/dandesdet">@dandesdet</a> ga yozing.</span><span data-en>Couldn’t send. Try again or message <a href="https://t.me/dandesdet">@dandesdet</a>.</span></p>
    <button type="submit" class="coach-submit"><span data-ru>Отправить заявку</span><span data-uz>Arizani yuborish</span><span data-en>Send application</span></button>
  </form>
  <p class="ca-done" hidden><span data-ru>Спасибо! Заявка в редакции, скоро свяжемся.</span><span data-uz>Rahmat! Ariza tahririyatda, tez orada bog‘lanamiz.</span><span data-en>Thank you! The editors have your application and will be in touch soon.</span></p>
</dialog>"""

NAV_T = NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace('<a href="/trainers/">', '<a aria-current="page" href="/trainers/">')
NAV_C = NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace('<a href="/clubs/">', '<a aria-current="page" href="/clubs/">')
CLUB_LINK = {"tg": ("Telegram",) * 3, "bot": ("Бот", "Bot", "Bot"), "playsport": ("Бронь на PlaySport", "PlaySport orqali bron", "Book on PlaySport")}


def logo_alt(n3):
    return alt3("Логотип " + n3[0], n3[1] + " logotipi", n3[2] + " logo")


def club_logo(k, cls="club-logo"):
    if k.get("logo_fit") == "cover":
        cls += " logo-cover"
    return f'<div class="{cls}" style="background:{esc(k["bg"])}"><img src="/{k["logo"]}"{alt3(*k["alt"]) if k.get("alt") else logo_alt(club_n3(k))} loading="lazy"></div>'


def club_main(k):
    """The main way to reach a club, in the same order as for a coach."""
    by = {kind: u for u, kind, _ in reversed(k.get("links", []))}
    return by.get("tg") or (f'tel:{k["tel"]}' if k.get("tel") else "") or by.get("ig") or by.get("site")


def club_page(k, by_id):
    """Static club page /clubs/<id>/ (RU): what the club does, its courts, coaches and contacts."""
    kid = k["id"]
    folder = ROOT / "clubs" / kid
    folder.mkdir(parents=True, exist_ok=True)
    name, desc = k["n"], k["d"][0]
    image = ""
    if (ROOT / k["logo"]).exists():
        canvas = Image.new("RGB", (1200, 630), k["bg"])
        with Image.open(ROOT / k["logo"]) as im:
            logo = ImageOps.contain(ImageOps.exif_transpose(im).convert("RGBA"), (630, 630))
        canvas.paste(logo, ((1200 - logo.width) // 2, (630 - logo.height) // 2), logo)
        canvas.save(folder / "preview.jpg", quality=82)
        image = f"{SITE}clubs/{kid}/preview.jpg"
    url = f"{SITE}clubs/{kid}/"
    n3 = club_n3(k)
    place, city = k.get("city") or (("в Ташкенте", "Toshkentdagi", "in Tashkent"), ("Ташкент",))
    title = ((f"{name} · Tennis Daily", f"{n3[1]} · Tennis Daily", f"{n3[2]} · Tennis Daily") if city[0] in name else
             (f"{name} — теннисный клуб {place[0]} · Tennis Daily", f"{n3[1]} — {place[1]} tennis klubi · Tennis Daily", f"{n3[2]}, tennis club {place[2]} · Tennis Daily"))
    rows = []
    courts = [by_id[i] for i in k.get("courts", []) if i in by_id]
    if courts:
        rows.append((R["courts"], "\u00a0· ".join(f'<a href="/courts/{c["id"]}/">{court_n(c)}</a>' for c in courts)))
    tr = club_coaches(k)
    if k.get("tel"):
        rows.append((R["tel"], f'<a href="tel:{esc(k["tel"])}">{fmt_tel(k["tel"])}</a>'))
    links = [(u, n if kind == "ig" or kind not in CLUB_LINK else tuple(" ".join(x for x in (lab, n) if x) for lab in CLUB_LINK[kind]))
             for u, kind, n in k.get("links", [])]
    if links:
        rows.append((R["contact"], "\u00a0· ".join(link_html(u, n) for u, n in links)))
    st = next((p for p in STRINGING if p.get("club") == kid), None)
    if st:
        rows.append((("Перетяжка струн", "Tor tortish", "Restringing"), f'<a href="/stringing/#{st["id"]}">{L("адрес и телефон", "manzil va telefon", "address and phone")}</a>'))
    places = club_places(k, courts)
    if places:
        rows.append((R["route"], "<br>".join((f"{Le(*n)}: " if len(places) > 1 else "") + route_links(ll, bot) for n, ll, bot in places)))
    # Под заголовком — строка текста; у длинного описания это первое предложение, остальное после контактов.
    lead, rest = k["d"], ("", "", "")
    if len(k["d"][0]) > 200:
        lead, rest = zip(*((a + ".", b) for a, _, b in (x.partition(". ") for x in k["d"])))
    dl = rows_dl(rows)
    ld = {"@context": "https://schema.org", "@type": "SportsClub", "name": name, "description": desc, "url": url,
          "sport": "Tennis", "image": image or None, "telephone": k.get("tel"),
          "address": {"@type": "PostalAddress", "addressLocality": city[0], "addressCountry": "UZ"},
          "sameAs": [u for u, _, _ in k.get("links", [])]}
    on_map = any(len(c.get("ll") or []) == 2 for c in courts) or bool(k.get("pts"))
    sources = ""
    if k.get("sources"):
        cites = " · ".join(link_html(u, labels) for u, labels in k["sources"])
        sources = f'<p class="note">{L("Источники", "Manbalar", "Sources")}: {cites}</p>\n'
    (folder / "index.html").write_text(head(title, desc, url, image) +
        ld_json({a: b for a, b in ld.items() if b}) + FIRST + f"""
</head>
<body>
<main class="prof">
{TOP.replace("{NAV}", NAV_C)}
{hero(f"""<h1>{club_n(k)}</h1>
<p class="lead">{Le(*lead)}</p>
{cta(club_main(k), ("Связаться с клубом", "Klub bilan bog‘lanish", "Contact the club"))}""", club_logo(k).replace(' loading="lazy"', ""), f"<dl>{dl}</dl>")}
<div id="first"></div>
{f"<p>{Le(*rest)}</p>" if rest[0] else ""}
{club_map(k, courts) if on_map else ""}
{T_CTX_PAGES.of_club(kid)}
{club_trainers(tr)}
{sources}<p><a href="/clubs/">{L("Все клубы", "Barcha klublar", "All clubs")}</a></p>
<p class="note">{note_edit("клубах", "Klublar", "club")}</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


def route_links(ll, bot):
    """«Как добраться»: route in Yandex Maps and the location sent by the Telegram bot in the reader's language (as on the main page)."""
    bots = [f'<a href="https://t.me/tennisdaily_uz_bot?start=court_{bot}_{lg}" rel="noopener">{t}</a>'
            for lg, t in zip(("ru", "uz", "en"), ("Локация в Telegram", "Telegramda joylashuv", "Location in Telegram"))]
    return (f'<a href="https://yandex.uz/maps/?rtext=~{ll[0]},{ll[1]}&rtt=auto" rel="noopener">{L("Яндекс Карты", "Yandex Xarita", "Yandex Maps")}</a>'
            f' · {L(*bots)}')


def club_places(k, courts):
    """Places of a club on the map: its courts and its own points (pts); the bot knows points as club-<id>-<n> from courts.json."""
    return ([((c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")), c["ll"], c["id"]) for c in courts if len(c.get("ll") or []) == 2]
            + [(tuple((list(p["n"]) + [p["n"][0]] * 3)[:3]), p["ll"], f'club-{k["id"]}-{i + 1}') for i, p in enumerate(k.get("pts", []))])


def club_coaches(k):
    """Coaches of a club; a club that owns its courts (host) also gets every coach working on them."""
    return [t for t in TRAINERS if t.get("club") == k["id"] or (k.get("host") and set(t.get("courts", [])) & set(k.get("courts", [])))]


def club_trainers(tr):
    """Coach cards at the bottom of a club page: photo, name, short description, link to the coach page."""
    if not tr:
        return ""
    items = "".join(
        f'<li><a class="card" href="/trainers/{t["id"]}/">'
        + coach_thumb(t)
        + f'<h3><span>{coach_n(t)}</span></h3></a>{catalog_text(t["id"], t["d"] if t["d"][0] else t.get("sub", t["d"]))}</li>' for t in tr)
    return f'<h2 class="club-coaches">{L("Тренеры", "Murabbiylar", "Coaches")}</h2>\n<ul class="grid">{items}</ul>'


def club_map(k, courts):
    """Map of the club's courts on its own page: club-logo pins, each opens the court page."""
    pts = [{"id": c["id"], "n": [c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")], "ll": c["ll"]} for c in courts if len(c.get("ll") or []) == 2]
    pts += [{"id": "", "n": list(p["n"]), "ll": p["ll"]} for p in k.get("pts", [])]
    return f"""<div class="map club-map" id="map" role="img" aria-label="Корты клуба на карте"{attr(aria_label=["Корты клуба на карте", "Klub kortlari xaritada", "The club’s courts on the map"])}></div>
<style>.club-map{{height:360px;margin:24px 0}}.club-pin{{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border:2px solid #fff;border-radius:50%;overflow:hidden;box-shadow:0 1px 4px #0005;background:{k["bg"]};transition:transform .15s}}.club-pin:hover,.club-pin:focus-visible{{transform:scale(1.15)}}.club-pin img{{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.45)}}</style>
<script src="/scripts/map-controls.js?v=2"></script>
<script>
{JS_LANG}
window.initMap = () => {{
  const g = google.maps, P = {json.dumps(pts, ensure_ascii=False)};
  const map = new g.Map(document.getElementById('map'), {{center: {{lat: P[0].ll[0], lng: P[0].ll[1]}}, zoom: 14, gestureHandling: 'cooperative',
    disableDefaultUI: true, clickableIcons: false, styles: {MAP_STYLE_POI}}});
  mapControls(g, map);
  P.forEach(p => {{
    const a = document.createElement('a'); a.className = 'club-pin'; if (p.id) a.href = '/courts/' + p.id + '/'; const nm = () => {{ a.title = TX(p.n); a.setAttribute('aria-label', TX(p.n)); }}; nm(); document.addEventListener('langchange', nm);
    a.innerHTML = '<img src="/{k.get("mark") or k["logo"]}">'; a.firstChild.alt = TX({json.dumps(list(club_n3(k)), ensure_ascii=False)});
    const pos = new g.LatLng(...p.ll), ov = new g.OverlayView();
    ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(a);
    ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ a.style.left = pt.x + 'px'; a.style.top = pt.y + 'px'; }} }};
    ov.onRemove = () => a.remove(); ov.setMap(map);
  }});
  if (P.length > 1) {{ const b = new g.LatLngBounds(); P.forEach(p => b.extend({{lat: p.ll[0], lng: p.ll[1]}})); map.fitBounds(b, 48); }}
}};
window.gm_authFailure = () => document.getElementById('map').remove();   // Google отказал (лимит, ключ) — без серой плашки с ошибкой
const sc = document.createElement('script');
sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language={GMAPS_LANG}&callback=initMap&loading=async'; sc.async = true; document.head.append(sc);
</script>"""


def clubs_landing(by_id):
    url = f"{SITE}clubs/"
    title = ("Теннисные клубы Узбекистана · Tennis Daily", "O‘zbekiston tennis klublari · Tennis Daily", "Tennis clubs in Uzbekistan · Tennis Daily")
    desc = "Теннисные клубы и школы Ташкента и других городов Узбекистана: на каких кортах тренируют и как записаться."
    items, others = [], []
    for k in CLUBS:
        courts = ", ".join(f'<a href="/courts/{i}/">{court_n(by_id[i])}</a>' for i in k.get("courts", []) if i in by_id)
        (others if k.get("city") else items).append(f'<li><a class="card" href="/clubs/{k["id"]}/">{club_logo(k)}<h3><span>{club_n(k)}</span></h3></a>{catalog_text(k["id"], k["d"])}'
                     + (f'<p class="meta">{courts}</p>' if courts else "") + "</li>")
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Теннисные клубы Ташкента",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}clubs/{k['id']}/", "name": k["n"]}
                              for i, k in enumerate(k for k in CLUBS if not k.get("city"))]}
    folder = ROOT / "clubs"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        ld_json(ld) + f"""
</head>
<body>
<main class="cat">
{TOP.replace("{NAV}", NAV_C)}
<h1>{L("Клубы Узбекистана", "O‘zbekiston klublari", "Clubs of Uzbekistan")}</h1>
<p class="lead">{L("На каких кортах тренируют и как записаться.", "Qaysi kortlarda mashg‘ulot o‘tkazishadi va qanday yozilish mumkin.", "Where they train and how to sign up.")}</p>
<h2>{L("Ташкент", "Toshkent", "Tashkent")}</h2>
<ul class="grid club-cat">{"".join(items)}</ul>
<h2>{L("Другие города", "Boshqa shaharlar", "Other cities")}</h2>
<ul class="grid club-cat">{"".join(others)}</ul>
<p class="note">{L("Ваш клуб? Напишите ", "Klubingizmi? Yozing: ", "Your club? Write to ")}{TG_DM}{L(" — добавим.", " — qo‘shamiz.", " and we’ll add it.")}</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")
def js_array(name):
    i = html.index(f"const {name} = [")
    return json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[i + len(f"const {name} = "):html.index("\n];", i) + 2] + "))"],
                                     capture_output=True, text=True, check=True).stdout)


CLUBS = js_array("CLUBS")
# RU labels of court amenities, taken from AMENITY in index.html.
AMENITY3 = {k: tuple(v) for k, v in json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[html.index("const AMENITY = ") + len("const AMENITY = "):html.index("};", html.index("const AMENITY = ")) + 1] + "))"],
                                                             capture_output=True, text=True, check=True).stdout).items()}
AMENITY_RU = {k: v[0] for k, v in AMENITY3.items()}
_cs = html.index("const COACHES = [")
TRAINERS = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[_cs + len("const COACHES = "):html.index("\n];", _cs) + 2] + "))"],
                                     capture_output=True, text=True, check=True).stdout)


def coach_years(t):
    return int((re.match(r"\d+", str(t.get("y") or "")) or [0])[0])


def coach_score(t):
    """Порядок тренеров: заслуги (m) + стаж (до 3) + отзывы (до 2)."""
    reviews = sum(((10 if r.get("r") is None else r["r"]) - 6) / 10 for r in REVIEWS if r.get("coach") == t["id"])
    return t.get("m", 0) + min(coach_years(t), 30) / 10 + max(-2, min(2, reviews))


TRAINERS.sort(key=coach_score, reverse=True)


def write_sitemap(court_ids):
    urls = [SITE, f"{SITE}courts/"] + [f"{SITE}courts/{k}/" for k in CITIES] + [f"{SITE}courts/{i}/" for i in court_ids] + \
        [f"{SITE}trainers/"] + [f"{SITE}trainers/{t['id']}/" for t in TRAINERS] + \
        [f"{SITE}clubs/"] + [f"{SITE}clubs/{k['id']}/" for k in CLUBS] + [f"{SITE}stringing/"] + [f"{SITE}trainers/fergana/"] * bool(FERGANA) + [f"{SITE}courts/cemetery/", f"{SITE}sitemap/"] + [f"{SITE}trainers/{t['id']}/" for t in FERGANA] + T_URLS + [f"{SITE}post/{m[1]}/" for m in news_pages.ARTICLE.finditer(html)]
    body = "".join(f"<url><loc>{u}</loc></url>\n" for u in urls)
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + body + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")


MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def site_posts():
    """Posts with a share page post/<id>/: title from that page, date from the card's data-d in index.html."""
    dates = dict(re.findall(r'<article\b[^>]*\bid="(post-[a-z0-9-]+)"[^>]*\bdata-d="(\d{4}-\d\d-\d\d)"', html))
    out = []
    titles = {a[0]: a[2][0] for a in articles()}
    for page in (ROOT / "post").glob("post-*/index.html"):
        m = re.search(r"<h1>(.*?)</h1>", page.read_text(encoding="utf-8"), re.S)
        pid = page.parent.name
        if m and pid in dates:
            out.append((dates[pid], pid, titles.get(pid) or re.sub(r"<[^>]+>", "", m.group(1)).strip()))
    return sorted(out, reverse=True)


def sitemap_page(by_id):
    """HTML site map /sitemap/: every page of the site on one page, for people and search engines."""
    url = f"{SITE}sitemap/"
    title = ("Карта сайта · Tennis Daily", "Sayt xaritasi · Tennis Daily", "Site map · Tennis Daily")
    desc = "Все страницы Tennis Daily: разделы, теннисные корты, клубы, тренеры и публикации."
    link = lambda href, text: f'<li><a href="{href}"{" data-all" if href == "/courts/" else ""}>{Le(*text) if isinstance(text, (tuple, list)) else esc(text)}</a></li>'
    groups = [
        (("Разделы", "Bo‘limlar", "Sections"), [("/", ("Главная", "Bosh sahifa", "Home")), ("/?archive", ("Архив публикаций", "Nashrlar arxivi", "Post archive")),
                                                 ("/stringing/", ("Где натянуть струны", "Qayerda tor tortish mumkin", "Where to restring a racket")),
                                                 ("/courts/cemetery/", ("Кладбище кортов", "Kortlar qabristoni", "Court graveyard"))]),
        (R["courts"], [("/courts/", ("Корты в Узбекистане", "O‘zbekistonda kortlar", "Courts in Uzbekistan"))]
         + [(f"/courts/{k}/", (f"Корты {v['in'][0]}", f"{v['in'][1]} kortlar", f"Courts {v['in'][2]}")) for k, v in CITIES.items()]
         + [(f"/courts/{c['id']}/", tuple((c.get(l) or c.get("ru") or c["id"]) + (f", {city_of(c)['n'][i]}" if c.get("city") else "") for i, l in enumerate(("ru", "uz", "en")))) for c in sorted(by_id.values(), key=lambda c: c.get("ru", ""))]),
        (R["clubs"], [("/clubs/", ("Все клубы", "Barcha klublar", "All clubs"))] + [(f"/clubs/{k['id']}/", club_n3(k)) for k in CLUBS]),
        (("Турниры", "Turnirlar", "Tournaments"), T_SM),
        (("Тренеры", "Murabbiylar", "Coaches"), [("/trainers/", ("Все тренеры", "Barcha murabbiylar", "All coaches"))] + [(f"/trainers/{t['id']}/", t["n"]) for t in TRAINERS]
         + [("/trainers/fergana/", "Тренеры в Фергане")] * bool(FERGANA) + [(f"/trainers/{t['id']}/", t["n"]) for t in FERGANA]),
    ]
    blocks = "".join(f'<section class="sm"><h2>{Lt(h)}</h2><ul>{"".join(link(u, t) for u, t in items)}</ul></section>' for h, items in groups)
    t3_ = {a[0]: a[2] for a in articles()}
    date3 = lambda d: L(f"{int(d[8:])} {MONTHS_RU[int(d[5:7]) - 1]} {d[:4]}", f"{d[:4]}-yil {int(d[8:])}-{tournament_pages.MON_UZ[int(d[5:7]) - 1]}",
                        f"{int(d[8:])} {tournament_pages.MON_EN[int(d[5:7]) - 1]} {d[:4]}")
    posts = "".join(f'<li><a href="/post/{pid}/">{Le(*(t3_.get(pid) or [t] * 3))}</a> <span class="meta">{date3(d)}</span></li>'
                    for d, pid, t in site_posts())
    folder = ROOT / "sitemap"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") + f"""
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"'))}
<h1>{L("Карта сайта", "Sayt xaritasi", "Site map")}</h1>
<p class="lead">{L("Все страницы по разделам.", "Barcha sahifalar bo‘limlar bo‘yicha.", "Every page, by section.")}</p>
{blocks}
<section class="sm"><h2>{L("Публикации", "Nashrlar", "Posts")}</h2><ul class="sm-posts">{posts}</ul></section>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Тренеры за пределами Ташкента: отдельная страница города /trainers/fergana/.
FERGANA_HIDDEN = [
    {"id": "saida-urinbaeva", "n": "Саида Уринбаева", "photo": "img/coaches/saida-urinbaeva.webp",
     "d": "Тренирует детей с 5 лет и женщин. Тренерский стаж — 14 лет, высшее образование и высшая тренерская категория. Её воспитанники 40 раз выигрывали чемпионаты Узбекистана и становились призёрами, а на международных турнирах Азиатской теннисной федерации (ATF) до 14 лет занимали первые, вторые и третьи места. В сентябре 2026 года пара её учениц 2013 года рождения заняла третье место на Кубке Узбекистана.",
     "tel": ["+998916718799"], "free": "11:00–14:00 и 18:30–21:30",
     "links": [("https://www.instagram.com/saida_tennis_fargona/", "Instagram · @saida_tennis_fargona"), ("https://t.me/+GViUeWQMoJdhNWEy", "Канал в Telegram")]},
]
# Пользователь, 4.12.2026: Фергану (переключатель города и тренеров) прячем, пока там нет хотя бы нескольких кортов.
# Вернуть: FERGANA = FERGANA_HIDDEN и подключить /city.js в index.html и в шапке TOP.
FERGANA = []


def fergana_page():
    """Static page /trainers/fergana/ (RU): tennis coaches in Fergana."""
    url = f"{SITE}trainers/fergana/"
    title = "Тренеры по теннису в Фергане · Tennis Daily"
    desc = "Тренеры по теннису в Фергане: кого тренируют и как записаться."
    cards = [f'<li><a class="card" href="/trainers/{t["id"]}/"><img class="ph" src="/{t["photo"]}"{coach_alt(t["n"], "Фергана")} loading="lazy">'
             f'<h3><span>{esc(t["n"])}</span></h3></a>{catalog_text(t["id"], t["d"])}</li>' for t in FERGANA]
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Тренеры по теннису в Фергане", "url": url,
          "itemListElement": [{"@type": "ListItem", "position": i, "item": {"@type": "Person", "name": t["n"], "jobTitle": "Тренер по теннису",
                               "telephone": (t.get("tel") or [None])[0], "sameAs": [u for u, _ in t.get("links", [])]}}
                              for i, t in enumerate(FERGANA, 1)]}
    folder = ROOT / "trainers" / "fergana"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        ld_json(ld) + f"""
</head>
<body>
<main class="cat">
{TOP.replace("{NAV}", NAV_T)}
<h1>{esc("Тренеры в Фергане")}</h1>
<p class="lead">{esc("Кого тренируют и как записаться.")}</p>
<ul class="grid">{"".join(cards)}</ul>
<p><a href="/trainers/">Тренеры в Ташкенте</a></p>
<p class="note">Вы тренер в Фергане? Напишите <a href="https://t.me/dandesdet">@dandesdet</a> — добавим вас.</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Кладбище кортов: снесённые и закрытые корты, /courts/cemetery/. Данные пользователя — без источника,
# найденное самостоятельно — со ссылкой на источник и датой.
CEMETERY = [
    ("Снесены в Ташкенте", [
        {"id": "uchtepa", "ll": [41.29501, 69.17359], "n": "Корты у хокимията Учтепинского района", "meta": "Снесены в 2014 году · 3 корта",
         "where": "Улица Фозилтепа, 21.",
         "d": "Три грунтовых корта снесли весной 2014 года под медицинский центр. Сейчас на их месте беседки с фонтанами.",
         "ph": [("img/cemetery/uchtepa-2013.webp", "Апрель 2013 · Google Earth"), ("img/cemetery/uchtepa-2025.webp", "Сентябрь 2025 · Esri")]},
        {"id": "aviasozlar", "ll": [41.29302, 69.33955], "n": "Авиасозлар (стадион Лисунова)", "meta": "Снесён в 2024 году · 7 кортов",
         "where": "Яшнабадский район, напротив Дворца авиастроителей.",
         "d": "Пять открытых и два крытых корта. В мае 2023 года комплекс продали почти за 31 млрд сумов. В сентябре против сноса выступили Федерация тенниса, теннисистка Ирода Туляганова и жители района, но в январе 2024 года площадку обнесли забором под снос.",
         "src": [("https://www.gazeta.uz/ru/2023/09/15/tennis/", "Gazeta.uz, 15 сентября 2023"), ("https://t.me/tennisaddicts/4021", "Tennis addicts, 2 января 2024")],
         "ph": [("img/cemetery/aviasozlar-2023.webp", "До сноса · из статьи Gazeta.uz"), ("img/cemetery/aviasozlar-2025.webp", "Сентябрь 2025: стройка на месте кортов · Esri")]},
        {"id": "matonat", "ll": [41.32552, 69.27876], "n": "Матонат (Буревестник)", "meta": "Снесены в 2026 году · 4 корта",
         "where": "Юнусабад, массив Киёт, 88.",
         "d": "Корты с первого по четвёртый снесли под реконструкцию. Остались четыре грунта на улице и два корта в зале.",
         "ph": [("img/cemetery/matonat-courts-1-4.webp", "Корты 1–4 отмечены крестами · Google Maps")],
         "src": [("https://t.me/tashkent_masters_league/4910", "Tashkent Masters League, 3 февраля 2026")]},
        {"id": "jar", "ll": [41.32185, 69.23049], "n": "JAR (Жар)", "meta": "Снесён в 2026 году · 1 корт",
         "where": "Проспект Беруни, 3, рядом с Чорсу.",
         "d": "Снесли летний корт на улице, остался крытый зал."},
    ]),
    ("Снесены в регионах", [
        {"id": "chirchiq", "ll": [41.4716, 69.5808], "n": "Корт у хокимията Чирчика", "meta": "Переделан в футбольное поле в 2022–⁠2023 годах · 1 корт",
         "d": "Открытый корт с твердым покрытием рядом с футбольным полем. Поле расширили, и корт исчез.",
         "ph": [("img/cemetery/chirchiq-2022.webp", "Май 2022 · Esri"), ("img/cemetery/chirchiq-2025.webp", "Ноябрь 2025: поле на месте корта · Esri")]},
        {"id": "jizzakh", "n": "Джизак", "meta": "Снесены до 2023 года · 2 стадиона",
         "d": "",
         "src": [("https://aktualno.uz/ru/a/10576-federaciya-tennisa-v-taskente-snesli-okolo-20-tennisnyx-ploshhadok-na-oceredi-stadion-aviasozlar", "обращение Федерации тенниса, сентябрь 2023")]},
        {"id": "termez", "n": "Термез", "meta": "Снесён до 2023 года · 1 стадион",
         "d": "Стадион международного уровня: на нём проходили международные турниры.",
         "src": [("https://aktualno.uz/ru/a/10576-federaciya-tennisa-v-taskente-snesli-okolo-20-tennisnyx-ploshhadok-na-oceredi-stadion-aviasozlar", "обращение Федерации тенниса, сентябрь 2023")]},
    ]),
    ("Не работают", [
        {"id": "krasnitsky", "ll": [41.257405, 69.37523], "n": "Стадион им. Красницкого (Водник)", "href": "/courts/krasnitsky/",
         "where": "Бектемир.", "d": "",
         "ph": [("img/courts/krasnitsky.webp", "Снимок со спутника · Google")]},
    ]),
]


TR3 = {
    # cemetery
    "Снесены в Ташкенте": ("Toshkentda buzilganlar", "Demolished in Tashkent"),
    "Снесены в регионах": ("Viloyatlarda buzilganlar", "Demolished in the regions"),
    "Корт у хокимията Чирчика": ("Chirchiq shahar hokimligi yonidagi kort", "Court by the Chirchiq city administration"),
    "Переделан в футбольное поле в 2022–⁠2023 годах · 1 корт": ("2022–⁠2023-yillarda futbol maydoniga aylantirilgan · 1 ta kort", "Turned into a football pitch in 2022–⁠2023 · 1 court"),
    "Открытый корт с твердым покрытием рядом с футбольным полем. Поле расширили, и корт исчез.":
        ("Futbol maydoni yonidagi qattiq qoplamali ochiq kort. Maydon kengaytirildi va kort yo‘qoldi.",
         "An outdoor hard court next to a football pitch. The pitch was extended and the court disappeared."),
    "Май 2022 · Esri": ("2022-yil may · Esri", "May 2022 · Esri"),
    "Ноябрь 2025: поле на месте корта · Esri": ("2025-yil noyabr: kort o‘rnida maydon · Esri", "November 2025: a pitch where the court was · Esri"),
    "Не работают": ("Ishlamaydi", "Not in use"),
    "Корты у хокимията Учтепинского района": ("Uchtepa tumani hokimligi yonidagi kortlar", "Courts by the Uchtepa district administration"),
    "Снесены в 2014 году · 3 корта": ("2014-yilda buzilgan · 3 ta kort", "Demolished in 2014 · 3 courts"),
    "Улица Фозилтепа, 21.": ("Foziltepa ko‘chasi, 21.", "21 Foziltepa Street."),
    "Три грунтовых корта снесли весной 2014 года под медицинский центр. Сейчас на их месте беседки с фонтанами.":
        ("Uchta grunt kort 2014-yil bahorida tibbiyot markazi uchun buzildi. Hozir ularning o‘rnida favvorali shiyponlar.",
         "Three clay courts were demolished in spring 2014 to make way for a medical centre. Gazebos with fountains stand there now."),
    "Апрель 2013 · Google Earth": ("2013-yil aprel · Google Earth", "April 2013 · Google Earth"),
    "Сентябрь 2025 · Esri": ("2025-yil sentyabr · Esri", "September 2025 · Esri"),
    "Авиасозлар (стадион Лисунова)": ("Aviasozlar (Lisunov stadioni)", "Aviasozlar (Lisunov Stadium)"),
    "Снесён в 2024 году · 7 кортов": ("2024-yilda buzilgan · 7 ta kort", "Demolished in 2024 · 7 courts"),
    "Яшнабадский район, напротив Дворца авиастроителей.": ("Yashnobod tumani, Aviasozlar saroyi qarshisida.", "Yashnabad district, opposite the Aircraft Builders’ Palace."),
    "Пять открытых и два крытых корта. В мае 2023 года комплекс продали почти за 31 млрд сумов. В сентябре против сноса выступили Федерация тенниса, теннисистка Ирода Туляганова и жители района, но в январе 2024 года площадку обнесли забором под снос.":
        ("Beshta ochiq va ikkita yopiq kort. 2023-yil mayida majmua qariyb 31 mlrd so‘mga sotildi. Sentyabrda Tennis federatsiyasi, tennischi Iroda To‘lyaganova va tuman aholisi buzishga qarshi chiqdi, ammo 2024-yil yanvarida maydon buzish uchun to‘siq bilan o‘raldi.",
         "Five outdoor and two indoor courts. In May 2023 the complex was sold for almost 31 billion sum. In September the Tennis Federation, player Iroda Tulyaganova and local residents spoke out against the demolition, but in January 2024 the site was fenced off for demolition."),
    "Gazeta.uz, 15 сентября 2023": ("Gazeta.uz, 2023-yil 15-sentyabr", "Gazeta.uz, 15 September 2023"),
    "Tennis addicts, 2 января 2024": ("Tennis addicts, 2024-yil 2-yanvar", "Tennis addicts, 2 January 2024"),
    "До сноса · из статьи Gazeta.uz": ("Buzilishdan oldin · Gazeta.uz maqolasidan", "Before the demolition · from the Gazeta.uz article"),
    "Сентябрь 2025: стройка на месте кортов · Esri": ("2025-yil sentyabr: kortlar o‘rnida qurilish · Esri", "September 2025: construction where the courts were · Esri"),
    "Матонат (Буревестник)": ("Matonat (Burevestnik)", "Matonat (Burevestnik)"),
    "Снесены в 2026 году · 4 корта": ("2026-yilda buzilgan · 4 ta kort", "Demolished in 2026 · 4 courts"),
    "Юнусабад, массив Киёт, 88.": ("Yunusobod, Qiyot mavzesi, 88.", "Yunusabad, Kiyot neighbourhood, 88."),
    "Корты с первого по четвёртый снесли под реконструкцию. Остались четыре грунта на улице и два корта в зале.":
        ("Birinchidan to‘rtinchigacha kortlar rekonstruksiya uchun buzildi. To‘rtta ochiq grunt va zaldagi ikkita kort qoldi.",
         "Courts one to four were demolished for reconstruction. Four outdoor clay courts and two indoor courts remain."),
    "Корты 1–4 отмечены крестами · Google Maps": ("1–4-kortlar xoch bilan belgilangan · Google Maps", "Courts 1–4 marked with crosses · Google Maps"),
    "Tashkent Masters League, 3 февраля 2026": ("Tashkent Masters League, 2026-yil 3-fevral", "Tashkent Masters League, 3 February 2026"),
    "JAR (Жар)": ("JAR (Jar)", "JAR (Zhar)"),
    "Снесён в 2026 году · 1 корт": ("2026-yilda buzilgan · 1 ta kort", "Demolished in 2026 · 1 court"),
    "Проспект Беруни, 3, рядом с Чорсу.": ("Beruniy shoh ko‘chasi, 3, Chorsu yonida.", "3 Beruni Avenue, near Chorsu."),
    "Снесли летний корт на улице, остался крытый зал.": ("Ochiq yozgi kort buzildi, yopiq zal qoldi.", "The outdoor summer court was demolished; the indoor hall remains."),
    "Джизак": ("Jizzax", "Jizzakh"),
    "Снесены до 2023 года · 2 стадиона": ("2023-yilgacha buzilgan · 2 ta stadion", "Demolished before 2023 · 2 stadiums"),
    "обращение Федерации тенниса, сентябрь 2023": ("Tennis federatsiyasining murojaati, 2023-yil sentyabr", "Tennis Federation appeal, September 2023"),
    "Термез": ("Termiz", "Termez"),
    "Снесён до 2023 года · 1 стадион": ("2023-yilgacha buzilgan · 1 ta stadion", "Demolished before 2023 · 1 stadium"),
    "Стадион международного уровня: на нём проходили международные турниры.": ("Xalqaro darajadagi stadion: unda xalqaro turnirlar o‘tkazilgan.", "An international-standard stadium that hosted international tournaments."),
    "Стадион им. Красницкого (Водник)": ("Krasnitskiy nomidagi stadion (Vodnik)", "Krasnitsky Stadium (Vodnik)"),
    "Бектемир.": ("Bektemir.", "Bektemir."),
    "Снимок со спутника · Google": ("Sun’iy yo‘ldosh surati · Google", "Satellite image · Google"),
    # stringing
    "Di Sport, сервисный центр": ("Di Sport, servis markazi", "Di Sport service centre"),
    "Натяжка на станке, можно со своими струнами. Здесь же меняют намотку, ручку и защитную ленту на ободе.":
        ("Dastgohda tor tortish, o‘z toringiz bilan ham bo‘ladi. Shu yerda o‘ram, dasta va gardishdagi himoya lentasini ham almashtirishadi.",
         "Machine stringing, your own strings are fine. They also replace grips, handles and frame protection tape."),
    "65 000 сум за натяжку теннисной ракетки": ("tennis raketkasiga tor tortish 65 000 so‘m", "65,000 sum to string a tennis racket"),
    "по сайту di-sport.uz на 22 декабря 2026": ("di-sport.uz sayti bo‘yicha, 2026-yil 22-dekabr holatiga", "per di-sport.uz as of 22 December 2026"),
    "Проспект Амира Темура, 60, рядом с метро «Абдулла Кадыри»": ("Amir Temur shoh ko‘chasi, 60, «Abdulla Qodiriy» metrosi yonida", "60 Amir Temur Avenue, near Abdulla Kadyri metro"),
    "10:00–22:00 ежедневно": ("10:00–22:00 har kuni", "10:00–22:00 daily"),
    "Запись в Telegram · @DIservise_bot": ("Telegramda yozilish · @DIservise_bot", "Book on Telegram · @DIservise_bot"),
    "Онлайн-запись на сайте": ("Saytda onlayn yozilish", "Book online"),
    "Шоурум товаров для тенниса и падела со своим станком для натяжки. Струны можно выбрать на месте.":
        ("Tennis va padel mahsulotlari shou-rumi, o‘z tor tortish dastgohi bor. Torni joyida tanlash mumkin.",
         "A tennis and padel showroom with its own stringing machine. You can choose strings on the spot."),
    "Ялангач, Мирзо-Улугбекский район": ("Yalang‘och, Mirzo Ulug‘bek tumani", "Yalangach, Mirzo-Ulugbek district"),
    "10:00–19:00, позвоните за 30 минут до приезда": ("10:00–19:00, kelishdan 30 daqiqa oldin qo‘ng‘iroq qiling", "10:00–19:00, call 30 minutes before you come"),
    "Канал · @Multisportuz": ("Kanal · @Multisportuz", "Channel · @Multisportuz"),
    "Tennis for all на «Учкуне»": ("«Uchqun»dagi Tennis for all", "Tennis for all at Uchkun"),
    "Теннисный клуб: кроме тренировок, натягивает ракетки.": ("Tennis klubi: mashg‘ulotlardan tashqari raketkalarga tor tortadi.", "A tennis club that also strings rackets."),
    "Теннисный клуб на стадионе «Ёшлик»: кроме тренировок, перетягивает ракетки.": ("«Yoshlik» stadionidagi tennis klubi: mashg‘ulotlardan tashqari raketkalarga tor tortadi.", "A tennis club at Yoshlik Stadium that also restrings rackets."),
    "Оккургон, 16, стадион «Ёшлик»": ("Oqqo‘rg‘on, 16, «Yoshlik» stadioni", "16 Okkurgan, Yoshlik Stadium"),
    "06:00–22:00 ежедневно": ("06:00–22:00 har kuni", "06:00–22:00 daily"),
    "Сайт · itek.uz": ("Sayt · itek.uz", "Website · itek.uz"),
    "Amazing Store на Фидокоре": ("Fidokordagi Amazing Store", "Amazing Store on Fidokor"),
    'Магазин Tecnifibre: натяжка на станке Tecnifibre X-Cord, струны Tecnifibre на выбор. Стрингер Александр в 2024 году натягивал ракетки игрокам ATP 250 в Алматы. После обеда он работает в <a href="#amazing-osiyo">филиале на Осиё</a>.':
        ('Tecnifibre do‘koni: Tecnifibre X-Cord dastgohida tor tortish, Tecnifibre torlari tanlov bilan. Stringer Aleksandr 2024-yilda Olmaotadagi ATP 250 turnirida o‘yinchilarning raketkalariga tor tortgan. Tushdan keyin u <a href="#amazing-osiyo">Osiyo filialida</a> ishlaydi.',
         'A Tecnifibre shop: stringing on a Tecnifibre X-Cord machine, a choice of Tecnifibre strings. Stringer Alexander strung rackets for players at the ATP 250 in Almaty in 2024. In the afternoon he works at the <a href="#amazing-osiyo">Osiyo branch</a>.'),
    "70 000 сум за перетяжку от 3 часов, 120 000 сум за срочную, 40 минут": ("tor tortish 3 soatdan boshlab 70 000 so‘m, tezkor, 40 daqiqada 120 000 so‘m", "70,000 sum per restring, 3 hours or more; 120,000 sum for express, 40 minutes"),
    "по сайту amazing-store.uz на 22 декабря 2026": ("amazing-store.uz sayti bo‘yicha, 2026-yil 22-dekabr holatiga", "per amazing-store.uz as of 22 December 2026"),
    "Сайт · amazing-store.uz": ("Sayt · amazing-store.uz", "Website · amazing-store.uz"),
    "стрингер 11:00–13:30": ("stringer 11:00–13:30", "stringer 11:00–13:30"),
    "Заказ в Telegram · @AmazingTennis_bot": ("Telegramda buyurtma · @AmazingTennis_bot", "Order on Telegram · @AmazingTennis_bot"),
    "Канал · @amazingtennisuz": ("Kanal · @amazingtennisuz", "Channel · @amazingtennisuz"),
    "Amazing Store на Осиё": ("Osiyodagi Amazing Store", "Amazing Store on Osiyo"),
    'Второй филиал Amazing Store с тем же стрингером: до обеда он работает <a href="#amazing-fidokor">на Фидокоре</a>.':
        ('Amazing Store’ning shu stringer ishlaydigan ikkinchi filiali: tushgacha u <a href="#amazing-fidokor">Fidokorda</a> ishlaydi.',
         'The second Amazing Store branch, with the same stringer: before lunch he works <a href="#amazing-fidokor">on Fidokor</a>.'),
    "Осиё, 1А, Юнусабад": ("Osiyo, 1A, Yunusobod", "1A Osiyo, Yunusabad"),
    "стрингер 14:00–19:00": ("stringer 14:00–19:00", "stringer 14:00–19:00"),
}
ADDR_HTML3 = {'Фидокор, 1/1, напротив <a href="/courts/msu/">МГУ</a>': ('Fidokor, 1/1, <a href="/courts/msu/">MDU</a> qarshisida', '1/1 Fidokor, opposite <a href="/courts/msu/">Moscow State University</a>')}


def t3(ru):
    """(ru, uz, en) for a Russian string of the data above; unknown strings stay Russian."""
    return (ru, *TR3.get(ru, ADDR_HTML3.get(ru, (ru, ru))))


def cemetery_page():
    """Static page /courts/cemetery/ (RU): demolished and closed courts."""
    url = f"{SITE}courts/cemetery/"
    title = ("Снесённые и закрытые теннисные корты Узбекистана · Tennis Daily", "O‘zbekistonning buzilgan va yopilgan tennis kortlari · Tennis Daily",
             "Demolished and closed tennis courts of Uzbekistan · Tennis Daily")
    desc = "Кладбище кортов: какие теннисные корты в Ташкенте и регионах снесли или закрыли и когда."
    secs = []
    for h, items in CEMETERY:
        cards = []
        for x in items:
            name = f'<a href="{x["href"]}">{Le(*t3(x["n"]))}</a>' if x.get("href") else Le(*t3(x["n"]))
            src = "\u00a0· ".join(f'<a href="{esc(u)}" rel="noopener">{Le(*t3(t))}</a>' for u, t in x.get("src", []))
            text = [" ".join(t3(y)[i] for y in [x.get("where", ""), x["d"]] if y) for i in range(3)]
            cards.append(f'<section class="cm" id="{x["id"]}"><h3>{name}</h3>'
                         + (f'<p class="cm-meta">{Le(*t3(x["meta"]))}</p>' if x.get("meta") else "")
                         + (f'<p>{Le(*text)}</p>' if text[0] else "")
                         + (f'<p><a href="https://www.google.com/maps/search/?api=1&amp;query={x["ll"][0]},{x["ll"][1]}" rel="noopener">{L("Google Карты", "Google Xarita", "Google Maps")}</a></p>' if x.get("ll") else "")
                         + (f'<div class="cm-ph">' + "".join(f'<figure><img src="/{esc(i)}"{alt3(*[f"{a}: {b}" for a, b in zip(t3(x["n"]), t3(c))])} loading="lazy"><figcaption>{Le(*t3(c))}</figcaption></figure>' for i, c in x["ph"]) + "</div>" if x.get("ph") else "")
                         + (f'<p class="note">{L("Источник", "Manba", "Source")}: {src}</p>' if src else "") + "</section>")
        secs.append(f"<h2>{Le(*t3(h))}</h2>" + "".join(cards))
    folder = ROOT / "courts" / "cemetery"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") + f"""
<style>.cm{{margin:0 0 32px;max-width:680px}}.cm h3{{margin:0 0 4px}}.cm p{{margin:0}}.cm .cm-meta{{color:var(--ink);font-weight:600;margin-bottom:8px}}.cm .note{{margin-top:8px}}.cm-ph{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}}@media(max-width:560px){{.cm-ph{{grid-template-columns:1fr}}}}.cm-ph figure{{margin:0}}.cm-ph img{{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-img);corner-shape:squircle}}.cm-ph figcaption{{font-size:13px;color:var(--muted);margin-top:4px}}main h2{{margin:48px 0 20px}}</style>
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV)}
<h1>{L("Кладбище кортов Узбекистана", "O‘zbekiston kortlari qabristoni", "Uzbekistan’s court graveyard")}</h1>
<p class="lead">{Le("С 2024 года в Ташкенте снесли 12 кортов, о которых мы знаем. В сентябре 2023 года Федерация тенниса насчитала больше 20 снесённых кортов в столице за несколько лет.",
                   "2024-yildan beri Toshkentda biz bilgan 12 ta kort buzildi. 2023-yil sentyabrida Tennis federatsiyasi poytaxtda bir necha yil ichida 20 dan ortiq kort buzilganini hisoblagan.",
                   "Since 2024, 12 courts that we know of have been demolished in Tashkent. In September 2023 the Tennis Federation counted more than 20 courts demolished in the capital over a few years.")}</p>
{"".join(secs)}
<p class="note">{L("Знаете о снесённом или закрытом корте? Напишите ", "Buzilgan yoki yopilgan kort haqida bilasizmi? Yozing: ", "Know of a demolished or closed court? Write to ")}{TG_DM}.</p>
<p><a href="/courts/">{L("Корты, где можно играть", "O‘ynash mumkin bo‘lgan kortlar", "Courts where you can play")}</a></p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Где натянуть струны: отдельная страница /stringing/, на главную не выносится.
# Цену публикуем только с первоисточником и датой сверки; нет данных — строки нет.
STRINGING = [
    {"id": "di-sport", "n": "Di Sport, сервисный центр", "logo": "img/stringing/di-sport.webp", "bg": "#fff",
     "d": "Натяжка на станке, можно со своими струнами. Здесь же меняют намотку, ручку и защитную ленту на ободе.",
     "price": "65 000 сум за натяжку теннисной ракетки",
     "price_src": "по сайту di-sport.uz на 22 декабря 2026",
     "addr": "Проспект Амира Темура, 60, рядом с метро «Абдулла Кадыри»", "ll": [41.322445, 69.2824],
     "hours": "10:00–22:00 ежедневно", "tel": ["+998712358649"],
     "links": [("https://t.me/DIservise_bot", "Запись в Telegram · @DIservise_bot"),
               ("https://di-sport.uz/services/16-natyazhka-strun-na-tennisnuyu-raketku", "Онлайн-запись на сайте")]},
    {"id": "multisport", "n": "Multisport", "logo": "img/stringing/multisport.webp",
     "d": "Шоурум товаров для тенниса и падела со своим станком для натяжки. Струны можно выбрать на месте.",
     "addr": "Ялангач, Мирзо-Улугбекский район", "ll": [41.348706, 69.340368],
     "hours": "10:00–19:00, позвоните за 30 минут до приезда", "tel": ["+998901258770"],
     "links": [("https://t.me/multisport_uz", "Telegram · @multisport_uz"), ("https://t.me/Multisportuz", "Канал · @Multisportuz")]},
    {"id": "tennis-for-all", "n": "Tennis for all на «Учкуне»",
     "d": "Теннисный клуб: кроме тренировок, натягивает ракетки.",
     "club": "tennis-for-all", "court": "uchqun", "trainer": "anton-podchevarov",
     "tel": ["+998977412901"],
     "links": [("https://t.me/tennis_coach_Anton", "Telegram · @tennis_coach_Anton"), ("https://www.instagram.com/tennis_for_all.uz/", "@tennis_for_all.uz")]},
    {"id": "itek", "n": "ITEK tennis club",
     "d": "Теннисный клуб на стадионе «Ёшлик»: кроме тренировок, перетягивает ракетки.",
     "club": "itek", "addr": "Оккургон, 16, стадион «Ёшлик»", "ll": [41.324598, 69.306003],
     "hours": "06:00–22:00 ежедневно", "tel": ["+998994009444"],
     "links": [("https://itek.uz/%D0%BF%D0%B5%D1%80%D0%B5%D1%82%D1%8F%D0%B6%D0%BA%D0%B0-%D1%81%D1%82%D1%80%D1%83%D0%BD/", "Сайт · itek.uz")]},
    {"id": "amazing-fidokor", "n": "Amazing Store на Фидокоре", "logo": "img/stringing/amazing.webp",
     "d": 'Магазин Tecnifibre: натяжка на станке Tecnifibre X-Cord, струны Tecnifibre на выбор. Стрингер Александр в 2024 году натягивал ракетки игрокам ATP 250 в Алматы. После обеда он работает в <a href="#amazing-osiyo">филиале на Осиё</a>.',
     "price": "70 000 сум за перетяжку от 3 часов, 120 000 сум за срочную, 40 минут", "price_src": "по сайту amazing-store.uz на 22 декабря 2026",
     "addr_html": 'Фидокор, 1/1, напротив <a href="/courts/msu/">МГУ</a>', "ll": [41.2992023, 69.2815002],
     "hours": "стрингер 11:00–13:30", "tel": ["+998712301153"],
     "links": [("https://amazing-store.uz/", "Сайт · amazing-store.uz"), ("https://t.me/AmazingTennis_bot", "Заказ в Telegram · @AmazingTennis_bot"), ("https://t.me/amazingtennisuz", "Канал · @amazingtennisuz")]},
    {"id": "amazing-osiyo", "n": "Amazing Store на Осиё", "logo": "img/stringing/amazing.webp",
     "d": 'Второй филиал Amazing Store с тем же стрингером: до обеда он работает <a href="#amazing-fidokor">на Фидокоре</a>.',
     "price": "70 000 сум за перетяжку от 3 часов, 120 000 сум за срочную, 40 минут", "price_src": "по сайту amazing-store.uz на 22 декабря 2026",
     "addr": "Осиё, 1А, Юнусабад", "ll": [41.3247843, 69.2973501],
     "hours": "стрингер 14:00–19:00", "tel": ["+998712301153"],
     "links": [("https://amazing-store.uz/", "Сайт · amazing-store.uz"), ("https://t.me/AmazingTennis_bot", "Заказ в Telegram · @AmazingTennis_bot"), ("https://t.me/amazingtennisuz", "Канал · @amazingtennisuz")]},
]


def stringing_page(by_id):
    """Static page /stringing/ (RU): where to restring a racket in Tashkent, with contacts, prices and a map."""
    url = f"{SITE}stringing/"
    title = ("Где натянуть струны на теннисную ракетку в Ташкенте · Tennis Daily", "Toshkentda tennis raketkasiga qayerda tor tortish mumkin · Tennis Daily",
             "Where to string a tennis racket in Tashkent · Tennis Daily")
    desc = "Натяжка струн в Ташкенте: адреса, телефоны, часы работы и цены. Мастерские, магазины и клубы на карте."
    pts, cards = [], []
    for i, p in enumerate(STRINGING, 1):
        ll = p.get("ll") or (by_id.get(p.get("court"), {}).get("ll"))
        rows = []
        if p.get("price"):
            pr, ps = t3(p["price"]), t3(p["price_src"])
            rows.append((R["price"], L(*[f'{esc(up1(pr[i]))} <span class="meta">({esc(ps[i])})</span>' for i in range(3)])))
        if p.get("court") in by_id:
            c = by_id[p["court"]]
            rows.append((R["where"], f'<a href="/courts/{p["court"]}/">{L(f"Корты «{esc(c["ru"])}»", f"«{esc(c.get("uz") or c["ru"])}» kortlari", f"{esc(c.get("en") or c["ru"])} courts")}</a>'))
        elif p.get("addr_html"):
            rows.append((R["addr"], L(*t3(p["addr_html"]))))
        elif p.get("addr"):
            rows.append((R["addr"], Le(*t3(p["addr"]))))
        if p.get("hours"):
            rows.append((R["hrs"], Le(*t3(p["hours"]))))
        tels = "\u00a0· ".join(f'<a href="tel:{t}">{fmt_tel(t)}</a>' for t in p.get("tel", []))
        tr = next((t for t in TRAINERS if t["id"] == p.get("trainer")), None)
        if tels:
            rows.append((R["tel"], tels + (f' ({L("тренер", "murabbiy", "coach")} <a href="/trainers/{tr["id"]}/">{Le(*tr["n"])}</a>)' if tr else "")))
        if p.get("links"):
            rows.append((R["contact"], "\u00a0· ".join(link_html(u, t3(n)) for u, n in p["links"])))
        if ll:
            bot = p["court"] if p.get("court") in by_id else f'str-{p["id"]}'
            rows.append((R["route"], route_links(ll, bot)))
        club = next((k for k in CLUBS if k["id"] == p.get("club")), None)
        logo, bg = (club.get("mark") or club["logo"], club.get("bg", "#fff")) if club else (p["logo"], p.get("bg", "#fff"))
        if ll:
            pts.append({"id": p["id"], "n": list(t3(p["n"])), "ll": ll, "logo": "/" + logo, "bg": bg})
        name = f'<a href="/clubs/{p["club"]}/">{Le(*t3(p["n"]))}</a>' if p.get("club") else Le(*t3(p["n"]))
        dl = rows_dl(rows)
        d3 = t3(p["d"])
        cards.append(f'<section class="st" id="{p["id"]}"><header><span class="st-logo" style="background:{bg}"><img src="/{logo}"{logo_alt(t3(p["n"]))} width="64" height="64"></span><h2>{name}</h2></header><p>{L(*d3) if "<a " in p["d"] else Le(*d3)}</p><dl>{dl}</dl></section>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Где натянуть струны в Ташкенте", "url": url,
          "itemListElement": [{"@type": "ListItem", "position": i, "name": p["n"]} for i, p in enumerate(STRINGING, 1)]}
    folder = ROOT / "stringing"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        ld_json(ld) + f"""
<style>.st{{border:1px solid var(--line,#e5e2da);border-radius:20px;corner-shape:squircle;padding:24px 24px 8px;margin:0 0 16px}}.st header{{display:flex;align-items:center;gap:16px;margin:0 0 12px}}.st h2{{margin:0}}.st-logo{{position:relative;flex:none;width:64px;height:64px;border-radius:14px;corner-shape:squircle;box-shadow:inset 0 0 0 1px #0001}}.st-logo img{{display:block;width:64px;height:64px;border-radius:inherit;object-fit:contain}}.st p{{margin:0;max-width:680px}}.st dl{{margin:12px 0 16px}}.st-pin{{position:absolute;display:block;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:10px;corner-shape:squircle;border:2px solid #fff;box-shadow:0 1px 4px #0005;overflow:hidden;transition:transform .15s}}.st-pin img{{display:block;width:100%;height:100%;object-fit:contain}}.st-pin:hover,.st-pin:focus-visible{{transform:scale(1.15)}}.st-map{{height:420px;margin:8px 0 28px}}</style>
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"'))}
<h1>{L("Где натянуть струны", "Qayerda tor tortish mumkin", "Where to restring a racket")}</h1>
<p class="lead">{L("Мастерские, магазины и клубы Ташкента, где перетягивают теннисные ракетки.", "Toshkentda tennis raketkalariga tor tortadigan ustaxonalar, do‘konlar va klublar.", "Workshops, shops and clubs in Tashkent that restring tennis rackets.")}</p>
<div class="map st-map" id="map" role="img" aria-label="Где натянуть струны: места на карте"{attr(aria_label=["Где натянуть струны: места на карте", "Tor tortish joylari xaritada", "Stringing places on the map"])}></div>
{"".join(cards)}
<p class="note">{L("Знаете ещё мастера или изменилась цена? Напишите ", "Yana usta bilasizmi yoki narx o‘zgardimi? Yozing: ", "Know another stringer or has a price changed? Write to ")}{TG_DM}.</p>
{FOOT}
</main>
<script src="/scripts/map-controls.js?v=2"></script>
<script>
{JS_LANG}
window.initMap = () => {{
  const g = google.maps, P = {json.dumps(pts, ensure_ascii=False)};
  const map = new g.Map(document.getElementById('map'), {{center: {{lat: 41.31, lng: 69.28}}, zoom: 12, gestureHandling: 'cooperative',
    disableDefaultUI: true, clickableIcons: false, styles: {MAP_STYLE_POI}}});
  mapControls(g, map);
  const b = new g.LatLngBounds();
  P.forEach(p => {{
    const a = document.createElement('a'); a.className = 'st-pin'; a.href = '#' + p.id; a.style.background = p.bg; const im = document.createElement('img'); im.src = p.logo; a.append(im); const nm = () => {{ im.alt = TX(p.n); a.title = TX(p.n); a.setAttribute('aria-label', TX(p.n)); }}; nm(); document.addEventListener('langchange', nm);
    const pos = new g.LatLng(...p.ll), ov = new g.OverlayView(); b.extend(pos);
    ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(a);
    ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ a.style.left = pt.x + 'px'; a.style.top = pt.y + 'px'; }} }};
    ov.onRemove = () => a.remove(); ov.setMap(map);
  }});
  if (P.length > 1) map.fitBounds(b, 56);
}};
window.gm_authFailure = () => document.getElementById('map').remove();   // Google отказал (лимит, ключ) — без серой плашки с ошибкой
const sc = document.createElement('script');
sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language={GMAPS_LANG}&callback=initMap&loading=async'; sc.async = true; document.head.append(sc);
</script>
</body>
</html>
""", encoding="utf-8")


def js_obj(name):
    i = html.index(f"const {name} = ") + len(f"const {name} = ")
    return json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[i:html.index("};", i) + 1] + "))"],
                                     capture_output=True, text=True, check=True).stdout)


def articles():
    """Posts of the main page, archive included: (id, date, [title ru, uz, en], image)."""
    out = []
    for m in re.finditer(r'<article\b([^>]*\bid="(post-[a-z0-9-]+)"[^>]*)>(.*?)</article>', html, re.S):
        attrs, pid, body = m.groups()
        d = re.search(r'\bdata-d="(\d{4}-\d\d-\d\d)"', attrs)
        if not d:
            continue
        h3 = re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S)
        # The title is either three <h3 data-ru/uz/en> or one <h3> with <span data-ru/uz/en> inside
        h = lambda l: (re.search(rf'<h3 data-{l}>(.*?)</h3>', body, re.S) or (h3 and re.search(rf'<span data-{l}>(.*?)</span>', h3.group(1), re.S)) or h3)
        t = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h(l).group(1))).strip() if h(l) else "" for l in ("ru", "uz", "en")]
        img = re.search(r'<img\b(?![^>]*class="a")[^>]*\bsrc="((?!av/)[^"]+)"', body)
        if t[0]:
            out.append((pid, d.group(1), t, img.group(1) if img else ""))
    return out


def search_index(all_courts):
    """search.json for the site search (search.js) on every page: courts, clubs, coaches and every post, archive included."""
    surf, kind, alias, dist, court_dist = js_obj("SURF"), js_obj("KIND"), js_obj("Q_ALIAS"), js_obj("Q_DIST"), js_obj("COURT_DIST")
    absu = lambda u: u if not u or u.startswith(("/", "http")) else "/" + u
    # связь для запросов «телефон Учкуна», «бронь на AJOU»: [адрес, подпись]; соцсети и тренировки сюда не входят
    book = lambda xs: [[u, n if isinstance(n, str) else ""] for u, k, n in xs if k in ("bot", "tg", "playon", "playsport")]
    tels = lambda t: [["tel:" + x, fmt_tel(x)] for x in ([t] if isinstance(t, str) else t or [])]
    roof = {"i": "крытый крытые зал indoor yopiq", "d": "крытый крытые купол indoor yopiq gumbaz", "r": "крытый крытые навес covered ayvon", "o": "открытый открытые outdoor ochiq"}
    who = {"kids": "детский дети детей ребенок kids children bolalar", "women": "женский женщин женщины women ayollar", "men": "мужской мужчин мужчины men erkaklar", "adults": "взрослый взрослые adults kattalar"}
    names = {c["id"]: " ".join(filter(None, [c.get("ru"), c.get("uz"), c.get("en"), dist.get(court_dist.get(c["id"], ""))])) for c in all_courts}
    season_off = js_obj("SEASON_OFF")

    def price3(c):
        """Цена для ответов на «сколько стоит», «РТШОР цена»: как minPrice в index.html (без src и закрытых на сезон покрытий)."""
        pt = [v for k, v in (c.get("pT") or {}).items() if k != "src" and k not in season_off]
        nums = [int(re.sub(r"\D", "", m)) for t in pt for m in re.findall(r"(\d{1,3}(?:[ \u00a0]\d{3})+) сум", t[0])]
        if not nums:
            return None, None
        texts = {tuple(t) for t in pt}
        if len(texts) == 1:
            return list(next(iter(texts))), min(nums)
        n = min(nums)
        return [f"От {n:,} сум в час.".replace(",", " "), f"Soatiga {n:,} so‘mdan.".replace(",", " "), f"From {n:,} sum per hour."], n

    courts = []
    for c in all_courts:
        types = []
        for t in c.get("t", []):
            label = [" · ".join(x for x in (surf.get(t[0], ["", "", ""])[i], kind[t[1]][i] if len(t) > 1 and t[1] in kind else "") if x) for i in range(3)]
            if label not in types:
                types.append(label)
        img = next((t[2] for t in c.get("t", []) if len(t) > 2 and t[2]), c.get("img", ""))
        courts.append({"id": c["id"], "n": [c.get("ru", ""), c.get("uz") or c.get("ru", ""), c.get("en") or c.get("ru", "")],
                       "s": [", ".join(([city_of(c)["n"][i]] if c.get("city") else []) + [t[i] for t in types]) for i in range(3)], "img": absu(img),
                       "k": " ".join(filter(None, [c["id"], *(city_of(c)["n"] if c.get("city") else []), alias.get(c["id"]), dist.get(court_dist.get(c["id"], "")), *(c.get("short") or []), c.get("dRu"), c.get("dUz"), c.get("dEn"), *sorted({roof[t[1]] for t in c.get("t", []) if len(t) > 1 and t[1] in roof})])),
                       "c": tels(c.get("tel")) + book([(b["u"], b["k"], b.get("t")) for b in c.get("bk", [])]), "off": int(c.get("st") == "off")})
        pr, pm = price3(c)
        if pr:   # «сколько стоит»: цена и минимум для сортировки
            courts[-1].update(p=pr, pm=pm)
        if c.get("h") == "00:00–24:00":   # «24/7», «круглосуточно»: как фильтр 24/7 в панели кортов
            courts[-1]["h24"] = 1
    clubs = [{"id": k["id"], "n": k["n"], "s": catalog_line(k["id"], k["d"]), "img": absu(k.get("mark") or k.get("logo", "")),
              "k": " ".join(filter(None, [*map(plain, k["d"]), *(x for i in k.get("courts", []) for x in (names.get(i), alias.get(i))), *(n for p in k.get("pts", []) for n in p["n"])]))} for k in CLUBS]
    coaches = [{"id": t["id"], "n": t["n"], "s": t["f"], "img": absu(fast_images.crop(t["photo"], t["id"], face_frame(t["photo"])) if t.get("photo") else ""), "k": " ".join([plain(" ".join(t["d"])).replace("\n\n", " "), *(names.get(i, "") for i in t.get("courts", [])), *(who.get(w, "") for w in t.get("for", []))]),
                "c": tels(t.get("tel")) + book(t.get("links", []))} for t in TRAINERS]
    news_ids = {m[1] for m in news_pages.ARTICLE.finditer(html)}
    own = {p: f"/tournaments/{t['id']}/" for t in json.loads((ROOT / "tournaments.json").read_text(encoding="utf-8"))["tournaments"] for p in t.get("posts", [])}
    own |= {p: f"/post/{p}/" for p in news_ids}  # у турнира и новости своя страница: карточка на главной уходит
    posts = [{"id": pid, "d": d, "n": t, "img": absu(img), **({"page": own[pid]} if pid in own else {})}
             for pid, d, t, img in articles()]
    pages = [{"url": "/stringing/", "n": ["Где натянуть струны", "Raketkaga tor qayerda tortiladi", "Where to restring a racket"],
              "s": ["Мастерские в Ташкенте", "Toshkentdagi ustaxonalar", "Stringing in Tashkent"], "img": "/img/gear_blade100pro.webp",
              "k": "струны струна натяжка натянуть перетянуть перетяжка ракетка ракетки стрингинг намотка tor tortish raketka string strings restring stringing racket "
                   + " ".join(x["n"] for x in STRINGING)},
             *([{"url": "/trainers/fergana/", "n": ["Тренеры по теннису в Фергане", "Farg‘onadagi tennis murabbiylari", "Tennis coaches in Fergana"],
              "s": ["Фергана", "Farg‘ona", "Fergana"], "img": "/" + FERGANA[0]["photo"],
              "k": "фергана фаргона farg'ona fargona fergana тренер тренеры murabbiy coach " + " ".join(x["n"] for x in FERGANA)}] if FERGANA else []),
             {"url": "/courts/cemetery/", "n": ["Кладбище кортов", "Kortlar qabristoni", "Court graveyard"],
              "s": ["Снесённые и закрытые корты", "Buzilgan va yopilgan kortlar", "Demolished and closed courts"], "img": "/img/cemetery/matonat-courts-1-4.webp",
              "k": "кладбище снесли снос снесённые закрыли закрытые бывшие корты buzildi qabriston demolished closed graveyard "
                   + " ".join(x["n"] for _, xs in CEMETERY for x in xs)}]
    first = lambda k: next((photos_of(c)[0] for c in all_courts if (c.get("city") or "tashkent") == (k or "tashkent") and photos_of(c)), "img/og-site.jpg")
    pages += [{"url": f"/courts/{k}/" if k else "/courts/", "n": [f"Корты {v['in'][0]}", f"{v['in'][1]} kortlar", f"Courts {v['in'][2]}"], "s": ["Адреса, фото и карта", "Manzillar, suratlar va xarita", "Addresses, photos and a map"],
               "img": "/" + first(k), "k": "корты теннис tennis kortlari courts " + " ".join(v["n"])} for k, v in [(None, COUNTRY), *CITIES.items()]]
    pages += T_SEARCH
    fast_images.covers(html)
    for x in (*courts, *clubs, *posts, *pages):   # в поиске картинка до 230 точек: берем копию 480
        yt = fast_images.YT.match(x["img"])
        c = fast_images.cover(x["img"]) if yt else x["img"]
        x["img"] = absu(fast_images.copy(c, "s")) if c else x["img"]
    (ROOT / "search.json").write_text(json.dumps({"courts": courts, "clubs": clubs, "coaches": coaches, "posts": posts, "pages": pages}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


courts, seen = [], set()
for c in json.loads(raw):
    cid = c.get("id", "")
    if not re.fullmatch(r"[a-z0-9-]{1,40}", cid):
        raise SystemExit(f"Court without a valid id: {c.get('ru')}")
    if cid in seen:
        raise SystemExit(f"Duplicate court id: {cid}")
    seen.add(cid)
    court_page(c)
    court_thumbs(c)
    # Old address court/<id>/ (19.11, a few hours) forwards to courts/<id>/.
    (ROOT / "court" / cid).mkdir(parents=True, exist_ok=True)
    (ROOT / "court" / cid / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><title>{esc(c.get("ru"))} · Tennis Daily</title>'
        f'<link rel="canonical" href="{SITE}courts/{cid}/"><meta name="robots" content="noindex">'
        f'<meta http-equiv="refresh" content="0; url=/courts/{cid}/"><a href="/courts/{cid}/">{esc(c.get("ru"))}</a>\n', encoding="utf-8")
    ll = c.get("ll") or []
    if not (len(ll) == 2 and -90 <= ll[0] <= 90 and -180 <= ll[1] <= 180):
        continue  # no usable coordinates: the bot will not offer this court
    courts.append({
        "id": cid,
        "name": {"ru": c.get("ru", ""), "uz": c.get("uz") or c.get("ru", ""), "en": c.get("en") or c.get("ru", "")},
        "lat": ll[0],
        "lon": ll[1],
    })

for city in [None, *CITIES]:
    if city in seen:
        raise SystemExit(f"Адрес /courts/{city}/ занят кортом")
    landing_page(json.loads(raw), city)
# Old address /korty/ (published 19.11 for a few hours) forwards to /courts/.
old = ROOT / "korty"
old.mkdir(exist_ok=True)
(old / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Теннисные корты Узбекистана</title>'
    f'<link rel="canonical" href="{SITE}courts/"><meta name="robots" content="noindex">'
    f'<meta http-equiv="refresh" content="0; url=/courts/"><a href="/courts/">Теннисные корты Узбекистана</a>\n', encoding="utf-8")
by_id = {c["id"]: c for c in json.loads(raw)}
for t in TRAINERS:
    if not re.fullmatch(r"[a-z0-9-]{1,40}", t["id"]):
        raise SystemExit(f"Trainer without a valid id: {t['n'][0]}")
    trainer_page(t, by_id)
trainers_landing(TRAINERS, by_id)
T_CTX = {"REVIEW_URL": REVIEW_URL, "ROOT": ROOT, "SITE": SITE, "esc": esc, "head": head, "TOP": TOP, "NAV": NAV, "FOOT": FOOT,
         "by_id": by_id, "photos_of": photos_of, "post_t": {a[0]: a[2] for a in articles()}}
T_CTX_PAGES = tournament_pages.Pages(T_CTX)
for k in CLUBS:
    if not re.fullmatch(r"[a-z0-9-]{1,40}", k["id"]):
        raise SystemExit(f"Club without a valid id: {k['n']}")
    club_page(k, by_id)
clubs_landing(by_id)
# Турниры: /tournaments/ и /tournaments/<id>/ из tournaments.json (scripts/tournament_pages.py)
T_URLS, T_SEARCH, T_SM = tournament_pages.build(T_CTX)
news_pages.build(html, ROOT, head, TOP.replace("{NAV}", NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"')), FOOT, L, nb_html)
sitemap_page(by_id)
stringing_page(by_id)
if FERGANA:
    fergana_page()
for t in FERGANA:  # своя страница у каждого тренера Ферганы, как у тренеров Ташкента
    trainer_page({"id": t["id"], "n": [t["n"]], "d": [t["d"]], "photo": t["photo"], "tel": t.get("tel"), "free": t.get("free"),
                  "links": [(u, "", n) for u, n in t.get("links", [])],
                  "city": ("Фергане", "Фергана", "/trainers/fergana/", "Тренеры в Фергане"), "small_photo": True}, by_id)
cemetery_page()
search_index(json.loads(raw))
write_sitemap(sorted(seen))
# Stringing places and club points for the location bot (it reads only id, name and coordinates).
courts += [{"id": f'str-{p["id"]}', "name": {"ru": p["n"], "uz": p["n"], "en": p["n"]}, "lat": p["ll"][0], "lon": p["ll"][1]}
           for p in STRINGING if p.get("ll")]
courts += [{"id": f'club-{k["id"]}-{i + 1}', "name": dict(zip(("ru", "uz", "en"), p["n"])), "lat": p["ll"][0], "lon": p["ll"][1]}
           for k in CLUBS for i, p in enumerate(k.get("pts", []))]
out = ROOT / "courts.json"
out.write_text(json.dumps({"courts": courts}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
for t in TRAINERS:   # карточки тренеров на главной собирает скрипт
    if t.get("photo"):
        fast_images.copy(t["photo"], "t", force=True)
        fast_images.copy(t["photo"], "l", force=True)
fast_images.run()
print(f"Wrote {len(courts)} courts to {out.name} and {len(seen)} pages to courts/")
