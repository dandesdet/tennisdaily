"""Build courts.json, courts/<id>/ pages (old court/<id>/ forward to them), the /courts/ landing page, sitemap.xml and robots.txt from COURTS in index.html.

The Telegram location bot reads https://tennisdaily.uz/courts.json, so the site
stays the single source of court coordinates. Run after editing COURTS:
    python3 scripts/build_courts_json.py
Requires Node.js (used to evaluate the COURTS literal) and Pillow (preview images).
"""

import json
import hashlib
import re
import subprocess
from urllib.parse import quote
from html import escape
from PIL import Image, ImageOps
from typo import nb
import tournament_pages
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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
_ms = html.index("const MAP_STYLE = [")
MAP_STYLE = html[_ms + len("const MAP_STYLE = "):html.index("\n];", _ms) + 2]
# As MAP_STYLE_POI in index.html: landmarks, parks, places of worship and sports complexes stay visible; shops and cafes stay hidden.
MAP_STYLE_POI = MAP_STYLE[:-1] + "".join(f"  {{featureType: '{f}', stylers: [{{visibility: 'on'}}]}},\n" for f in ("poi.attraction", "poi.park", "poi.place_of_worship", "poi.sports_complex")) + "]"
# «Спутник / Карта» button on every map (hybrid: satellite with landmark labels), as satToggle() in index.html.
SAT_JS = ("{ const b = document.createElement('button'); b.type = 'button'; b.className = 'map-sat';"
          " const set = () => { b.textContent = map.getMapTypeId() === 'hybrid' ? 'Карта' : 'Спутник'; };"
          " b.onclick = () => { map.setMapTypeId(map.getMapTypeId() === 'hybrid' ? 'roadmap' : 'hybrid'); set(); };"
          " set(); map.controls[g.ControlPosition.TOP_LEFT].push(b); }")
_ls = html.index("const LANDMARKS = [")
LANDMARKS = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[_ls + len("const LANDMARKS = "):html.index("\n];", _ls) + 2] + "))"],
                                      capture_output=True, text=True, check=True).stdout)
GMAPS_KEY = re.search(r"const GMAPS_KEY = '([^']+)'", html)[1]   # domain-restricted browser key, same as index.html


SURF = {"c": "грунт", "h": "хард", "k": "ковер", "x": ""}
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
:root{--ink:#111;--muted:#4F4F4F;--line:#E4E4E0;--soft:#F4F4F0;--ball:#DCEB4C;--court:#1E4D3A;--clay:#B5432A;--visited:#6E8379;--r-img:24px;--r-inner:12px}
*{box-sizing:border-box}body{margin:0;font:400 16px/1.5 'Golos Text',-apple-system,sans-serif;color:var(--ink);background:#fff}
main{max-width:1240px;margin:0 auto;padding:20px 20px 64px}main.narrow{max-width:880px}a{color:var(--court)}a.ig{white-space:nowrap}a.ig::before{content:'';display:inline-block;width:18px;height:18px;margin-right:5px;vertical-align:-4px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cdefs%3E%3CradialGradient id='g' cx='.3' cy='1.07' r='1.2'%3E%3Cstop offset='0' stop-color='%23FFD776'/%3E%3Cstop offset='.25' stop-color='%23F3A554'/%3E%3Cstop offset='.5' stop-color='%23E1306C'/%3E%3Cstop offset='.8' stop-color='%23C13584'/%3E%3Cstop offset='1' stop-color='%235B51D8'/%3E%3C/radialGradient%3E%3C/defs%3E%3Crect width='24' height='24' rx='6.5' fill='url(%23g)'/%3E%3Crect x='5' y='5' width='14' height='14' rx='4.2' fill='none' stroke='%23fff' stroke-width='1.9'/%3E%3Ccircle cx='12' cy='12' r='3.3' fill='none' stroke='%23fff' stroke-width='1.9'/%3E%3Ccircle cx='16.4' cy='7.6' r='1.1' fill='%23fff'/%3E%3C/svg%3E") center/contain no-repeat}
.head{position:sticky;top:8px;z-index:20;margin-inline:-16px;padding-inline:16px;border-radius:20px;corner-shape:squircle;background:color-mix(in srgb,#fff 70%,transparent);-webkit-backdrop-filter:blur(20px) saturate(1.8);backdrop-filter:blur(20px) saturate(1.8);box-shadow:0 0 0 1px #0000000a,0 8px 28px #00000012;transition:transform .7s cubic-bezier(.22,1,.36,1),box-shadow .3s}.head .bar{border-bottom:0}.head.away{transform:translateY(calc(-100% - 16px));box-shadow:none}@media (prefers-reduced-motion:reduce){.head{transition:none}}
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
.cmap-wrap{position:relative}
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
footer{margin-top:120px;padding:40px 0 64px;border-top:1px solid var(--ink);display:grid;grid-template-columns:1.2fr 1fr;gap:48px}
footer h4{font:500 24px 'Literata',Georgia,serif;margin:0 0 10px}footer p{margin:0 0 8px;color:var(--muted)}footer a{font-weight:600;text-decoration:none;color:var(--court)}
.tg-btn{display:inline-flex;align-items:center;gap:10px;height:56px;padding:0 28px 0 24px;margin:8px 0 0;border-radius:999px;background:var(--ball);color:var(--ink)!important;font:600 18px/1 'Golos Text',sans-serif;text-decoration:none;box-shadow:0 0 0 1px #A9B82C inset,0 6px 16px rgba(169,184,44,.35)}
.tg-btn svg{width:22px;height:22px}
@media(max-width:760px){footer{grid-template-columns:1fr;gap:24px}.section-nav a{padding:0 14px}}
h1{font:500 clamp(36px,6vw,64px)/1.05 'Literata',Georgia,serif;margin:32px 0 12px;letter-spacing:-.01em}
h2{font:500 clamp(26px,3vw,36px)/1.15 'Literata',Georgia,serif;margin:48px 0 12px}
h3{font:500 22px/1.2 'Literata',Georgia,serif;margin:0 0 6px}h3 a{color:var(--ink);text-decoration:none}
.lead{font-size:18px;color:var(--muted);margin:0 0 24px;max-width:760px}
.closed{display:inline-block;margin:0 0 16px;padding:8px 16px;border-radius:999px;corner-shape:squircle;background:var(--ink);color:#fff;font-weight:600;font-size:18px}
.ph{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:var(--r-img);background:var(--soft)}
dl{display:grid;grid-template-columns:minmax(120px,max-content) 1fr;gap:8px 20px;margin:20px 0}dt{color:var(--muted)}dd{margin:0}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:8px 18px;border-radius:999px;background:var(--ball);color:var(--ink);font-weight:600;text-decoration:none}
.btn:hover{background:#D0E03A}
.map{height:560px;border-radius:var(--r-img);background:var(--soft);z-index:0}
.lm{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px}.lm button{display:block;width:100%;height:100%;padding:0;border:0;border-radius:50%;background:none;cursor:zoom-in}
.lm img{width:100%;height:100%;object-fit:cover;border:2px solid #fff;border-radius:50%;box-shadow:0 1px 4px #0004;transition:transform .15s}
.map:not(.zoomed) .lm{width:24px;height:24px;margin:-12px 0 0 -12px}
@media(hover:hover){.lm:hover img{transform:scale(1.35)}}
.court-map-label{pointer-events:none;color:var(--ink)!important;font:600 12px 'Golos Text',sans-serif!important;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}
.court-preview{width:min(280px,calc(100vw - 72px));font:400 15px/1.4 'Golos Text',sans-serif}.court-preview>b{display:block;font:500 22px/1.2 'Literata',Georgia,serif;padding-right:32px}
.court-preview img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px;margin:10px 0 8px}.court-preview .more{font-weight:600;color:var(--court);text-decoration:none}
.court-marker-type{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 0}
.tg{display:inline-flex;align-items:center;gap:6px;font-weight:600;font-size:14px;background:var(--soft);border-radius:999px;padding:2px 10px 2px 8px}
.tg::before{content:'';width:8px;height:8px;border-radius:50%}.tg.c::before{background:#C2683A}.tg.h::before{background:#2F6DB5}.tg.k::before{background:#4F7A4A}
dialog.lb{border:0;padding:0;background:none;max-width:min(1100px,94vw)}dialog.lb::backdrop{background:#000c}
dialog.lb img{display:block;max-width:100%;max-height:84vh;border-radius:12px}dialog.lb figcaption{color:#fff;font:600 16px 'Golos Text',sans-serif;margin-top:10px}
dialog.lb form{position:absolute;top:10px;right:10px}dialog.lb form button{width:44px;height:44px;border:0;border-radius:50%;background:#fffd;font-size:22px;cursor:pointer}
.lm span{position:absolute;left:50%;bottom:calc(100% + 3px);transform:translateX(-50%);font:600 13px 'Golos Text',sans-serif;white-space:nowrap;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff;opacity:0;transition:opacity .15s}
.lm:hover span,.map.zoomed .lm span{opacity:1}.lm[hidden]{display:none}
.court-marker{background:none;border:0}.court-dot{display:block;width:100%;height:100%;border:2px solid #fff;border-radius:50%;background:var(--c);box-shadow:0 1px 4px #0005}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0 0;color:var(--muted);font-size:14px}.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
.grid{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px 32px}
.grid li{display:grid;align-content:start;gap:8px}.grid .ph{margin-bottom:8px}.grid p{margin:0;color:var(--muted)}.grid .meta{color:var(--ink)}
.grid .ph.none{display:block;background:var(--soft) url(/img/ball.png) center/40px no-repeat}
.coach-thumb{display:block;overflow:hidden}.coach-thumb img{display:block;width:100%;height:100%;object-fit:cover}
.club-logo{position:relative;aspect-ratio:16/9;border-radius:var(--r-img);overflow:hidden;isolation:isolate}
.club-logo::after{content:"";position:absolute;inset:0;z-index:1;pointer-events:none;border-radius:inherit;background:rgba(17,17,17,.035);box-shadow:inset 0 0 0 1px rgba(17,17,17,.08)}
.club-logo img{position:absolute;inset:0;margin:auto;height:100%;width:auto;aspect-ratio:1}.grid .club-logo{margin-bottom:8px}
.map-sat{margin:10px;height:40px;padding:0 16px;border:0;border-radius:999px;corner-shape:squircle;background:#fff;color:var(--ink);font:600 15px 'Golos Text',sans-serif;box-shadow:0 1px 4px rgba(0,0,0,.3);cursor:pointer}.map-sat:hover{background:var(--soft)}.club-coaches{margin:48px 0 20px}.club-coaches+.grid{margin-bottom:40px}
.grid a.card{display:block;color:inherit;text-decoration:none}.grid a.card:hover h3{color:var(--court)}
.leaflet-popup-content{font:600 15px/1.35 'Golos Text',sans-serif;margin:10px 14px}.leaflet-popup-content a{color:var(--court)}
.note{color:var(--muted);font-size:14px}.grid+.note{margin-top:64px;padding-top:24px;border-top:1px solid var(--line)}
.rev{list-style:none;padding:0;margin:0}.rev li{border-top:1px solid var(--line);padding:16px 0}.rev li p{margin:0}.rev .meta{margin:0;color:var(--muted);font-size:14px}.rev .rt{margin-top:8px}
.rev li.pending>.rt,.rev li.pending .meta{opacity:.6}.rev li.pending .note{margin:6px 0 0}
.rf{margin:16px 0}.rf summary{list-style:none;cursor:pointer;width:max-content}.rf summary::-webkit-details-marker{display:none}.rf[open] summary{display:none}
.rf-form{display:grid;gap:14px;max-width:560px}.rf-form p{margin:0}.rf-form label{display:grid;gap:6px;font-size:14px;color:var(--muted)}
.rf-form input:not([type=radio]),.rf-form textarea{font:inherit;font-size:16px;color:var(--ink);padding:10px 12px;border:1px solid var(--line);border-radius:var(--r-inner);background:#fff}
.rf-form input:focus-visible,.rf-form textarea:focus-visible{outline:2px solid var(--court);outline-offset:-1px}.rf-form button{border:0;font:inherit;font-weight:600;cursor:pointer}.rf-form button:disabled{opacity:.5}
.stars{--v:0;display:inline-block;width:160px;height:32px;vertical-align:middle;background:linear-gradient(90deg,var(--court) calc(var(--v)*10%),var(--line) 0);-webkit-mask:var(--star) 0 0/32px 32px repeat-x;mask:var(--star) 0 0/32px 32px repeat-x;--star:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 2.5l2.8 6.4 6.9.6-5.2 4.6 1.6 6.8L12 17.3l-6.1 3.6 1.6-6.8-5.2-4.6 6.9-.6z'/%3E%3C/svg%3E")}
.stars.sm{width:80px;height:16px;-webkit-mask-size:16px 16px;mask-size:16px 16px;display:block;margin:6px 0 0}
.rf-rate{display:grid;gap:6px;font-size:14px;color:var(--muted)}.rf-rate .rf-val{min-height:1.4em}.rate{position:relative;width:max-content;border-radius:4px}.rate .stars{cursor:pointer;touch-action:manipulation}
.rate input{position:absolute;inset:0;width:100%;margin:0;opacity:0;pointer-events:none}.rate:has(input:focus-visible){outline:2px solid var(--court);outline-offset:4px}
.coach-videos{display:flex;gap:16px;overflow-x:auto;scroll-snap-type:x mandatory;padding:0 0 12px;margin:20px 0}.coach-videos figure{flex:0 0 min(140px,85%);min-width:0;margin:0;scroll-snap-align:start}.coach-video-open{position:relative;display:block;border-radius:var(--r-img);overflow:hidden;background:#111}.coach-video-open img{display:block;width:100%;aspect-ratio:9/16;object-fit:contain}.coach-video-open svg{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:44px;height:44px;border-radius:50%;background:#0009;color:#fff;padding:12px;box-sizing:border-box;pointer-events:none}.coach-video-open:focus-visible{outline:3px solid var(--court);outline-offset:3px}.coach-videos figcaption{margin-top:8px;color:var(--muted);font-size:14px}dialog.coach-player{width:min(94vw,calc((92vh - 52px)*.5625));width:min(94vw,calc((92dvh - 52px)*.5625));max-width:94vw;max-height:94dvh;overflow:visible}.coach-video-toolbar{display:flex;align-items:center;height:44px;margin-bottom:8px;color:#fff}.coach-video-count{color:#fff;font:600 14px/1.4 var(--body,sans-serif)}dialog.coach-player .coach-video-close{display:grid;place-items:center;position:static;margin-left:auto;width:44px;height:44px;border:0;border-radius:0;padding:0;background:none;color:#fff;cursor:pointer}.coach-video-close svg{width:24px;height:24px;pointer-events:none}.coach-video-close:focus-visible{outline:2px solid #fff;outline-offset:-4px}.coach-video-stage{position:relative}dialog.coach-player video{display:block;width:100%;aspect-ratio:9/16;height:auto;object-fit:contain;background:#111;border-radius:12px}dialog.coach-player .coach-video-nav{display:none;position:absolute;top:50%;transform:translateY(-50%);width:44px;height:44px;z-index:1;border:0;border-radius:50%;background:#fffd;color:#111;font-size:32px;line-height:1;cursor:pointer}.coach-video-prev{left:8px}.coach-video-next{right:8px}body:has(dialog.coach-player[open]){overflow:hidden}
.rev-ph{display:flex;gap:8px;margin-top:10px}.rev-ph img{width:96px;height:96px;object-fit:cover;border-radius:var(--r-inner);display:block;cursor:zoom-in}.rf-ph{margin-top:-6px}
.rf-add{display:flex;align-items:center;gap:12px;font-size:14px;color:var(--muted)}.rf-btn{display:inline-flex!important;align-items:center;gap:8px;min-height:44px;padding:8px 18px;border-radius:999px;background:var(--soft);color:var(--ink)!important;font-size:16px!important;font-weight:600;cursor:pointer;transition:background .15s}.rf-btn:hover{background:var(--line)}.rf-btn:has(input:focus-visible){outline:2px solid var(--court);outline-offset:2px}
.rf-btn input{position:absolute;width:1px;height:1px;opacity:0}
.hp{position:absolute;left:-9999px;width:1px;height:1px}
.gal{position:relative}.gal figure{margin:0}.gal figure[hidden]{display:none}.gal figcaption{margin-top:8px;color:var(--muted)}
.gal .nav{position:absolute;top:calc(50% - 40px);width:44px;height:44px;border:0;border-radius:50%;background:#fffd;color:var(--ink);font:400 26px/1 'Golos Text',sans-serif;cursor:pointer;box-shadow:0 1px 6px #0003}
.gal .nav:hover{background:#fff}.gal .prev{left:12px}.gal .next{right:12px}
.thumbs{display:flex;gap:8px;margin:12px 0 0;padding:0;list-style:none;overflow-x:auto}
.thumbs button{flex:none;width:112px;padding:0;border:2px solid transparent;border-radius:var(--r-inner);background:none;cursor:pointer;overflow:hidden}
.thumbs button[aria-current="true"]{border-color:var(--ink)}.thumbs img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.cfind{margin:16px 0}
.cfind-bar{display:flex;align-items:center;gap:12px;min-height:72px;padding:0 12px 0 24px;border:1px solid var(--soft);border-radius:999px;corner-shape:squircle;background:var(--soft);cursor:text;transition:background .15s,border-color .15s}
.cfind-bar:hover{border-color:var(--line)}
.cfind.open .cfind-bar,.cfind-bar:focus-within{background:#fff;border-color:var(--ink)}
.cfind-bar>svg{flex:none;color:var(--muted)}
.cfind-bar input{flex:1;min-width:40px;height:56px;border:0;padding:0;background:none;color:var(--ink);font:400 22px/1.2 'Golos Text',sans-serif;outline:none}
.cfind-bar input::placeholder{color:var(--muted)}
.cfind-bar input::-webkit-search-cancel-button{display:none}
.cfind-tok{flex:0 1 auto;min-width:0;display:inline-flex;align-items:center;gap:10px;height:48px;padding:0 8px 0 8px;border:0;border-radius:999px;corner-shape:squircle;background:var(--ink);color:#fff;font:500 18px/1 'Golos Text',sans-serif;cursor:pointer;white-space:nowrap}
.cfind-tok .l{overflow:hidden;text-overflow:ellipsis}
.cfind-tok .x{flex:none;display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:#ffffff26;font-size:18px;line-height:1}
.cfind-tok:hover .x{background:#ffffff40}
.cfind-x{flex:none;display:grid;place-items:center;width:48px;height:48px;border:0;border-radius:50%;background:none;color:var(--muted);cursor:pointer;transition:background .15s}
.cfind-x:hover{background:var(--soft);color:var(--ink)}
.cfind-x[hidden],.cfind-tok[hidden]{display:none}
.cfilt{display:flex;flex-wrap:wrap;gap:10px;padding:16px 0 4px}
.cfilt[hidden]{display:none}
.cfind.open .cfilt{animation:cfind-in .18s ease-out}
@keyframes cfind-in{from{opacity:0;transform:translateY(-6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.cfind.open .cfilt{animation:none}}
.cfilt button{display:inline-flex;align-items:center;gap:10px;height:48px;padding:0 22px;border:0;border-radius:999px;corner-shape:squircle;background:var(--soft);color:var(--ink);font:500 18px/1 'Golos Text',sans-serif;cursor:pointer;transition:background .15s,transform .1s}
.cfilt button:has(.ic){padding-left:8px}
.cfilt button:hover{background:var(--line)}.cfilt button:active{transform:scale(.97)}
.cfilt button[aria-pressed="true"]{background:var(--ink);color:#fff}
.cfilt small{font:500 15px/1 'Golos Text',sans-serif;opacity:.55}
.cfilt .ic,.cfind-tok .ic{flex:none;display:grid;place-items:center;width:32px;height:32px;border-radius:50%;color:#fff}
.ic svg{width:18px;height:18px}
.ic.h{background:#2F6DB5}.ic.c{background:#C2683A}.ic.now{background:var(--ball);color:var(--ink)}.ic.d24{background:var(--court)}
@media (max-width:700px){
  .cfind-bar{min-height:56px;padding:0 6px 0 18px;gap:8px}
  .cfind-bar:has(.cfind-tok:not([hidden])){padding-left:6px}.cfind-bar:has(.cfind-tok:not([hidden]))>svg{display:none}.cfind-bar input{min-width:24px}
  .cfind-bar input{height:44px;font-size:18px}
  .cfind-tok{height:40px;font-size:16px;gap:8px}.cfind-tok .ic,.cfind-tok .x{width:28px;height:28px}
  .cfind-x{width:44px;height:44px}
  .cfilt{gap:8px}.cfilt button{height:44px;font-size:16px;padding:0 18px}.cfilt button:has(.ic){padding-left:6px}
}
.grid li[hidden]{display:none}
.bar-r{display:flex;align-items:center;gap:8px}.dm{display:none}.bar[data-date=mid] .dl{display:none}.bar[data-date=mid] .dm{display:inline}.bar[data-date=none] #today{display:none}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.sm{margin:40px 0}.sm h2{margin:0 0 12px}.sm ul{list-style:none;padding:0;margin:0;columns:2;column-gap:32px}.sm li{break-inside:avoid;padding:6px 0}.sm .meta{color:var(--muted);white-space:nowrap}.sm ul.sm-posts{columns:1}@media (max-width:640px){.sm ul{columns:1}}
@media(max-width:1000px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.grid{grid-template-columns:1fr}.map{height:420px}dl{grid-template-columns:1fr;gap:2px}dd{margin-bottom:8px}}
/* Состояния ссылок одинаковы на всех страницах: hover — цвет глины, active — приглушение, visited — приглушённый зелёный */a{transition:color .15s,background-color .15s,text-decoration-color .15s,opacity .15s}:where(p,li,dd,td,figcaption,footer) a:not([class]):hover{color:var(--clay)}a:active{opacity:.6}:where(p,li,dd,td,figcaption,footer) a:not([class]):visited{color:var(--visited);text-decoration-color:var(--visited)}"""


def ru_plural(n, one, few, many):
    n = abs(n) % 100
    if 11 <= n <= 14:
        return many
    return {1: one, 2: few, 3: few, 4: few}.get(n % 10, many)


def esc(x):
    return escape(nb(str(x or "")), quote=True)


def gallery_items(c):
    out, seen = [], set()
    for t in c.get("t", []):
        if len(t) > 2 and t[2] and t[2] not in seen and (ROOT / t[2]).exists():
            seen.add(t[2])
            label = (t[3][0] if len(t) > 3 and t[3] else "") or \
                " ".join(x for x in [SURF.get(t[0], ""), KIND.get(t[1], "")] if x).capitalize()
            out.append((t[2], label))
    if c.get("img") and c["img"] not in seen and (ROOT / c["img"]).exists():
        out.append((c["img"], "Общий вид"))
    return out


GALLERY_JS = """<script>
(() => {
  const g = document.querySelector('.gal'); if (!g) return;
  const figs = g.querySelectorAll('figure'), th = document.querySelectorAll('.thumbs button');
  let cur = 0;
  const show = i => { cur = (i + figs.length) % figs.length;
    figs.forEach((f, k) => f.hidden = k !== cur); th.forEach((b, k) => b.setAttribute('aria-current', k === cur)); };
  g.querySelector('.prev')?.addEventListener('click', () => show(cur - 1));
  g.querySelector('.next')?.addEventListener('click', () => show(cur + 1));
  th.forEach((b, k) => b.addEventListener('click', () => show(k)));
  document.addEventListener('keydown', e => {
    if (e.target.closest('input,textarea')) return;
    if (e.key === 'ArrowLeft') show(cur - 1); else if (e.key === 'ArrowRight') show(cur + 1);
  });
})();
</script>"""


def photos_of(c):
    return [t[2] for t in c.get("t", []) if len(t) > 2 and t[2] and (ROOT / t[2]).exists()] + \
           ([c["img"]] if c.get("img") and (ROOT / c["img"]).exists() else [])


# Превью для списка кортов на главной: строка показывает фото шириной 112 точек (на телефоне — полколонки),
# поэтому вместо полного файла грузим копию шириной 560 точек. Путь: img/courts/x.webp → img/thumbs/courts/x.webp.
THUMB_W = 560


def thumb_path(p):
    return "img/thumbs/" + re.sub(r"\.\w+$", ".webp", p[4:] if p.startswith("img/") else p)


def court_thumbs(c):
    for p in photos_of(c):
        src, out = ROOT / p, ROOT / thumb_path(p)
        if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            if im.width > THUMB_W:
                im = im.resize((THUMB_W, round(im.height * THUMB_W / im.width)), Image.LANCZOS)
            im.save(out, "WEBP", quality=80, method=6)


NUM_RU = ["", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять", "десять",
          "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать", "шестнадцать", "семнадцать",
          "восемнадцать", "девятнадцать", "двадцать"]
NOUN_RU = {"c": ("грунт", "грунта", "грунтов"), "h": ("хард", "харда", "хардов"), "k": ("ковер", "ковра", "ковров"),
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


def price_lines(c):
    pT = c.get("pT") or {}
    src = pT.get("src", [""])[0]
    out = []
    for k, v in pT.items():
        if k == "src":
            continue
        label = " ".join(x for x in [SURF.get(k[0], ""), KIND.get(k[1:], "")] if x)
        out.append(f"{label.capitalize()}: {v[0]}" if label else v[0])
    return out, src


def booking_links(c):
    out = []
    for b in c.get("bk", []):
        u = b.get("u", "")
        if not u.startswith("http"):
            continue
        name = b.get("t") if b.get("t") and b.get("k") in ("tg", "ig") else BK.get(b.get("k")) or b.get("t") or \
            ("@" + u.rsplit("/", 1)[-1] if "t.me/" in u else u.split("/")[2].removeprefix("www."))
        out.append((u, name))
    return out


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
    """Ссылка брони; у Instagram — цветная иконка, как на главной."""
    cls = ' class="ig"' if "instagram.com/" in u else ""
    return f'<a{cls} href="{esc(u)}" rel="noopener">{esc(n)}</a>'


def court_jsonld(c, url, image):
    d = {"@context": "https://schema.org", "@type": "SportsActivityLocation", "name": c.get("ru"),
         "description": c.get("dRu"), "url": url, "sport": "Tennis",
         "address": {"@type": "PostalAddress", "addressLocality": "Ташкент", "addressCountry": "UZ"}}
    ll = c.get("ll") or []
    if len(ll) == 2:
        d["geo"] = {"@type": "GeoCoordinates", "latitude": ll[0], "longitude": ll[1]}
    if c.get("tel"):
        d["telephone"] = c["tel"]
    if image:
        d["image"] = image
    m = re.fullmatch(r"(\d\d:\d\d)–(\d\d:\d\d)", c.get("h") or "")
    if m and c.get("st") != "off":
        days = [SCHEMA_DAYS[i] for i in range(7) if i not in (c.get("offDays") or [])]
        d["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": days,
                                           "opens": m[1], "closes": "23:59" if m[2] in ("24:00", "00:00") else m[2]}]
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"


def head(title, desc, url, image):
    img = (f'<meta property="og:image" content="{image}">\n<meta property="og:image:width" content="1200">\n'
           f'<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">\n') if image else ""
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<script>/* Картинка не загрузилась (например, во время публикации сайта) — через 1,5 с пробуем ещё раз, один раз; если её onerror уже сменил src, не мешаем */addEventListener('error',e=>{{const i=e.target,s=i.src;if(i.tagName!=='IMG'||!s||s.startsWith('data:')||i.dataset.retry===s)return;i.dataset.retry=s;setTimeout(()=>{{if(i.src===s)i.dataset.retry=i.src=s+(s.includes('?')?'&':'?')+'retry=1'}},1500)}},true)</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Tennis Daily">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
{img}<link rel="canonical" href="{url}">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<style>{CSS}</style>
<link rel="stylesheet" href="/styles/site-header.css?v=1">
<link rel="stylesheet" href="/styles/winter.css?v=3">
<script src="/scripts/winter.js?v=4" defer></script>
"""


# Language switch is hidden: these pages exist in Russian only (a visible control must work).
NAV = """<nav class="section-nav" aria-label="Tennis Daily"><a href="/tournaments/">Турниры</a><a href="/#results">Результаты</a><a href="/#news">Новости</a><a aria-current="page" href="/courts/">Корты</a><a href="/clubs/">Клубы</a><a href="/trainers/">Тренеры</a></nav>
"""
TOP = """<div class="head">
<div class="bar"><a class="logo" href="/" aria-label="Tennis Daily">Tennis Da<span class="b" aria-hidden="true"></span><span class="i">i</span>ly</a>{NAV}<span class="bar-r"><button type="button" class="ss-open"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><span class="vh">Поиск по сайту</span></button></span></div>
</div>
<script src="/search.js" defer></script>
<script>{const h=document.querySelector(".head");let last=scrollY,off=0,idle;const put=()=>{h.style.transform=off?`translateY(${-off}px)`:"";h.classList.toggle("away",off>=h.offsetHeight+16)};addEventListener("scroll",()=>{const y=scrollY,d=y-last;last=y;const H=h.offsetHeight+16;off=Math.min(H,Math.max(0,off+d),Math.max(0,y));h.style.transition="none";put();clearTimeout(idle);idle=setTimeout(()=>{if(off>0&&off<H){off=Math.min(off>H/2?H:0,Math.max(0,scrollY));h.style.transition="";put()}},120)},{passive:true});h.addEventListener("focusin",()=>{off=0;h.style.transition="";put()})}</script>
<script>{const b=document.querySelector(".bar"),n=b.querySelector(".section-nav"),t=document.getElementById("today");let w=0;const ok=two=>b.querySelector(".logo").getBoundingClientRect().right+12<=b.querySelector(".bar-r").getBoundingClientRect().left&&(two||!n||n.scrollWidth<=n.clientWidth+1)&&b.scrollWidth<=b.clientWidth+1&&(!t||getComputedStyle(t).display==="none"||t.scrollWidth<=t.clientWidth+1),fit=()=>{for(const two of[!1,!0])for(const d of["long","mid","none"]){b.classList.toggle("two",two);b.dataset.date=d;if(ok(two))return}};fit();new ResizeObserver(()=>{if(b.clientWidth!==w){w=b.clientWidth;fit()}}).observe(b);document.fonts&&document.fonts.ready.then(fit)}</script>"""
FOOT = """<footer>
<div><h4>Главное за день — в Telegram</h4>
<p><a class="tg-btn" href="https://t.me/tennisdaily_uz" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21.5 4.2 2.9 11.4c-1.2.5-1.2 1.2-.2 1.5l4.8 1.5 1.8 5.6c.2.6.4.8.9.8.4 0 .6-.2.9-.5l2.3-2.2 4.7 3.5c.9.5 1.5.2 1.7-.8l3.1-14.6c.3-1.3-.5-1.8-1.4-1.5ZM9.6 14.1l8.9-5.6c.4-.3.8-.1.5.2l-7.6 6.9-.3 3.3-1.5-4.8Z" fill="currentColor"/></svg>Подписывайтесь</a></p></div>
<div><h4>Есть новость?</h4><p>Турнир, новый корт, итоги — пишите: <a href="https://t.me/dandesdet" rel="noopener">@dandesdet</a></p>
<p><a href="https://www.youtube.com/@dandesdet" rel="noopener">YouTube</a> · <a href="/?archive">Архив</a> · <a href="/courts/">Все корты Ташкента</a> · <a href="/sitemap/">Карта сайта</a> · © 2026 tennisdaily.uz</p></div>
</footer>"""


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
    desc = c.get("dRu") or "Теннисный корт в Ташкенте: часы работы, бронь, как добраться."
    title = f"Теннисный корт «{name}» в Ташкенте — часы, цены, бронь · Tennis Daily"
    url = f"{SITE}courts/{cid}/"
    rows = []
    tt = types_text(c, photo=bool(photos))
    if tt and tt != "корт":  # одно «Корт» ничего не добавляет
        rows.append(("Корты", tt[0].upper() + tt[1:]))
    # Закрытый корт: статус сразу под названием, строка часов его бы повторила
    closed = c.get("st") == "off"
    if hours_text(c) and not closed:
        rows.append(("Часы работы", hours_text(c)))
    prices, src = price_lines(c)
    if prices:
        rows.append(("Цена", "<br>".join(esc(x) for x in prices) + (f'<br><span class="note">{esc(src)}</span>' if src else "")))
    if c.get("access"):
        rows.append(("Условия", esc(c["access"][0])))
    am = [AMENITY_RU[k] for k in c.get("am", []) if k in AMENITY_RU]
    if am:
        rows.append(("Удобства", esc(", ".join(am)).capitalize()))
    if c.get("tel"):
        rows.append(("Телефон", f'<a href="tel:{esc(c["tel"])}">{fmt_tel(c["tel"])}</a>'))
    links = booking_links(c)
    if links:
        rows.append(("Бронь и связь", " · ".join(link_html(u, n) for u, n in links)))
    for sc in c.get("schools", []):
        ls = " · ".join(f'<a href="{esc(b["u"])}" rel="noopener">{esc(b.get("t") or ("Пост в Instagram" if b.get("k") == "post" else b["u"]))}</a>'
                        for b in sc.get("l", []))
        txt = esc(sc["n"]) + (f' — {esc(sc["d"][0])}' if sc.get("d") else "") + (f"<br>{ls}" if ls else "") + \
            (f'<br><span class="note">{esc(sc["src"][0])}</span>' if sc.get("src") else "")
        rows.append(("Школа", txt))
    tr = [t for t in TRAINERS if cid in t.get("courts", [])]
    cl = [k for k in CLUBS if cid in k.get("courts", [])]
    if cl:
        rows.append(("Клубы", " · ".join(f'<a href="/clubs/{k["id"]}/">{esc(k["n"])}</a>' for k in cl)))
    ll = c.get("ll") or []
    if len(ll) == 2:
        rows.append(("Как добраться", route_links(ll, cid)))
    dl = "".join(f"<dt>{k}</dt><dd>{v if k in ('Цена', 'Телефон', 'Бронь и связь', 'Как добраться', 'Школа', 'Тренеры', 'Клубы') else esc(v)}</dd>" for k, v in rows)
    items = gallery_items(c)
    if len(items) > 1:
        figs = "".join(f'<figure{" hidden" if i else ""}><img class="ph" src="/{src}" alt="Теннисный корт «{esc(name)}», Ташкент: {esc(lab.lower())}"'
                       f'{" loading=\"lazy\"" if i else ""}><figcaption>{esc(lab)} · {i + 1} из {len(items)}</figcaption></figure>'
                       for i, (src, lab) in enumerate(items))
        thumbs = "".join(f'<li><button type="button" aria-label="{esc(lab)}" aria-current="{str(i == 0).lower()}"><img src="/{src}" alt="" loading="lazy"></button></li>'
                         for i, (src, lab) in enumerate(items))
        pic = (f'<div class="gal">{figs}<button type="button" class="nav prev" aria-label="Предыдущее фото">‹</button>'
               f'<button type="button" class="nav next" aria-label="Следующее фото">›</button></div><ul class="thumbs">{thumbs}</ul>')
    elif items:
        # Одно фото единственного вида кортов: подпись повторила бы строку «Корты»
        one_type = len({t[0] + (t[1] or "") for t in c.get("t", [])}) <= 1
        cap = "" if one_type and items[0][1] != "Общий вид" else f"<figcaption>{esc(items[0][1])}</figcaption>"
        pic = f'<figure class="gal" style="margin:0"><img class="ph" src="/{items[0][0]}" alt="Теннисный корт «{esc(name)}», Ташкент">{cap}</figure>'
    else:
        pic = ""
    (folder / "index.html").write_text(head(title, desc, url, image) + court_jsonld(c, url, image) + f"""
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV)}
<h1>{esc(name)}</h1>
{f'<p class="closed">{esc((c.get("stRu") or "закрыто").capitalize())}</p>' if closed else ""}
<p class="lead">{esc(desc)}</p>
{pic}
<dl>{dl}</dl>
<p><a class="btn" href="/?court={cid}">Открыть на карте Tennis Daily</a></p>
{club_trainers(tr)}
{GALLERY_JS if len(items) > 1 else ""}
<p class="note">Свободное время уточняйте по телефону или в онлайн-календаре брони. Данные о корте собирает редакция Tennis Daily; если что-то изменилось, напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


def search_js():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    a = src.index("// Поиск: запрос на любом"); b = src.index("\nconst courtViewPoints", a)
    return src[a:b]


def landing_page(all_courts):
    url = f"{SITE}courts/"
    SEARCH_JS = search_js()
    title = "Теннисные корты Ташкента — где поиграть и как забронировать · Tennis Daily"
    n = len(all_courts)
    places = f"{n} {ru_plural(n, 'теннисный клуб и площадка', 'теннисных клуба и площадки', 'теннисных клубов и площадок')}"
    desc = (f"{places} Ташкента на карте: грунт и хард, залы и улица. "
            "Часы работы, цены, телефоны и ссылки на онлайн-бронь.")
    items, pts, F = [], [], []
    for c in all_courts:
        photos = photos_of(c)
        img = (f'<img class="ph" src="/{photos[0]}" alt="Теннисный корт «{esc(c.get("ru"))}», Ташкент" loading="lazy">'
               if photos else '<span class="ph none"></span>')
        meta = " · ".join(x for x in [types_text(c), hours_text(c)] if x)
        meta = meta[:1].upper() + meta[1:]
        links = booking_links(c)
        bk = " · ".join(link_html(u, n) for u, n in links)
        tel = f'<a href="tel:{esc(c["tel"])}">{fmt_tel(c["tel"])}</a>' if c.get("tel") else ""
        contact = " · ".join(x for x in [tel, bk] if x)
        items.append(f'<li data-id="{c["id"]}"><a class="card" href="/courts/{c["id"]}/">{img}<h3>{esc(c.get("ru"))}</h3></a>'
                     f'<p>{esc(c.get("dRu"))}</p>' + (f'<p class="meta">{esc(meta)}</p>' if meta else "") +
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
            pts.append({"id": c["id"], "n": c.get("ru"), "s": short, "ll": ll, "far": bool(c.get("far")),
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
            sub[k] = {"tx": types_text(one), "h": "закрыт на зиму" if k == "co" and (c.get("st") != "off" or "зим" in (c.get("stRu") or "")) else hours_text(one),
                      "ph": "/" + img if img else ""}
        F.append({"id": c["id"], "t": sorted({t[0] + (t[1] or "") for t in c.get("t", [])}), "h": c.get("h") or "",
                  "hT": c.get("hT") or {}, "off": c.get("offDays") or [], "st": c.get("st") or "", "full": c.get("full") or [],
                  "day": bool(c.get("day")), "ll": c.get("ll") or [], "sub": sub,
                  **{k: c[k] for k in ("ru", "uz", "en", "short", "dRu", "dUz", "dEn") if c.get(k)}})
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Теннисные корты Ташкента",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}courts/{c['id']}/", "name": c.get("ru")}
                              for i, c in enumerate(all_courts)]}
    folder = ROOT / "courts"
    folder.mkdir(exist_ok=True)
    # Old address /korty/ (published 19.11 for a few hours) forwards to /courts/.
    old = ROOT / "korty"
    old.mkdir(exist_ok=True)
    (old / "index.html").write_text('<!doctype html><meta charset="utf-8"><title>Теннисные корты Ташкента</title>'
        f'<link rel="canonical" href="{url}"><meta name="robots" content="noindex">'
        f'<meta http-equiv="refresh" content="0; url=/courts/"><a href="/courts/">Теннисные корты Ташкента</a>\n', encoding="utf-8")
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main>
{TOP.replace("{NAV}", NAV)}
<h1>Корты Ташкента</h1>
<p class="lead">Где поиграть в теннис в Ташкенте: {places} — часы работы, цены, телефоны и ссылки на бронь. Все корты на одной карте — на <a href="/#courts">главной Tennis Daily</a>, там же фильтр «Открыто сейчас».</p>
</div>
<div class="cmap-wrap"><div class="map" id="map"></div><button type="button" class="me-btn" id="me-btn"></button></div>
<dialog class="lb" id="lm-photo"><form method="dialog"><button aria-label="Закрыть">×</button></form><figure style="margin:0"><img alt=""><figcaption></figcaption></figure></dialog>
<p class="legend"><span><i style="background:#2F6DB5"></i>хард</span><span><i style="background:#C2683A"></i>грунт</span><span><i style="background:#285A47"></i>хард и грунт</span></p>
<div class="cfind" id="cfind">
<div class="cfind-bar" id="cfindBar"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><button type="button" class="cfind-tok" id="cfindTok" hidden></button><input type="search" id="csearch" autocomplete="off" enterkeyhint="search" aria-label="Поиск корта" aria-controls="cfilt" aria-expanded="false" placeholder="Грунт в зале, Юнусабад, открыто сейчас…"><button type="button" class="cfind-x" id="cfindX" aria-label="Очистить" hidden><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
<div class="cfilt" id="cfilt" role="group" aria-label="Фильтры кортов" hidden></div>
<p class="cempty" id="cempty" hidden>Ничего не нашлось. Попробуйте название клуба, район или покрытие.</p>
<h2>Как забронировать корт в Ташкенте</h2>
<p>Онлайн-бронь со свободным временем: <a href="https://playon.uz/korty-tashkent" rel="noopener">PlayOn</a> и <a href="https://booking.playsport.uz/ru/clubs/tennis-padel-city?sport=tennis" rel="noopener">PlaySport</a> (Пахтакор), а также боты <a href="https://t.me/tennis_plusbot" rel="noopener">@tennis_plusbot</a> и <a href="https://t.me/ace_club_courts_bot" rel="noopener">@ace_club_courts_bot</a>. В остальных клубах бронь по телефону — номера в списке ниже.</p>
<h2>Все корты</h2>
<ul class="grid">{"".join(items)}</ul>
<p><a href="/courts/cemetery/">Кладбище кортов</a>: какие корты снесли или закрыли</p>
<p class="note">Цены публикуем только с источником и датой проверки. Знаете ещё корт или видите ошибку — напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
{FOOT}
</main>
<script>
(() => {{
  const P = {json.dumps(pts, ensure_ascii=False)};
  const F = {json.dumps(F, ensure_ascii=False)};
  const STYLE = {MAP_STYLE_POI};
  // Same filters as the map on the main page.
  const TYPES = [['all','Все'],['now','Открыто сейчас'],['h','Весь хард'],['c','Весь грунт'],['hi','Хард в зале'],['hd','Хард под куполом'],
    ['ho','Хард на улице'],['hr','Хард под навесом'],['co','Грунт на улице'],['ci','Грунт в зале'],['24h','24/7']];
  const SEASON_OFF = ['co'];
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
    if (SEASON_OFF.includes(k) || c.full.includes(k) || (k[1] === 'o' && WET)) return false;
    const s = span(c.hT[k] || c.h || (c.day && c.ll.length ? sunHours(c.ll) : '')); if (!s) return false;
    return s[1] > s[0] ? now >= s[0] && now < s[1] : now >= s[0] || now < s[1];
  }};
  const openNow = c => {{
    if (c.st === 'off' || c.off.includes(new Date(Date.now() + 5 * 3600e3).getUTCDay())) return false;
    return (c.t.length ? c.t : ['']).some(k => typeOpen(c, k));
  }};
  const typeMatch = (k, f) => k === f || k[0] === f && f.length === 1;
  const match = (c, f) => f === 'all' ? true : f === 'now' ? openNow(c) : f === '24h' ? c.h === '00:00–24:00' && c.st !== 'off'
    : c.t.some(k => typeMatch(k, f));
  // A filtered card names and shows only the matching court types; with every type matching it keeps its full text and photo.
  const cardTypes = li => {{
    const c = F.find(x => x.id === li.dataset.id), meta = li.querySelector('.meta'), ph = li.querySelector('img.ph');
    if (meta && !('full' in meta.dataset)) meta.dataset.full = meta.textContent;
    if (ph && !ph.dataset.full) ph.dataset.full = ph.getAttribute('src');
    const keys = CF === 'now' ? c.t.filter(k => typeOpen(c, k)) : CF === 'all' || CF === '24h' ? c.t : c.t.filter(k => typeMatch(k, CF));
    const part = CF !== 'all' && keys.length;
    const hs = new Set(keys.map(k => c.sub[k].h));
    const sel = hs.size > 1 ? keys.map(k => [c.sub[k].tx, c.sub[k].h].filter(Boolean).join(' · ')).join('; ')
      : [keys.map(k => c.sub[k].tx).join(', '), c.sub[keys[0]]?.h].filter(Boolean).join(' · ');
    if (meta) {{ const t = part ? sel : meta.dataset.full;
      meta.textContent = t.charAt(0).toUpperCase() + t.slice(1); }}
    if (ph) ph.src = (part && keys.map(k => c.sub[k].ph).find(Boolean)) || ph.dataset.full;
  }};
  fetch('https://api.open-meteo.com/v1/forecast?latitude=41.31&longitude=69.28&current=precipitation,weather_code&hourly=precipitation,weather_code&past_hours=3&forecast_hours=1&timezone=Asia%2FTashkent')
    .then(r => r.json()).then(d => {{
      const wet = (p, w) => p > 0 || w >= 51, {{precipitation: p, weather_code: w}} = d.current || {{}}, h = d.hourly || {{}};
      WET = wet(p, w) || (h.precipitation || []).some((x, i) => wet(x, h.weather_code[i]));
      if (WET) apply();
    }}).catch(() => {{}});
  const COURTS = F;
{SEARCH_JS}
  let CF = 'all', groups = [], map = null;
  const apply = () => {{
    let shown = 0; F.forEach(c => {{ const ok = match(c, CF) && qMatch(c); shown += ok; const li = document.querySelector(`.grid li[data-id="${{c.id}}"]`); if (li) {{ li.hidden = !ok; if (ok) cardTypes(li); }}
 }}); groups.forEach(g => g.refresh()); document.getElementById('cempty').hidden = shown > 0;
    const el = document.getElementById('cfilt');
    el.innerHTML = TYPES.filter(([k]) => k !== 'all').map(([k, n]) => {{ const cnt = F.filter(c => match(c, k) && qMatch(c)).length;
      return cnt || k === CF ? `<button type="button" data-k="${{k}}" aria-pressed="${{k === CF}}">${{cfIcon(k)}}${{n}} <small>${{cnt}}</small></button>` : ''; }}).join('');
    el.querySelectorAll('button[data-k]').forEach(b => b.onclick = () => {{ setCF(b.dataset.k === CF ? 'all' : b.dataset.k); cfindOpen(false); }});
    cfindSync();
  }};
  // Big search line, same as the main page: tap opens the chips, a chosen chip sits in the line, Esc or a tap elsewhere closes.
  const CF_ICON = {{
    now: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="8"/><path d="M12 8v4l2.5 2.5"/></svg>',
    '24h': '<svg viewBox="0 0 24 24" fill="currentColor"><text x="12" y="16.5" text-anchor="middle" font-size="12" font-weight="700" font-family="Golos Text,sans-serif">24</text></svg>',
    i: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M4 11 12 5l8 6v8H4z"/></svg>',
    d: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3 18a9 9 0 0 1 18 0"/><path d="M3 18h18"/></svg>',
    o: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3.5"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/></svg>',
    r: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10 12 5l9 5M6 10v9M18 10v9"/></svg>',
    s: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="5"/></svg>'
  }};
  const cfIcon = k => k === 'now' ? `<span class="ic now">${{CF_ICON.now}}</span>` : k === '24h' ? `<span class="ic d24">${{CF_ICON['24h']}}</span>`
    : /^[hc]/.test(k) ? `<span class="ic ${{k[0]}}">${{CF_ICON[k[1]] || CF_ICON.s}}</span>` : '';
  const cfind = document.getElementById('cfind'), input = document.getElementById('csearch');
  const cfindOpen = open => {{ cfind.classList.toggle('open', open); document.getElementById('cfilt').hidden = !open; input.setAttribute('aria-expanded', open); }};
  const cfindSync = () => {{
    const tok = document.getElementById('cfindTok'), t = TYPES.find(([k]) => k === CF);
    tok.hidden = CF === 'all';
    if (CF !== 'all') {{ tok.innerHTML = `${{cfIcon(CF)}}<span class="l">${{t[1]}}</span><span class="x" aria-hidden="true">×</span>`; tok.setAttribute('aria-label', 'Снять фильтр: ' + t[1]); }}
    input.placeholder = CF !== 'all' ? '' : innerWidth < 700 ? 'Грунт в зале, Юнусабад…' : 'Грунт в зале, Юнусабад, открыто сейчас…';
    document.getElementById('cfindX').hidden = CF === 'all' && !input.value;
  }};
  const setCF = k => {{ CF = k; apply(); }};
  input.onfocus = () => cfindOpen(true);
  document.getElementById('cfindBar').onclick = e => {{ if (!e.target.closest('button')) {{ input.focus(); cfindOpen(true); }} }};
  document.getElementById('cfindTok').onclick = () => {{ setCF('all'); input.focus(); }};
  document.getElementById('cfindX').onclick = () => {{ input.value = ''; CQ = null; setCF('all'); input.focus(); }};
  input.onkeydown = e => {{
    if (e.key === 'Escape' || e.key === 'Enter') {{ cfindOpen(false); input.blur(); }}
    if (e.key === 'Backspace' && !input.value && CF !== 'all') setCF('all');
  }};
  document.addEventListener('pointerdown', e => {{ if (!cfind.contains(e.target)) cfindOpen(false); }});
  document.addEventListener('focusin', e => {{ if (!cfind.contains(e.target)) cfindOpen(false); }});
  apply();
  document.getElementById('csearch').oninput = e => {{ CQ = parseQ(e.target.value); apply(); }};
  setInterval(() => CF === 'now' && apply(), 60e3);
  // Map behaves like the one on the main page: one small dot per venue when zoomed out (mixed colour if hard + clay),
  // separate dots per court type with a short label from zoom 14, a popup with the type photo, landmark photos open large.
  const COL = {{h: '#2F6DB5', c: '#C2683A', k: '#4F7A4A', x: '#77746D'}}, DETAIL = 14;
  const SURF = {{c: 'грунт', h: 'хард', k: 'ковер'}}, KIND = {{o: 'улица', r: 'навес', i: 'зал', d: 'надувной купол'}};
  const typeLabel = (sf, k) => [SURF[sf], KIND[k]].filter(Boolean).join(' · ');
  const esc = v => String(v).replace(/[&<>"]/g, ch => ({{'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}})[ch]);
  const nCourts = n => n + ' ' + ({{one: 'корт', few: 'корта', many: 'кортов', other: 'корта'}})[new Intl.PluralRules('ru').select(n)];
  const popup = (p, types) => {{
    const pills = types.map(([sf, k]) => {{ const n = p.cnt[sf + k];
      return sf === 'x' ? '' : `<span class="tg ${{sf}}">${{typeLabel(sf, k)}}${{n ? ' · ' + nCourts(n) : ''}}</span>`; }}).join('');
    const img = types.map(t => t[2]).find(Boolean) || p.img;
    return `<div class="court-preview"><b>${{esc(p.n)}}</b>${{pills ? `<div class="court-marker-type">${{pills}}</div>` : ''}}`
      + (img ? `<img src="${{img}}" alt="${{esc(p.n)}}">` : '') + `<a class="more" href="/courts/${{p.id}}/">Подробнее о корте →</a></div>`;
  }};
  window.initMap = () => {{
    const g = google.maps;
    map = new g.Map(document.getElementById('map'), {{center: {{lat: 41.33, lng: 69.28}}, zoom: 12, gestureHandling: 'cooperative',
      disableDefaultUI: true, zoomControl: true, clickableIcons: false, styles: STYLE}});
    {SAT_JS}
    const info = new g.InfoWindow({{maxWidth: 300}}), bounds = new g.LatLngBounds();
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
          marker.setTitle(compact ? p.n : `${{p.n}} · ${{typeLabel(type[0], type[1])}}`);
          marker.setLabel(label ? {{text: p.s, className: 'court-map-label'}} : null);
        }}}};
      }});
      if (!p.far) bounds.extend({{lat: p.ll[0], lng: p.ll[1]}});
      return {{refresh: () => {{
        const ok = fc ? match(fc, CF) && qMatch(fc) : true;
        const vis = entries.filter(e => ok && (!/^[hc]/.test(CF) || CF === e.type[0] + e.type[1] || CF === e.type[0]));
        const compact = map.getZoom() < DETAIL;
        const mixed = compact && vis.length > 1 && vis.some(e => e.type[0] !== vis[0].type[0]);
        entries.forEach(e => {{
          const i = vis.indexOf(e), shown = i >= 0 && (!compact || i === 0);
          e.update(shown, compact ? 0 : (i - (vis.length - 1) / 2) * 17, !compact && i === 0, compact,
            vis.map(v => v.type), mixed ? '#285A47' : COL[e.type[0]]);
        }});
      }}}};
    }});
    const LM = {json.dumps([{"n": l["ru"], "ll": l["ll"], "img": "/" + l["img"], "z": l.get("minZoom", 0)} for l in LANDMARKS], ensure_ascii=False)};
    const lb = document.getElementById('lm-photo');
    lb.addEventListener('click', e => {{ if (e.target === lb) lb.close(); }});
    const lms = LM.map(l => {{
      const el = document.createElement('div'); el.className = 'lm';
      el.innerHTML = `<button type="button" aria-label="${{l.n}}" aria-haspopup="dialog"><img src="${{l.img}}" alt=""></button><span>${{l.n}}</span>`;
      el.querySelector('button').addEventListener('click', e => {{ e.stopPropagation();
        lb.querySelector('img').src = l.img.replace('/img/landmarks/', '/img/landmarks/full/'); lb.querySelector('img').alt = l.n;
        lb.querySelector('figcaption').textContent = l.n; lb.showModal(); }});
      const pos = new g.LatLng(...l.ll), ov = new g.OverlayView();
      ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(el);
      ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ el.style.left = pt.x + 'px'; el.style.top = pt.y + 'px'; }} }};
      ov.onRemove = () => el.remove(); ov.setMap(map);
      return [el, l.z];
    }});
    const zoomed = () => {{ const z = map.getZoom(); lms.forEach(([el, mz]) => el.hidden = z < mz);
      document.getElementById('map').classList.toggle('zoomed', z >= DETAIL); groups.forEach(gr => gr.refresh()); }};
    map.addListener('zoom_changed', zoomed);
    map.fitBounds(bounds, 40);
    zoomed(); apply(); window.meReady();
  }};
  let meMark = null, meWatch = null, meLast = null, meTimer = 0;
  const meBtn = document.getElementById('me-btn');
  const meLabel = text => {{ clearTimeout(meTimer); if (text) meBtn.textContent = text;
    else meBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21 3 3 10.6l7.6 2.8L13.4 21z"/></svg>Где я'; }};
  const meSay = (text, ms) => {{ meLabel(text); if (text && ms) meTimer = setTimeout(() => meLabel(''), ms); }};
  const placeMe = (lat, lng, pan) => {{
    if (!map) return;
    const g = google.maps;
    if (!meMark) {{
      const el = document.createElement('div'); el.className = 'me-dot'; el.style.zIndex = 1000;
      meMark = new g.OverlayView(); meMark.pos = new g.LatLng(lat, lng);
      meMark.onAdd = () => meMark.getPanes().overlayMouseTarget.append(el);
      meMark.draw = () => {{ const pt = meMark.getProjection().fromLatLngToDivPixel(meMark.pos); if (pt) {{ el.style.position = 'absolute'; el.style.left = pt.x + 'px'; el.style.top = pt.y + 'px'; }} }};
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
    if (!navigator.geolocation) {{ if (pan) meSay('Браузер не умеет определять место', 4000); return; }}
    if (!pan) return startWatch();
    if (meLast) placeMe(meLast.latitude, meLast.longitude, true);
    meSay('Ищу вас…');
    navigator.geolocation.getCurrentPosition(p => {{ meLast = p.coords; placeMe(p.coords.latitude, p.coords.longitude, true); meSay(''); startWatch(); }},
      err => meSay(err.code === 1 ? 'Разрешите доступ к местоположению в настройках браузера' : 'Не удалось определить место', 5000),
      {{enableHighAccuracy: false, timeout: 15000, maximumAge: 60000}});
  }};
  meLabel(''); meBtn.onclick = () => locateMe(true);
  window.meReady = () => navigator.permissions?.query({{name: 'geolocation'}}).then(r => {{ if (r.state === 'granted') locateMe(false); }}).catch(() => {{}});
  const sc = document.createElement('script');
  sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language=ru&callback=initMap&loading=async';
  sc.async = true; document.head.append(sc);
}})();
</script>
</body>
</html>
""", encoding="utf-8")


# Адрес Cloudflare Worker (worker/reviews.js), который пересылает отзыв редакции в Telegram.
# Пока пусто — кнопка открывает черновик сообщения в Telegram, как раньше.
REVIEW_URL = "https://delicate-cloud-ab08.danya2a01.workers.dev/"
REVIEW_JS = """(()=>{const f=document.querySelector('.rf-form');if(!f)return;const K='rev:'+f.dataset.coach,day=864e5;
const list=()=>{let u=document.querySelector('.rev');if(!u){u=document.createElement('ul');u.className='rev';f.closest('details').before(u)}return u};
const mk=(r,pend)=>{const li=document.createElement('li');li.innerHTML='<p class="meta"></p><p class="rt"></p><p class="note">На модерации: отзыв будет опубликован на сайте, как только будет проверен.</p>';
li.children[1].textContent=r.text;const m=li.children[0];if(r.ig){const a=document.createElement('a');a.href='https://www.instagram.com/'+r.ig+'/';a.rel='noopener';a.textContent=r.name;m.append(a)}else m.append(r.name||'');if(r.when)m.append(' · '+r.when);
if(+r.rating){const s=document.createElement('span');s.className='stars sm';s.style.setProperty('--v',r.rating);m.after(s)}
if(r.ph&&r.ph.length){const g=document.createElement('div');g.className='rev-ph';r.ph.forEach(u=>{const i=new Image();i.src=u;i.alt='Фото к отзыву';g.append(i)});li.querySelector('.note').before(g)}if(pend)li.className='pending';else li.querySelector('.note').remove();return li};
const show=r=>list().prepend(mk(r,1));const igh=v=>((String(v||'').trim().match(/^(?:https?:\/\/)?(?:www\.)?(?:instagram\.com\/)?@?([A-Za-z0-9._]{1,30})\/?(?:\?.*)?$/)||[])[1]||'');let mine=[];
const shrink=(file,max,q)=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>{const k=Math.min(1,max/Math.max(i.width,i.height)),c=document.createElement('canvas');
c.width=Math.round(i.width*k);c.height=Math.round(i.height*k);c.getContext('2d').drawImage(i,0,0,c.width,c.height);URL.revokeObjectURL(i.src);ok(c.toDataURL('image/jpeg',q))};i.onerror=no;i.src=URL.createObjectURL(file)});
const sb=f.querySelector('button[type=submit]'),chk=()=>{sb.disabled=!(f.name.value.trim()&&f.text.value.trim().length>=10)};f.addEventListener('input',chk);chk();const fi=f.querySelector('input[type=file]'),pv=f.querySelector('.rf-ph');let files=[];
const hint=f.querySelector('.rf-add span');
fi.addEventListener('change',()=>{files=[...fi.files].slice(0,3);hint.textContent=fi.files.length>3?'Взяли первые три':'До трёх';pv.replaceChildren(...files.map(x=>{const i=new Image();i.src=URL.createObjectURL(x);i.alt='';return i}));pv.hidden=!files.length});
const rt=f.querySelector('.rate'),st=rt.querySelector('.stars'),rg=rt.querySelector('input'),out=f.querySelector('.rf-val');
const paint=v=>{st.style.setProperty('--v',v);out.textContent=+v?String(v/2).replace('.',',')+' из 5':''};
const at=e=>Math.max(1,Math.min(10,Math.ceil((e.clientX-st.getBoundingClientRect().left)/st.offsetWidth*10)));
rg.addEventListener('input',()=>paint(rg.value));st.addEventListener('pointermove',e=>{if(e.pointerType==='mouse')paint(at(e))});
st.addEventListener('pointerleave',()=>paint(rg.value));st.addEventListener('click',e=>{rg.value=at(e);paint(rg.value)});
fetch('/reviews.json?'+Date.now(),{cache:'no-store'}).then(x=>x.ok?x.json():[]).catch(()=>[]).then(all=>{
const nt=t=>t.replace(/\s+/g,' ').trim(),have=new Set([...document.querySelectorAll('.rev li>.rt')].map(p=>nt(p.textContent)));
all.filter(r=>r.coach===f.dataset.coach&&!have.has(nt(r.t))).forEach(r=>{list().append(mk({text:r.t,name:r.n,ig:r.ig,when:r.w,rating:r.r,ph:(r.ph||[]).map(p=>'/'+p)},0));have.add(nt(r.t))});
mine=JSON.parse(localStorage.getItem(K)||'[]').filter(r=>!have.has(nt(r.text))&&Date.now()-r.at<30*day);
localStorage.setItem(K,JSON.stringify(mine));mine.forEach(show);heads(have.size||mine.length);mode()});
const dt=f.closest('details'),sm=dt.querySelector('summary'),D='revd:'+f.dataset.coach,EDIT=15*6e4;let tm;
const heads=n=>{const h=document.querySelector('.rev-h');if(h&&n){h.textContent='Отзывы';document.querySelector('.rev-ask')?.remove()}};
const mode=()=>{const me=JSON.parse(localStorage.getItem(D)||'null');clearTimeout(tm);if(!me)return;const left=me.at+EDIT-Date.now();
if(left<=0||!mine.some(r=>r.id===me.id)){dt.open=false;dt.hidden=true;return}sm.textContent='Отредактировать отзыв';tm=setTimeout(mode,left)};
dt.addEventListener('toggle',()=>{const me=JSON.parse(localStorage.getItem(D)||'null'),x=me&&mine.find(r=>r.id===me.id);if(!dt.open||!x)return;
f.name.value=x.name;f.ig.value=x.ig||'';f.when.value=x.when;f.rating.value=x.rating||0;paint(f.rating.value);f.text.value=x.text;chk();hint.textContent=x.ph&&x.ph.length?'Прежние фото останутся, если не выбрать новые':'До трёх'});
f.closest('details').addEventListener('toggle',e=>{if(e.target.open)f.querySelector('input,textarea').focus()});
f.addEventListener('submit',async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(f)),b=f.querySelector('button'),err=f.querySelector('.rf-err');delete d.photos;
d.coach=f.dataset.coach;d.coachName=f.dataset.name;b.disabled=true;err.hidden=true;const me=JSON.parse(localStorage.getItem(D)||'null');if(me)d.edit=me.id;
try{d.photos=await Promise.all(files.map(x=>shrink(x,1600,.82)));const th=await Promise.all(files.map(x=>shrink(x,320,.7)));
const r=await fetch(f.action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
if(r.status===409){err.textContent='Отзыв уже проверен редакцией, изменить его нельзя.';localStorage.setItem(D,JSON.stringify({...me,at:0}));mine=mine.filter(q=>q.id!==me.id);localStorage.setItem(K,JSON.stringify(mine));err.hidden=false;chk();return}if(!r.ok)throw 0;const id=(await r.json()).id;
const prev=me&&mine.find(q=>q.id===me.id);const x={id,name:d.name.trim(),ig:igh(d.ig),when:d.when.trim(),rating:d.rating||'',text:d.text.trim(),ph:th.length?th:(prev?prev.ph:[]),at:prev?prev.at:Date.now()};
if(prev){mine=mine.filter(q=>q!==prev);document.querySelector('.rev li.pending')?.remove()}else localStorage.setItem(D,JSON.stringify({id,at:x.at}));mine.push(x);try{localStorage.setItem(K,JSON.stringify(mine))}catch{x.ph=[];localStorage.setItem(K,JSON.stringify(mine))}
show(x);heads(1);f.reset();paint(0);files=[];hint.textContent='До трёх';pv.replaceChildren();pv.hidden=true;f.closest('details').open=false;mode();list().scrollIntoView({behavior:'smooth',block:'nearest'})}catch{err.hidden=false}chk()})})();"""


def stars_html(v):
    """Оценка из 10 = звёзды с половинками: 9 — четыре с половиной звезды."""
    if not v:
        return ""
    s = f"{v / 2:g}".replace(".", ",")
    return f'<span class="stars sm" style="--v:{v}" role="img" aria-label="Оценка {s} из 5"></span>'


def rev_photos(ph):
    """До трёх фото к отзыву: img/reviews/<файл>."""
    return f'<div class="rev-ph">{"".join(f"<a href=\"/{esc(p)}\"><img src=\"/{esc(p)}\" alt=\"Фото к отзыву\" loading=\"lazy\"></a>" for p in ph)}</div>' if ph else ""


# Одобренные отзывы: Worker дописывает их в reviews.json по кнопке «Опубликовать» в Telegram.
REVIEWS = json.loads((ROOT / "reviews.json").read_text(encoding="utf-8")) if (ROOT / "reviews.json").exists() else []


# Фото к отзывам (опубликованным, на модерации и в форме) открываются крупно в том же окне, что и фото ориентиров на картах.
REV_LB = ('<dialog class="lb" id="rev-photo"><form method="dialog"><button aria-label="Закрыть">×</button></form><img alt="Фото к отзыву"></dialog>'
          "<script>{const lb=document.getElementById('rev-photo'),im=lb.querySelector('img');"
          "lb.addEventListener('click',e=>{if(e.target===lb||e.target===im)lb.close()});"
          "document.addEventListener('click',e=>{const i=e.target.closest('.rev-ph img');if(!i)return;e.preventDefault();"
          "im.src=i.closest('a')?.href||i.src;lb.showModal()})}</script>")


def rev_who(r):
    """Reviewer name, linked to their Instagram when they gave it, then when they trained."""
    n = esc(r.get("n") or "")
    if r.get("ig"):
        n = f'<a href="https://www.instagram.com/{esc(r["ig"])}/" rel="noopener">{n}</a>'
    return " · ".join(x for x in (n, esc(r.get("w") or "")) if x)


def reviews_html(t):
    """Reviews block: approved reviews (COACHES[].reviews and reviews.json); the form sends a new one to the editors via REVIEW_URL."""
    name = t["n"][0]
    revs = t.get("reviews", []) + [r for r in REVIEWS if r.get("coach") == t["id"]]
    items = "".join(f'<li><p class="meta">{rev_who(r)}</p>{stars_html(r.get("r"))}<p class="rt">{esc(r["t"])}</p>{rev_photos(r.get("ph"))}</li>' for r in revs)
    body = f'<h2>Отзывы</h2><ul class="rev">{items}</ul>' if items else '<h2 class="rev-h">Занимались у тренера?</h2><p class="rev-ask">Расскажите, как прошло.</p>'
    body += REV_LB
    if not REVIEW_URL:
        draft = quote(f"Отзыв о тренере: {name}\nМоё имя:\nКогда занимались:\nОценка от 1 до 5:\nОтзыв:")
        return (f'{body}<p><a class="btn" href="https://t.me/dandesdet?text={draft}" rel="noopener">Оставить отзыв</a></p>'
                '<p class="note">В Telegram откроется черновик. Нажмите «Отправить». Отзыв появится здесь после проверки редакцией.</p>')
    return (f'{body}<details class="rf"><summary class="btn">Оставить отзыв</summary>'
            f'<form class="rf-form" action="{esc(REVIEW_URL)}" method="post" data-coach="{esc(t["id"])}" data-name="{esc(name)}">'
            '<label>Ваше имя<input name="name" required maxlength="80" autocomplete="name"></label>'
            '<label>Instagram, по желанию<input name="ig" maxlength="80" placeholder="@username" autocomplete="off" autocapitalize="off" spellcheck="false"></label>'
            '<label>Когда занимались<input name="when" maxlength="80" placeholder="Например, осенью 2026"></label>'
            '<div class="rf-rate"><span>Оценка</span><span class="rate"><span class="stars"></span>'
            '<input type="range" name="rating" min="0" max="10" step="1" value="0" aria-label="Оценка, звёзды от половины до пяти"></span>'
            '<span class="rf-val"></span></div>'
            '<label>Отзыв<textarea name="text" required minlength="10" maxlength="2000" rows="5"></textarea></label>'
            '<div class="rf-add"><label class="rf-btn"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>Добавить фото<input type="file" name="photos" accept="image/*" multiple></label><span>До трёх</span></div><div class="rev-ph rf-ph" hidden></div>'
            '<input class="hp" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">'
            '<p><button class="btn" type="submit">Отправить</button></p>'
            '<p class="note rf-err" hidden>Не получилось отправить. Попробуйте ещё раз чуть позже.</p>'
            '<p class="note">Отзыв появится на сайте после проверки редакцией.</p></form></details>'
            f'<script>{REVIEW_JS}</script>')


LANG_RU = {"ru": "русский", "uz": "узбекский", "en": "английский"}
KIND_RU = {"women": "для женщин", "men": "для мужчин", "kids": "для детей", "adults": "для взрослых", "group": "группы", "private": "индивидуально", "sparring": "спарринг"}


def coach_media_url(path):
    """Version replaced videos and posters so browser caches cannot keep the old edit."""
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
    return "/" + esc(path) + "?v=" + digest


def trainer_page(t, by_id):
    """Static trainer page /trainers/<id>/ (RU), the trainer's own address."""
    tid = t["id"]
    folder = ROOT / "trainers" / tid
    folder.mkdir(parents=True, exist_ok=True)
    name, desc = t["n"][0], plain(t["d"][0])
    image = ""
    portrait = ""
    if t.get("photo") and (ROOT / t["photo"]).is_file():
        with Image.open(ROOT / t["photo"]) as im:
            ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (1200, 630), centering=(0.5, 0 if t.get("photo_top") else 0.3)).save(folder / "preview.jpg", quality=82)
        image = f"{SITE}trainers/{tid}/preview.jpg"
    url = f"{SITE}trainers/{tid}/"
    city, city_n, back, back_t = t.get("city") or ("Ташкенте", "Ташкент", "/trainers/", "Все тренеры")
    if image:
        styles = (["max-width:412px"] if t.get("small_photo") else []) + (["object-position:center top"] if t.get("photo_top") else [])
        small = ' style="' + ";".join(styles) + '"' if styles else ""
        portrait = f'<img class="ph" src="/{t["photo"]}" alt="{esc(name)}, тренер по теннису, {city_n}"{small}>'

    videos = ""
    if t.get("videos"):
        cards = "".join(f'<figure><a class="coach-video-open" href="{coach_media_url(v["src"])}" data-poster="{coach_media_url(v["poster"])}" aria-label="Смотреть видео: {esc(v["label"])}"><img src="{coach_media_url(v["poster"])}" alt="" width="140" height="249" loading="lazy"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 3v18l15-9z"/></svg></a></figure>' for v in t["videos"])
        videos = ('<section aria-label="Видео занятий"><div class="coach-videos">' + cards + '</div></section>'
                  '<dialog class="lb coach-player" aria-label="Видео занятия"><div class="coach-video-toolbar"><output class="coach-video-count" aria-live="polite" hidden></output><button type="button" class="coach-video-close" aria-label="Закрыть видео" autofocus><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div><div class="coach-video-stage"><button type="button" class="coach-video-nav coach-video-prev" aria-label="Предыдущее видео" hidden>‹</button><button type="button" class="coach-video-nav coach-video-next" aria-label="Следующее видео" hidden>›</button><video controls playsinline preload="none"></video></div></dialog>'
                  '''<script>(()=>{const box=document.querySelector('.coach-videos'),d=document.querySelector('.coach-player'),v=d.querySelector('video'),links=[...box.querySelectorAll('.coach-video-open')],prev=d.querySelector('.coach-video-prev'),next=d.querySelector('.coach-video-next'),count=d.querySelector('.coach-video-count');let index=0;
const show=i=>{index=(i+links.length)%links.length;const a=links[index];v.pause();v.poster=a.dataset.poster;v.src=a.href;v.setAttribute('aria-label',a.getAttribute('aria-label'));count.textContent=`${index+1} / ${links.length}`;prev.hidden=next.hidden=true;count.hidden=links.length<2;if(!d.open){v.muted=false;v.volume=1;d.showModal()}v.load();v.play().catch(()=>{})};
box.addEventListener('click',e=>{const a=e.target.closest('.coach-video-open');if(!a||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();show(links.indexOf(a))});
prev.addEventListener('click',()=>show(index-1));next.addEventListener('click',()=>show(index+1));
d.addEventListener('keydown',e=>{if(!d.open||links.length<2||e.altKey||e.metaKey||e.ctrlKey||e.target.closest('input,textarea,select'))return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();show(index+(e.key==='ArrowLeft'?-1:1))}});
d.querySelector('.coach-video-close').addEventListener('click',()=>d.close());d.addEventListener('click',e=>{if(e.target===d)d.close()});
d.addEventListener('close',()=>{v.pause();v.removeAttribute('src');v.load()});})();</script>''')

    title = f"{name} — тренер по теннису в {city} · Tennis Daily"
    rows = []
    club = next((k for k in CLUBS if k["id"] == t.get("club")), None)
    # A court named like the club (TENS.Club) would repeat the «Клуб» row; the club page links to it.
    courts = [by_id[i] for i in t.get("courts", []) if i in by_id and not (club and by_id[i].get("ru") == club["n"])]
    if courts:
        rows.append(("Корты", " · ".join(f'<a href="/courts/{c["id"]}/">{esc(c.get("ru"))}</a>' for c in courts)))
    if club:
        rows.append(("Клуб", f'<a href="/clubs/{club["id"]}/">{esc(club["n"])}</a>'))
    if t.get("lang"):
        rows.append(("Языки" if len(t["lang"]) > 1 else "Язык", ", ".join(LANG_RU[x] for x in t["lang"]).capitalize()))
    who = t.get("for", [])
    if "women" in who and "men" in who:  # both: «для взрослых», not two separate words
        who = [x for x in who if x not in ("women", "men")] + ["adults"]
    kinds = [KIND_RU[x] for x in who + t.get("fmt", [])]
    if kinds:
        rows.append(("Занятия", ", ".join(kinds).capitalize()))
    if t.get("free"):
        rows.append(("Свободное время", esc(t["free"])))
    tels = t.get("tel") or []
    if tels:
        rows.append(("Телефон", " · ".join(f'<a href="tel:{esc(x)}">{fmt_tel(x)}</a>' for x in tels)))
    links = [(u, ("Telegram " if k == "tg" else "") + n) for u, k, n in t.get("links", [])]
    if links:
        rows.append(("Связь", " · ".join(link_html(u, n) for u, n in links)))
    if t.get("src"):
        rows.append(("Источник", esc(t["src"])))
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    ld = {"@context": "https://schema.org", "@type": "Person", "name": name, "jobTitle": "Тренер по теннису",
          "description": desc, "url": url, "image": image or None, "telephone": (t.get("tel") or [None])[0],
          "sameAs": [u for u, _, _ in t.get("links", [])]}
    (folder / "index.html").write_text(head(title, desc, url, image) +
        '<script type="application/ld+json">' + json.dumps({k: v for k, v in ld.items() if v}, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV_T)}
<h1>{esc(name)}</h1>
{portrait}
<dl>{dl}</dl>
<p class="lead">{rich(t["d"][0])}</p>
{videos}
{reviews_html(t)}
<p><a href="{back}">{back_t}</a></p>
<p class="note">Данные о тренерах собирает редакция Tennis Daily; если что-то изменилось, напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


# Каталоги показывают только главное — первую фразу описания; детали на странице тренера или клуба.
# Где первая фраза слабая, задаём свою; пустая строка — описания в каталоге нет.
CATALOG_SHORT = {
    "timur-salikhov": "КМС, 8 лет тренерского опыта. Дети и взрослые любого уровня.",
    "zaynab-djalilova": "Дети и взрослые: индивидуально и в группах.",
    "djanibek-orazaliev": "Чемпион Узбекистана, готовит юниоров к профессиональной карьере.",
    "alexander-beglaryan": "Дети и взрослые: с нуля до подготовки к соревнованиям.",
    "abbos-sadykov": "Призёр республиканских и международных юниорских турниров, работает с игроками любого уровня.",
    "sardor-madrakhimov": "Учит с нуля до уверенной игры, больше 7 лет опыта.",
    "crown": "Тренирует Олег Ким, занятия на нескольких площадках города.",
    "kamila-erkhodzhaeva": "Сертифицированный тренер, в теннисе с 7 лет.",
    "smart-tennis": "Школа для юниоров и взрослых любителей, первое занятие бесплатно.",
    "saida-urinbaeva": "Тренирует детей с 5 лет и женщин. Стаж 14 лет, высшая тренерская категория.",
}


def catalog_text(i, d):
    t = CATALOG_SHORT[i] if i in CATALOG_SHORT else re.split(r"(?<=[.!?])\s+(?=[А-ЯЁA-Z«])", plain(d))[0]
    return f"<p>{esc(t)}</p>" if t else ""


def coach_thumb(t):
    if not t.get("photo") or not (ROOT / t["photo"]).is_file():
        return ""
    if not t.get("photo_zoom"):
        style = ' style="object-position:center top"' if t.get("photo_top") else ""
        return f'<img class="ph" src="/{esc(t["photo"])}" alt="{esc(t["n"][0])}" loading="lazy"{style}>'
    position = "top" if t.get("photo_top") else "50%"
    zoom = float(t.get("photo_zoom", 1))
    return f'<span class="ph coach-thumb"><img src="/{esc(t["photo"])}" alt="{esc(t["n"][0])}" loading="lazy" style="object-position:center {position};transform:scale({zoom})"></span>'


def trainers_landing(trainers, by_id):
    url = f"{SITE}trainers/"
    title = "Тренеры по теннису в Ташкенте · Tennis Daily"
    desc = "Тренеры по теннису в Ташкенте: на каких кортах занимаются и как записаться."
    items = []
    for t in trainers:
        courts = ", ".join(f'<a href="/courts/{i}/">{esc(by_id[i].get("ru"))}</a>' for i in t.get("courts", []) if i in by_id)
        portrait = coach_thumb(t)
        items.append(f'<li><a class="card" href="/trainers/{t["id"]}/">{portrait}'
                     f'<h3>{esc(t["n"][0])}</h3></a>{catalog_text(t["id"], t["d"][0])}' + (f'<p class="meta">{courts}</p>' if courts else "") + "</li>")
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Тренеры по теннису в Ташкенте",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}trainers/{t['id']}/", "name": t["n"][0]}
                              for i, t in enumerate(trainers)]}
    folder = ROOT / "trainers"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main>
{TOP.replace("{NAV}", NAV_T)}
<h1>{esc("Тренеры в Ташкенте")}</h1>
<p class="lead">На каких кортах занимаются и как записаться.</p>
<ul class="grid">{"".join(items)}</ul>
{'<p><a href="/trainers/fergana/">Тренеры в Фергане</a></p>' if FERGANA else ''}
<p class="note">Вы тренер? Напишите <a href="https://t.me/dandesdet">@dandesdet</a> — добавим вас.</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


NAV_T = NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace('<a href="/trainers/">', '<a aria-current="page" href="/trainers/">')
NAV_C = NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace('<a href="/clubs/">', '<a aria-current="page" href="/clubs/">')
CLUB_LINK = {"tg": "Telegram", "bot": "Бот", "playsport": "Бронь на PlaySport"}


def club_logo(k, cls="club-logo"):
    return f'<div class="{cls}" style="background:{esc(k["bg"])}"><img src="/{k["logo"]}" alt="{esc(k["n"])}" loading="lazy"></div>'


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
    title = f"{name} — теннисный клуб в Ташкенте · Tennis Daily"
    rows = []
    courts = [by_id[i] for i in k.get("courts", []) if i in by_id]
    if courts:
        rows.append(("Корты", " · ".join(f'<a href="/courts/{c["id"]}/">{esc(c.get("ru"))}</a>' for c in courts)))
    tr = club_coaches(k)
    if k.get("tel"):
        rows.append(("Телефон", f'<a href="tel:{esc(k["tel"])}">{fmt_tel(k["tel"])}</a>'))
    links = [(u, n if kind == "ig" else " ".join(x for x in (CLUB_LINK.get(kind, ""), n) if x)) for u, kind, n in k.get("links", [])]
    if links:
        rows.append(("Связь", " · ".join(link_html(u, n) for u, n in links)))
    places = club_places(k, courts)
    if places:
        rows.append(("Как добраться", "<br>".join((f"{esc(n)}: " if len(places) > 1 else "") + route_links(ll, bot) for n, ll, bot in places)))
    dl = "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in rows)
    ld = {"@context": "https://schema.org", "@type": "SportsClub", "name": name, "description": desc, "url": url,
          "sport": "Tennis", "image": image or None, "telephone": k.get("tel"),
          "address": {"@type": "PostalAddress", "addressLocality": "Ташкент", "addressCountry": "UZ"},
          "sameAs": [u for u, _, _ in k.get("links", [])]}
    on_map = any(len(c.get("ll") or []) == 2 for c in courts) or bool(k.get("pts"))
    (folder / "index.html").write_text(head(title, desc, url, image) +
        '<script type="application/ld+json">' + json.dumps({a: b for a, b in ld.items() if b}, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV_C)}
<h1>{esc(name)}</h1>
{club_logo(k)}
<dl>{dl}</dl>
<p class="lead">{esc(desc)}</p>
{club_map(k, courts) if on_map else ""}
{club_trainers(tr)}
<p><a href="/clubs/">Все клубы</a></p>
<p class="note">Данные о клубах собирает редакция Tennis Daily; если что-то изменилось, напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
{FOOT}
</main>
</body>
</html>
""", encoding="utf-8")


def route_links(ll, bot):
    """«Как добраться»: route in Yandex Maps and the location sent by the Telegram bot (same as on court pages)."""
    return (f'<a href="https://yandex.uz/maps/?rtext=~{ll[0]},{ll[1]}&rtt=auto" rel="noopener">Яндекс Карты</a>'
            f' · <a href="https://t.me/tennisdaily_uz_bot?start=court_{bot}_ru" rel="noopener">Локация в Telegram</a>')


def club_places(k, courts):
    """Places of a club on the map: its courts and its own points (pts); the bot knows points as club-<id>-<n> from courts.json."""
    return ([(c.get("ru"), c["ll"], c["id"]) for c in courts if len(c.get("ll") or []) == 2]
            + [(p["n"][0], p["ll"], f'club-{k["id"]}-{i + 1}') for i, p in enumerate(k.get("pts", []))])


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
        + f'<h3>{esc(t["n"][0])}</h3></a><p>{esc(plain(t["d"][0]))}</p></li>' for t in tr)
    return f'<h2 class="club-coaches">Тренеры</h2>\n<ul class="grid">{items}</ul>'


def club_map(k, courts):
    """Map of the club's courts on its own page: club-logo pins, each opens the court page."""
    pts = [{"id": c["id"], "n": c.get("ru"), "ll": c["ll"]} for c in courts if len(c.get("ll") or []) == 2]
    pts += [{"id": "", "n": p["n"][0], "ll": p["ll"]} for p in k.get("pts", [])]
    return f"""<div class="map club-map" id="map" role="img" aria-label="Корты клуба на карте"></div>
<style>.club-map{{height:360px;margin:24px 0}}.club-pin{{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border:2px solid #fff;border-radius:50%;overflow:hidden;box-shadow:0 1px 4px #0005;background:{k["bg"]};transition:transform .15s}}.club-pin:hover,.club-pin:focus-visible{{transform:scale(1.15)}}.club-pin img{{display:block;width:100%;height:100%;object-fit:cover;transform:scale(1.45)}}</style>
<script>
window.initMap = () => {{
  const g = google.maps, P = {json.dumps(pts, ensure_ascii=False)};
  const map = new g.Map(document.getElementById('map'), {{center: {{lat: P[0].ll[0], lng: P[0].ll[1]}}, zoom: 14, gestureHandling: 'cooperative',
    disableDefaultUI: true, zoomControl: true, clickableIcons: false, styles: {MAP_STYLE_POI}}});
  {SAT_JS}
  P.forEach(p => {{
    const a = document.createElement('a'); a.className = 'club-pin'; if (p.id) a.href = '/courts/' + p.id + '/'; a.title = p.n; a.setAttribute('aria-label', p.n);
    a.innerHTML = '<img src="/{k["logo"]}" alt="">';
    const pos = new g.LatLng(...p.ll), ov = new g.OverlayView();
    ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(a);
    ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ a.style.left = pt.x + 'px'; a.style.top = pt.y + 'px'; }} }};
    ov.onRemove = () => a.remove(); ov.setMap(map);
  }});
  if (P.length > 1) {{ const b = new g.LatLngBounds(); P.forEach(p => b.extend({{lat: p.ll[0], lng: p.ll[1]}})); map.fitBounds(b, 48); }}
}};
const sc = document.createElement('script');
sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language=ru&callback=initMap&loading=async'; sc.async = true; document.head.append(sc);
</script>"""


def clubs_landing(by_id):
    url = f"{SITE}clubs/"
    title = "Теннисные клубы Ташкента · Tennis Daily"
    desc = "Теннисные клубы и школы Ташкента: на каких кортах тренируют и как записаться."
    items = []
    for k in CLUBS:
        courts = ", ".join(f'<a href="/courts/{i}/">{esc(by_id[i].get("ru"))}</a>' for i in k.get("courts", []) if i in by_id)
        items.append(f'<li><a class="card" href="/clubs/{k["id"]}/">{club_logo(k)}<h3>{esc(k["n"])}</h3></a>{catalog_text(k["id"], k["d"][0])}'
                     + (f'<p class="meta">{courts}</p>' if courts else "") + "</li>")
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Теннисные клубы Ташкента",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}clubs/{k['id']}/", "name": k["n"]}
                              for i, k in enumerate(CLUBS)]}
    folder = ROOT / "clubs"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main>
{TOP.replace("{NAV}", NAV_C)}
<h1>Клубы Ташкента</h1>
<p class="lead">На каких кортах тренируют и как записаться.</p>
<ul class="grid">{"".join(items)}</ul>
<p class="note">Ваш клуб? Напишите <a href="https://t.me/dandesdet">@dandesdet</a> — добавим.</p>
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
AMENITY_RU = {k: v[0] for k, v in json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[html.index("const AMENITY = ") + len("const AMENITY = "):html.index("};", html.index("const AMENITY = ")) + 1] + "))"],
                                                             capture_output=True, text=True, check=True).stdout).items()}
_cs = html.index("const COACHES = [")
TRAINERS = json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[_cs + len("const COACHES = "):html.index("\n];", _cs) + 2] + "))"],
                                     capture_output=True, text=True, check=True).stdout)


def write_sitemap(court_ids):
    urls = [SITE, f"{SITE}courts/"] + [f"{SITE}courts/{i}/" for i in court_ids] + \
        [f"{SITE}trainers/"] + [f"{SITE}trainers/{t['id']}/" for t in TRAINERS] + \
        [f"{SITE}clubs/"] + [f"{SITE}clubs/{k['id']}/" for k in CLUBS] + [f"{SITE}stringing/"] + [f"{SITE}trainers/fergana/"] * bool(FERGANA) + [f"{SITE}courts/cemetery/", f"{SITE}sitemap/"] + [f"{SITE}trainers/{t['id']}/" for t in FERGANA] + T_URLS
    body = "".join(f"<url><loc>{u}</loc></url>\n" for u in urls)
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + body + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")


MONTHS_RU = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]


def site_posts():
    """Posts with a share page post/<id>/: title from that page, date from the card's data-d in index.html."""
    dates = dict(re.findall(r'<article\b[^>]*\bid="(post-[a-z0-9-]+)"[^>]*\bdata-d="(\d{4}-\d\d-\d\d)"', html))
    out = []
    for page in (ROOT / "post").glob("post-*/index.html"):
        m = re.search(r"<h1>(.*?)</h1>", page.read_text(encoding="utf-8"), re.S)
        pid = page.parent.name
        if m and pid in dates:
            out.append((dates[pid], pid, re.sub(r"<[^>]+>", "", m.group(1)).strip()))
    return sorted(out, reverse=True)


def sitemap_page(by_id):
    """HTML site map /sitemap/: every page of the site on one page, for people and search engines."""
    url = f"{SITE}sitemap/"
    title = "Карта сайта · Tennis Daily"
    desc = "Все страницы Tennis Daily: разделы, теннисные корты, клубы, тренеры и публикации."
    link = lambda href, text: f'<li><a href="{href}">{esc(text)}</a></li>'
    groups = [
        ("Разделы", [("/", "Главная"), ("/?archive", "Архив публикаций"), ("/stringing/", "Где натянуть струны"), ("/courts/cemetery/", "Кладбище кортов")]),
        ("Корты", [("/courts/", "Все корты Ташкента")] + [(f"/courts/{c['id']}/", c.get("ru") or c["id"]) for c in sorted(by_id.values(), key=lambda c: c.get("ru", ""))]),
        ("Клубы", [("/clubs/", "Все клубы")] + [(f"/clubs/{k['id']}/", k["n"]) for k in CLUBS]),
        ("Турниры", T_SM),
        ("Тренеры", [("/trainers/", "Все тренеры")] + [(f"/trainers/{t['id']}/", t["n"][0]) for t in TRAINERS] + [("/trainers/fergana/", "Тренеры в Фергане")] * bool(FERGANA) + [(f"/trainers/{t['id']}/", t["n"]) for t in FERGANA]),
    ]
    blocks = "".join(f'<section class="sm"><h2>{h}</h2><ul>{"".join(link(u, t) for u, t in items)}</ul></section>' for h, items in groups)
    posts = "".join(f'<li><a href="/post/{pid}/">{esc(t)}</a> <span class="meta">{int(d[8:])} {MONTHS_RU[int(d[5:7]) - 1]} {d[:4]}</span></li>'
                    for d, pid, t in site_posts())
    folder = ROOT / "sitemap"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") + f"""
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"'))}
<h1>Карта сайта</h1>
{blocks}
<section class="sm"><h2>Публикации</h2><ul class="sm-posts">{posts}</ul></section>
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
    cards = [f'<li><a class="card" href="/trainers/{t["id"]}/"><img class="ph" src="/{t["photo"]}" alt="{esc(t["n"])}, тренер по теннису, Фергана" loading="lazy">'
             f'<h3>{esc(t["n"])}</h3></a>{catalog_text(t["id"], t["d"])}</li>' for t in FERGANA]
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Тренеры по теннису в Фергане", "url": url,
          "itemListElement": [{"@type": "ListItem", "position": i, "item": {"@type": "Person", "name": t["n"], "jobTitle": "Тренер по теннису",
                               "telephone": (t.get("tel") or [None])[0], "sameAs": [u for u, _ in t.get("links", [])]}}
                              for i, t in enumerate(FERGANA, 1)]}
    folder = ROOT / "trainers" / "fergana"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" + f"""
</head>
<body>
<main>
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
        {"id": "uchtepa", "n": "Корты у хокимията Учтепинского района", "meta": "Снесены в 2014 году · 3 корта",
         "where": "Улица Фозилтепа, 21.",
         "d": "Три грунтовых корта снесли весной 2014 года под медицинский центр. Сейчас на их месте беседки с фонтанами.",
         "ph": [("img/cemetery/uchtepa-2013.webp", "Апрель 2013 · Google Earth"), ("img/cemetery/uchtepa-2025.webp", "Сентябрь 2025 · Esri")]},
        {"id": "aviasozlar", "n": "Авиасозлар (стадион Лисунова)", "meta": "Снесён в 2024 году · 7 кортов",
         "where": "Яшнабадский район, напротив Дворца авиастроителей.",
         "d": "Пять открытых и два крытых корта. В мае 2023 года комплекс продали почти за 31 млрд сумов. В сентябре против сноса выступили Федерация тенниса, теннисистка Ирода Туляганова и жители района, но в январе 2024 года площадку обнесли забором под снос.",
         "src": [("https://www.gazeta.uz/ru/2023/09/15/tennis/", "Gazeta.uz, 15 сентября 2023"), ("https://t.me/tennisaddicts/4021", "Tennis addicts, 2 января 2024")],
         "ph": [("img/cemetery/aviasozlar-2023.webp", "До сноса · из статьи Gazeta.uz"), ("img/cemetery/aviasozlar-2025.webp", "Сентябрь 2025: стройка на месте кортов · Esri")]},
        {"id": "matonat", "n": "Матонат (Буревестник)", "meta": "Снесены в 2026 году · 4 корта",
         "where": "Юнусабад, массив Киёт, 88.",
         "d": "Корты с первого по четвёртый снесли под реконструкцию. Остались четыре грунта на улице и два корта в зале.",
         "ph": [("img/cemetery/matonat-courts-1-4.webp", "Корты 1–4 отмечены крестами · Google Maps")],
         "src": [("https://t.me/tashkent_masters_league/4910", "Tashkent Masters League, 3 февраля 2026")]},
        {"id": "jar", "n": "JAR (Жар)", "meta": "Снесён в 2026 году · 1 корт",
         "where": "Проспект Беруни, 3, рядом с Чорсу.",
         "d": "Снесли летний корт на улице, остался крытый зал."},
    ]),
    ("Снесены в регионах", [
        {"id": "jizzakh", "n": "Джизак", "meta": "Снесены до 2023 года · 2 стадиона",
         "d": "",
         "src": [("https://aktualno.uz/ru/a/10576-federaciya-tennisa-v-taskente-snesli-okolo-20-tennisnyx-ploshhadok-na-oceredi-stadion-aviasozlar", "обращение Федерации тенниса, сентябрь 2023")]},
        {"id": "termez", "n": "Термез", "meta": "Снесён до 2023 года · 1 стадион",
         "d": "Стадион международного уровня: на нём проходили международные турниры.",
         "src": [("https://aktualno.uz/ru/a/10576-federaciya-tennisa-v-taskente-snesli-okolo-20-tennisnyx-ploshhadok-na-oceredi-stadion-aviasozlar", "обращение Федерации тенниса, сентябрь 2023")]},
    ]),
    ("Не работают", [
        {"id": "krasnitsky", "n": "Стадион им. Красницкого (Водник)", "href": "/courts/krasnitsky/",
         "where": "Бектемир.", "d": "",
         "ph": [("img/courts/krasnitsky.webp", "Снимок со спутника · Google")]},
    ]),
]


def cemetery_page():
    """Static page /courts/cemetery/ (RU): demolished and closed courts."""
    url = f"{SITE}courts/cemetery/"
    title = "Снесённые и закрытые теннисные корты Узбекистана · Tennis Daily"
    desc = "Кладбище кортов: какие теннисные корты в Ташкенте и регионах снесли или закрыли и когда."
    secs = []
    for h, items in CEMETERY:
        cards = []
        for x in items:
            name = f'<a href="{x["href"]}">{esc(x["n"])}</a>' if x.get("href") else esc(x["n"])
            src = " · ".join(f'<a href="{esc(u)}" rel="noopener">{esc(t)}</a>' for u, t in x.get("src", []))
            cards.append(f'<section class="cm" id="{x["id"]}"><h3>{name}</h3>'
                         + (f'<p class="cm-meta">{esc(x["meta"])}</p>' if x.get("meta") else "")
                         + (f'<p>{esc(t)}</p>' if (t := " ".join(y for y in [x.get("where", ""), x["d"]] if y)) else "")
                         + (f'<div class="cm-ph">' + "".join(f'<figure><img src="/{esc(i)}" alt="{esc(x["n"])}: {esc(c)}" loading="lazy"><figcaption>{esc(c)}</figcaption></figure>' for i, c in x["ph"]) + "</div>" if x.get("ph") else "")
                         + (f'<p class="note">Источник: {src}</p>' if src else "") + "</section>")
        secs.append(f"<h2>{esc(h)}</h2>" + "".join(cards))
    folder = ROOT / "courts" / "cemetery"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") + f"""
<style>.cm{{margin:0 0 32px;max-width:680px}}.cm h3{{margin:0 0 4px}}.cm p{{margin:0}}.cm .cm-meta{{color:var(--ink);font-weight:600;margin-bottom:8px}}.cm .note{{margin-top:8px}}.cm-ph{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:12px}}@media(max-width:560px){{.cm-ph{{grid-template-columns:1fr}}}}.cm-ph figure{{margin:0}}.cm-ph img{{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-img)}}.cm-ph figcaption{{font-size:13px;color:var(--muted);margin-top:4px}}main h2{{margin:48px 0 20px}}</style>
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV)}
<h1>{esc("Кладбище кортов Узбекистана")}</h1>
<p class="lead">{esc("С 2024 года в Ташкенте снесли 12 кортов, о которых мы знаем. В сентябре 2023 года Федерация тенниса насчитала больше 20 снесённых кортов в столице за несколько лет.")}</p>
{"".join(secs)}
<p class="note">Знаете о снесённом или закрытом корте? Напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
<p><a href="/courts/">Корты, где можно играть</a></p>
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
     "price_src": "по сайту di-sport.uz на 3 декабря 2026",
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
     "price": "70 000 сум за перетяжку", "price_src": "по каналу Amazing Store на 20 июня 2026",
     "addr_html": 'Фидокор, 1/1, напротив <a href="/courts/msu/">МГУ</a>', "ll": [41.2992023, 69.2815002],
     "hours": "стрингер 11:00–13:30", "tel": ["+998712301153"],
     "links": [("https://t.me/AmazingTennis_bot", "Заказ в Telegram · @AmazingTennis_bot"), ("https://t.me/amazingtennisuz", "Канал · @amazingtennisuz")]},
    {"id": "amazing-osiyo", "n": "Amazing Store на Осиё", "logo": "img/stringing/amazing.webp",
     "d": 'Второй филиал Amazing Store с тем же стрингером: до обеда он работает <a href="#amazing-fidokor">на Фидокоре</a>.',
     "price": "70 000 сум за перетяжку", "price_src": "по каналу Amazing Store на 20 июня 2026",
     "addr": "Осиё, 1А, Юнусабад", "ll": [41.3247843, 69.2973501],
     "hours": "стрингер 14:00–19:00", "tel": ["+998712301153"],
     "links": [("https://t.me/AmazingTennis_bot", "Заказ в Telegram · @AmazingTennis_bot"), ("https://t.me/amazingtennisuz", "Канал · @amazingtennisuz")]},
]


def stringing_page(by_id):
    """Static page /stringing/ (RU): where to restring a racket in Tashkent, with contacts, prices and a map."""
    url = f"{SITE}stringing/"
    title = "Где натянуть струны на теннисную ракетку в Ташкенте · Tennis Daily"
    desc = "Натяжка струн в Ташкенте: адреса, телефоны, часы работы и цены. Мастерские, магазины и клубы на карте."
    pts, cards = [], []
    for i, p in enumerate(STRINGING, 1):
        ll = p.get("ll") or (by_id.get(p.get("court"), {}).get("ll"))
        rows = []
        if p.get("price"):
            rows.append(("Цена", f'{esc(p["price"])} <span class="meta">({esc(p["price_src"])})</span>'))
        if p.get("court") in by_id:
            rows.append(("Где", f'<a href="/courts/{p["court"]}/">Корты «{esc(by_id[p["court"]]["ru"])}»</a>'))
        elif p.get("addr_html"):
            rows.append(("Адрес", p["addr_html"]))
        elif p.get("addr"):
            rows.append(("Адрес", esc(p["addr"])))
        if p.get("hours"):
            rows.append(("Часы", esc(p["hours"])))
        tels = " · ".join(f'<a href="tel:{t}">{fmt_tel(t)}</a>' for t in p.get("tel", []))
        tr = next((t for t in TRAINERS if t["id"] == p.get("trainer")), None)
        if tels:
            rows.append(("Телефон", tels + (f' (тренер <a href="/trainers/{tr["id"]}/">{esc(tr["n"][0])}</a>)' if tr else "")))
        if p.get("links"):
            rows.append(("Связь", " · ".join(link_html(u, n) for u, n in p["links"])))
        if ll:
            bot = p["court"] if p.get("court") in by_id else f'str-{p["id"]}'
            rows.append(("Как добраться", route_links(ll, bot)))
        club = next((k for k in CLUBS if k["id"] == p.get("club")), None)
        logo, bg = (club["logo"], club.get("bg", "#fff")) if club else (p["logo"], p.get("bg", "#fff"))
        if ll:
            pts.append({"id": p["id"], "n": p["n"], "ll": ll, "logo": "/" + logo, "bg": bg})
        name = f'<a href="/clubs/{p["club"]}/">{esc(p["n"])}</a>' if p.get("club") else esc(p["n"])
        dl = "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in rows)
        cards.append(f'<section class="st" id="{p["id"]}"><header><span class="st-logo" style="background:{bg}"><img src="/{logo}" alt="" width="64" height="64"></span><h2>{name}</h2></header><p>{p["d"] if "<a " in p["d"] else esc(p["d"])}</p><dl>{dl}</dl></section>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Где натянуть струны в Ташкенте", "url": url,
          "itemListElement": [{"@type": "ListItem", "position": i, "name": p["n"]} for i, p in enumerate(STRINGING, 1)]}
    folder = ROOT / "stringing"
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(head(title, desc, url, f"{SITE}img/og-site.jpg") +
        '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" + f"""
<style>.st{{border:1px solid var(--line,#e5e2da);border-radius:20px;corner-shape:squircle;padding:24px 24px 8px;margin:0 0 16px}}.st header{{display:flex;align-items:center;gap:16px;margin:0 0 12px}}.st h2{{margin:0}}.st-logo{{position:relative;flex:none;width:64px;height:64px;border-radius:14px;corner-shape:squircle;box-shadow:inset 0 0 0 1px #0001}}.st-logo img{{display:block;width:64px;height:64px;border-radius:inherit;object-fit:contain}}.st h2 a{{color:inherit;text-decoration:none}}.st h2 a:hover{{color:var(--court)}}.st p{{margin:0;max-width:680px}}.st dl{{margin:12px 0 16px}}.st-pin{{position:absolute;display:block;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:10px;corner-shape:squircle;border:2px solid #fff;box-shadow:0 1px 4px #0005;overflow:hidden;transition:transform .15s}}.st-pin img{{display:block;width:100%;height:100%;object-fit:contain}}.st-pin:hover,.st-pin:focus-visible{{transform:scale(1.15)}}.st-map{{height:420px;margin:8px 0 28px}}</style>
</head>
<body>
<main class="narrow">
{TOP.replace("{NAV}", NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"'))}
<h1>Где натянуть струны</h1>
<p class="lead">Мастерские, магазины и клубы Ташкента, где перетягивают теннисные ракетки.</p>
<div class="map st-map" id="map" role="img" aria-label="Где натянуть струны: места на карте"></div>
{"".join(cards)}
<p class="note">Знаете ещё мастера или изменилась цена? Напишите <a href="https://t.me/dandesdet">@dandesdet</a>.</p>
{FOOT}
</main>
<script>
window.initMap = () => {{
  const g = google.maps, P = {json.dumps(pts, ensure_ascii=False)};
  const map = new g.Map(document.getElementById('map'), {{center: {{lat: 41.31, lng: 69.28}}, zoom: 12, gestureHandling: 'cooperative',
    disableDefaultUI: true, zoomControl: true, clickableIcons: false, styles: {MAP_STYLE_POI}}});
  {SAT_JS}
  const b = new g.LatLngBounds();
  P.forEach(p => {{
    const a = document.createElement('a'); a.className = 'st-pin'; a.href = '#' + p.id; a.style.background = p.bg; const im = document.createElement('img'); im.src = p.logo; im.alt = ''; a.append(im); a.title = p.n; a.setAttribute('aria-label', p.n);
    const pos = new g.LatLng(...p.ll), ov = new g.OverlayView(); b.extend(pos);
    ov.onAdd = () => ov.getPanes().overlayMouseTarget.append(a);
    ov.draw = () => {{ const pt = ov.getProjection().fromLatLngToDivPixel(pos); if (pt) {{ a.style.left = pt.x + 'px'; a.style.top = pt.y + 'px'; }} }};
    ov.onRemove = () => a.remove(); ov.setMap(map);
  }});
  if (P.length > 1) map.fitBounds(b, 56);
}};
const sc = document.createElement('script');
sc.src = 'https://maps.googleapis.com/maps/api/js?key={GMAPS_KEY}&language=ru&callback=initMap&loading=async'; sc.async = true; document.head.append(sc);
</script>
</body>
</html>
""", encoding="utf-8")


def js_obj(name):
    i = html.index(f"const {name} = ") + len(f"const {name} = ")
    return json.loads(subprocess.run(["node", "-e", "process.stdout.write(JSON.stringify(" + html[i:html.index("};", i) + 1] + "))"],
                                     capture_output=True, text=True, check=True).stdout)


def search_index(all_courts):
    """search.json for the site search (search.js) on every page: courts, clubs, coaches and every post, archive included."""
    surf, kind, alias, dist, court_dist = js_obj("SURF"), js_obj("KIND"), js_obj("Q_ALIAS"), js_obj("Q_DIST"), js_obj("COURT_DIST")
    absu = lambda u: u if not u or u.startswith(("/", "http")) else "/" + u
    courts = []
    for c in all_courts:
        types = []
        for t in c.get("t", []):
            label = [" · ".join(x for x in (surf.get(t[0], ["", "", ""])[i], kind[t[1]][i] if len(t) > 1 and t[1] in kind else "") if x) for i in range(3)]
            if label not in types:
                types.append(label)
        img = next((t[2] for t in c.get("t", []) if len(t) > 2 and t[2]), c.get("img", ""))
        courts.append({"id": c["id"], "n": [c.get("ru", ""), c.get("uz") or c.get("ru", ""), c.get("en") or c.get("ru", "")],
                       "s": [", ".join(t[i] for t in types) for i in range(3)], "img": absu(img),
                       "k": " ".join(filter(None, [c["id"], alias.get(c["id"]), dist.get(court_dist.get(c["id"], "")), *(c.get("short") or []), c.get("dRu"), c.get("dUz"), c.get("dEn")]))})
    clubs = [{"id": k["id"], "n": k["n"], "s": k["d"], "img": absu(k.get("logo", ""))} for k in CLUBS]
    coaches = [{"id": t["id"], "n": t["n"], "s": t["f"], "img": absu(t.get("photo", "")), "k": plain(" ".join(t["d"]))} for t in TRAINERS]
    posts = []
    for m in re.finditer(r'<article\b([^>]*\bid="(post-[a-z0-9-]+)"[^>]*)>(.*?)</article>', html, re.S):
        attrs, pid, body = m.groups()
        d = re.search(r'\bdata-d="(\d{4}-\d\d-\d\d)"', attrs)
        if not d:
            continue
        h = lambda l: (re.search(rf'<h3 data-{l}>(.*?)</h3>', body, re.S) or re.search(r'<h3[^>]*>(.*?)</h3>', body, re.S))
        t = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h(l).group(1))).strip() if h(l) else "" for l in ("ru", "uz", "en")]
        img = re.search(r'<img\b(?![^>]*class="a")[^>]*\bsrc="((?!av/)[^"]+)"', body)
        if t[0]:
            posts.append({"id": pid, "d": d.group(1), "n": t, "img": absu(img.group(1)) if img else ""})
    pages = [{"url": "/stringing/", "n": ["Где натянуть струны", "Raketkaga tor qayerda tortiladi", "Where to restring a racket"],
              "s": ["Мастерские в Ташкенте", "Toshkentdagi ustaxonalar", "Stringing in Tashkent"], "img": "/img/gear_blade100pro.webp",
              "k": "струны струна натяжка натянуть перетянуть перетяжка ракетка ракетки стрингинг намотка tor tortish raketka string strings restring stringing racket "
                   + " ".join(x["n"] for x in STRINGING)},
             *([{"url": "/trainers/fergana/", "n": ["Тренеры по теннису в Фергане", "Farg‘onadagi tennis murabbiylari", "Tennis coaches in Fergana"],
              "s": ["Фергана", "Farg‘ona", "Fergana"], "img": "/" + FERGANA[0]["photo"],
              "k": "фергана фаргона farg'ona fargona fergana тренер тренеры murabbiy coach " + " ".join(x["n"] for x in FERGANA)}] if FERGANA else []),
             {"url": "/courts/cemetery/", "n": ["Кладбище кортов", "Kortlar qabristoni", "Court graveyard"],
              "s": ["Снесённые и закрытые корты", "Buzilgan va yopilgan kortlar", "Demolished and closed courts"], "img": "/img/og-site.jpg",
              "k": "кладбище снесли снос снесённые закрыли закрытые бывшие корты buzildi qabriston demolished closed graveyard "
                   + " ".join(x["n"] for _, xs in CEMETERY for x in xs)}]
    pages += T_SEARCH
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

landing_page([c for c in json.loads(raw)])
by_id = {c["id"]: c for c in json.loads(raw)}
for t in TRAINERS:
    if not re.fullmatch(r"[a-z0-9-]{1,40}", t["id"]):
        raise SystemExit(f"Trainer without a valid id: {t['n'][0]}")
    trainer_page(t, by_id)
trainers_landing(TRAINERS, by_id)
for k in CLUBS:
    if not re.fullmatch(r"[a-z0-9-]{1,40}", k["id"]):
        raise SystemExit(f"Club without a valid id: {k['n']}")
    club_page(k, by_id)
clubs_landing(by_id)
# Турниры: /tournaments/ и /tournaments/<id>/ из tournaments.json (scripts/tournament_pages.py)
T_URLS, T_SEARCH, T_SM = tournament_pages.build({"ROOT": ROOT, "SITE": SITE, "esc": esc, "head": head, "TOP": TOP, "NAV": NAV, "FOOT": FOOT,
                                                  "by_id": by_id, "photos_of": photos_of})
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
print(f"Wrote {len(courts)} courts to {out.name} and {len(seen)} pages to courts/")
