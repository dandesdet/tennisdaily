"""Страницы турниров /tournaments/<id>/ и архив /tournaments/ из tournaments.json.

Вызывает build_courts_json.py (build(...)); данные пишет scripts/tournament_import.py.
Пустые блоки не выводятся: нет сетки — нет «Плей-офф», нет фото — нет галереи.
"""
import json
import cover_logo
import re
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageOps

from i18n import FIRST, L, Le, Lt, alt3, ld_json, name3

MON = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MON_NOM = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
MON3 = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
WD = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
WD2 = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
# «… в Меридиане»: заголовок «Мужские пары · Меридиан» на странице читается как фраза
LOC = {"meridian": "Меридиане", "olympic-reserve": "РТШОР", "uchqun": "Учкуне", "olympic-village": "Олимпийском городке", "humson": "Хумсоне", "yunusabad": "Юнусабаде"}
STATUS = {"open": ("Идёт запись", "live"), "closed": ("Запись закрыта", ""), "done": ("Завершён", ""),
          "cancelled": ("Отменён", ""), "doubt": ("Под вопросом", "")}
UNIT = {"pairs": ("пара", "пары", "пар"), "players": ("игрок", "игрока", "игроков"), "teams": ("команда", "команды", "команд")}
SRC = {"playon": "PlayOn", "matchball": "MatchBall"}
TZ = timezone(timedelta(hours=5))

# ---------- Uzbek and English ----------
MON_UZ = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentyabr", "oktyabr", "noyabr", "dekabr"]
MON_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MON3_UZ = ["yan", "fev", "mar", "apr", "may", "iyn", "iyl", "avg", "sen", "okt", "noy", "dek"]
WD_UZ = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]
WD_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WD2_UZ = ["du", "se", "cho", "pa", "ju", "sha", "ya"]
STATUS3 = {"open": ("Идёт запись", "Ro‘yxatga olish davom etmoqda", "Registration open"), "closed": ("Запись закрыта", "Ro‘yxatga olish yopilgan", "Registration closed"),
           "reserve": ("Открыт резерв", "Zaxira ochiq", "Reserve list open"), "done": ("Завершён", "Yakunlangan", "Finished"),
           "cancelled": ("Отменён", "Bekor qilingan", "Cancelled"), "doubt": ("Под вопросом", "O‘tkazilishi noaniq", "In doubt")}
UNIT_UZ = {"pairs": "juftlik", "players": "o‘yinchi", "teams": "jamoa"}
UNIT_EN = {"pairs": ("pair", "pairs"), "players": ("player", "players"), "teams": ("team", "teams")}
# Title parts; the main page's own translations of post titles come first (ctx["post_t"]).
PHRASE = {"Мастерс": ("Masters", "Masters"), "Мужская одиночка": ("Erkaklar yakkalik bahsi", "Men’s singles"),
          "Мужские пары": ("Erkaklar juftligi", "Men’s doubles"), "Мужские пары, Мастерс": ("Erkaklar juftligi, Masters", "Men’s doubles, Masters"),
          "Одиночка": ("Yakkalik bahsi", "Singles"), "Новогодние смешанные пары": ("Yangi yil aralash juftliklari", "New Year mixed doubles"),
          "Предновогодние женские пары": ("Yangi yil oldidan ayollar juftligi", "Pre-New Year women’s doubles"),
          "Микст Tennis Family «Золотая осень»": ("Tennis Family aralash juftliklari «Oltin kuz»", "Tennis Family mixed doubles “Golden Autumn”")}
BRACKET3 = {"Плей-офф": ("Pley-off", "Playoffs"), "Утешительная сетка": ("Tasalli to‘ri", "Consolation draw"), "Мастерс": ("Masters", "Masters"), "Фьючерс": ("Fyuchers", "Futures")}
ROUND3 = {"1/8 финала": ("1/8 final", "Round of 16"), "1/4 финала": ("Chorak final", "Quarterfinals"), "Полуфиналы": ("Yarim finallar", "Semifinals"),
          "Финал": ("Final", "Final"), "Матч за третье место": ("Uchinchi o‘rin uchun o‘yin", "Third-place match")}
GROUP3 = {"Мужчины": ("Erkaklar", "Men"), "Женщины": ("Ayollar", "Women")}
CONTACT3 = {"У Малики в Telegram": ("Malikaga Telegramda", "Malika on Telegram"), "Организатор": ("Tashkilotchi", "Organizer")}


def tr3(ru, table):
    """(ru, uz, en) from a table, with patterns for «Финал · за 5–6 места» and «Группа A»."""
    if ru in table:
        return (ru, *table[ru])
    m = re.fullmatch(r"Финал · за (\d+)–(\d+) места", ru)
    if m:
        a, b = m.groups()
        return ru, f"Final · {a}–{b}-o‘rinlar uchun", f"Final · places {a}–{b}"
    m = re.fullmatch(r"Группа (\w+)", ru)
    if m:
        return ru, f"{m.group(1)} guruh", f"Group {m.group(1)}"
    return ru, ru, ru


def level3(ru):
    if ru == "любой уровень":
        return ru, "har qanday daraja", "any level"
    uz = re.sub(r"NTRP пары до ([\d.]+)", r"Juftlik NTRP \1 gacha", ru)
    uz = re.sub(r"пара до ([\d.]+)", r"juftlik \1 gacha", re.sub(r"NTRP до ([\d.]+)", r"NTRP \1 gacha", uz))
    en = re.sub(r"NTRP пары до ([\d.]+)", r"Pair NTRP up to \1", ru)
    en = re.sub(r"пара до ([\d.]+)", r"pair up to \1", re.sub(r"NTRP до ([\d.]+)", r"NTRP up to \1", en))
    return ru, uz, en


def fee3(ru):
    m = re.fullmatch(r"([\d ]+) сум(?: (с игрока|за пару))?", ru)
    if not m:
        return ru, ru, ru
    n, per = m.group(1).strip(), m.group(2)
    uz = {"с игрока": f"o‘yinchidan {n} so‘m", "за пару": f"juftlik uchun {n} so‘m"}.get(per, f"{n} so‘m")
    en = f"{n.replace(' ', ',')} sum" + {"с игрока": " per player", "за пару": " per pair"}.get(per, "")
    return ru, uz, en


def day3(s):
    return day(s), f"{s.year}-yil {s.day}-{MON_UZ[s.month - 1]}", f"{s.day} {MON_EN[s.month - 1]} {s.year}"


def month3(m, y):
    return f"{MON_NOM[m - 1]} {y}", f"{MON_UZ[m - 1].capitalize()} {y}", f"{MON_EN[m - 1]} {y}"


def units3(n, unit):
    """«5 пар», «5 ta juftlik», «5 pairs»."""
    u = unit if unit in UNIT_EN else "players"
    return f"{n} {plural(n, UNIT[u])}", f"{n} ta {UNIT_UZ[u]}", f"{n} {UNIT_EN[u][0 if n == 1 else 1]}"

CSS = """
.crumbs{margin:28px 0 0;font-size:15px;color:var(--muted)}.crumbs a{color:var(--muted);text-decoration:none}.crumbs a:hover{color:var(--clay)}
.t-hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px;align-items:center;margin:16px 0 0}
.t-hero h1{margin:12px 0}.t-meta{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;color:var(--muted);margin:0 0 20px}
.t-meta a{color:var(--link)}.t-org{display:inline-flex;align-items:center;gap:8px}.t-org img{width:28px;height:28px;border-radius:50%;object-fit:cover}
.t-status{display:inline-block;padding:4px 12px;border-radius:999px;corner-shape:squircle;background:var(--soft);font-size:14px;font-weight:600;color:var(--ink)}
.t-status.live{background:#E1ECE4;color:var(--court)}
.t-cover{position:relative}.t-cover img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-img);corner-shape:squircle}:is(.t-cover.t-poster,.t-cover.t-wide) img{aspect-ratio:auto}
.t-fill{max-width:440px;margin:0 0 20px}.t-fill .lbl{display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px}
.t-fill .bar2{height:8px;border-radius:99px;corner-shape:squircle;background:var(--line);overflow:hidden}.t-fill .bar2 i{display:block;height:100%;background:var(--court)}
.t-cta{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px}.t-cta .btn{min-height:56px;padding:0 28px;font-size:18px}
.t-dm{font-weight:600;color:var(--link);text-decoration:none}.t-dm::after{content:' →'}
.chk{display:block;margin-top:12px;font-size:14px;color:var(--muted)}
.sec{margin:72px 0 0}.sec>h2{margin:0 0 20px;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}.sec>h2 small{font:400 16px 'Golos Text',sans-serif;color:var(--muted)}
.about{max-width:760px;font-size:18px;margin:0 0 20px}
.t-hero .facts{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 20px}.t-hero .fact{background:var(--soft);border-radius:999px;corner-shape:squircle;padding:6px 14px;font-weight:500}
.pod{display:grid;grid-template-columns:1fr 1.25fr 1fr;gap:24px;align-items:end}
.pod-c{text-align:center;padding:28px 16px 24px;border-radius:var(--r-img);corner-shape:squircle;background:var(--soft)}
.pod-c.p1{padding-top:40px;padding-bottom:32px}
.faces{display:flex;justify-content:center;margin-bottom:16px}
.face{width:96px;height:96px;border-radius:50%;border:3px solid #fff;object-fit:cover;background:#fff;display:grid;place-items:center;font:600 26px 'Golos Text',sans-serif;color:var(--muted);box-shadow:0 0 0 2px var(--m)}
.p1 .face{width:128px;height:128px;font-size:34px}
.faces .face+.face{margin-left:-14px}
.pod-c.two{display:grid;gap:14px;justify-items:center}.pod-c.two .medal{margin:0}.pod-c.two .face{width:64px;height:64px;font-size:18px}.pod-c.two .faces{margin-bottom:6px}.pod-c.two h3{font-size:17px}
.p1{--m:#B89B5E}.p2{--m:#A3A6AA}.p3{--m:#A57A5C}
.medal{display:inline-flex;align-items:center;gap:8px;font-size:14px;font-weight:600;color:var(--muted);margin-bottom:6px}
.medal i{width:22px;height:22px;border-radius:50%;background:var(--m);color:#fff;font:600 13px/22px 'Golos Text',sans-serif;font-style:normal}
.pod-c h3{font-size:20px;margin:0}.pod-c p{margin:6px 0 0;color:var(--muted);font-size:15px}
.brk{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(260px,1fr);gap:24px;overflow-x:auto;padding-bottom:8px}
.brk>div{display:flex;flex-direction:column}
.brk h3,.grp h3{font:600 13px 'Golos Text',sans-serif;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:0 0 12px}
.rnd{flex:1;display:flex;flex-direction:column;justify-content:space-around;gap:12px}
.mt{border:1px solid var(--line);border-radius:var(--r-inner);corner-shape:squircle;overflow:hidden;background:#fff}
.mt div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;padding:8px 12px;font-size:15px}
.mt div+div{border-top:1px solid var(--line)}.mt .w{font-weight:600}.mt div:not(.w){color:var(--muted)}
.mt b{font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap}.mt b span+span{margin-left:8px}.mt sup{font-size:11px;color:var(--muted);font-weight:400;margin-left:1px}
.sub{margin:32px 0 0}.sub>summary{cursor:pointer;width:max-content;max-width:100%;font-weight:600;color:var(--court);list-style:none;min-height:44px;display:flex;align-items:center}.sub>summary::-webkit-details-marker{display:none}.sub>summary::after{content:' ↓';white-space:pre}.sub[open]>summary::after{content:' ↑'}.sub>summary:hover{color:var(--clay)}.sub .brk{margin-top:12px}
.grps{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:24px}
.grp table{width:100%;border-collapse:collapse;font-size:15px}.grp td{padding:8px 0;border-top:1px solid var(--line)}.grp td.n{width:24px;color:var(--muted);font-variant-numeric:tabular-nums}.grp td.v{text-align:right;font-variant-numeric:tabular-nums;color:var(--muted);white-space:nowrap;padding-left:12px}
.ppl{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.ppl li{position:relative;display:flex;flex-direction:column;align-items:center;gap:12px;padding:20px 12px 16px;text-align:center;border-radius:var(--r-inner);corner-shape:squircle;background:var(--soft);min-width:0}
.fc{display:flex;flex:none}.ppl .fc>*{width:96px;height:96px;border-radius:50%;border:3px solid var(--soft);object-fit:cover;background:#fff;display:grid;place-items:center;font:600 26px 'Golos Text',sans-serif;color:var(--muted)}
.ppl .fc>*+*{margin-left:-16px}.ppl li>span:last-child{font-size:15px;line-height:1.35;min-width:0;text-wrap:balance}
.ppl li.free{min-height:120px;background:none;border:1px dashed #C9C9C3;justify-content:center}
.ppl li.free a{font-weight:600;color:var(--link);text-decoration:none}.ppl li.free a:hover{color:var(--clay)}
.ppl .n{position:absolute;top:12px;left:14px;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.place{display:grid;grid-template-columns:240px minmax(0,1fr);gap:24px;align-items:center;color:inherit;text-decoration:none}
.place img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:var(--r-inner);corner-shape:squircle}.place:hover h3{color:var(--court)}.place p{margin:0}
.t-posts{list-style:none;padding:0;margin:0}.t-posts li{padding:10px 0;border-top:1px solid var(--line)}
.t-vid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:var(--gap)}.t-vid iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:var(--r-inner);corner-shape:squircle}
.t-ph{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:var(--gap)}.t-ph img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-inner);corner-shape:squircle}
.src{margin:40px 0 0;font-size:14px;color:var(--muted)}
.t-list{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:40px var(--gap)}
.t-list a{display:flex;flex-direction:column;height:100%;color:inherit;text-decoration:none}.t-list a:hover h3{color:var(--court)}
.t-list .cv{position:relative}.t-arch{margin:64px 0 0;font-size:17px;font-weight:600}
.t-list .meta{margin:12px 0 4px;color:var(--muted);font-size:15px}
.t-list .win{display:flex;align-items:center;gap:10px;font-size:15px}
.t-list .win .fc>*{width:32px;height:32px;border-radius:50%;border:2px solid #fff;object-fit:cover;background:var(--soft);display:grid;place-items:center;font:600 11px 'Golos Text',sans-serif;color:var(--muted);box-shadow:0 0 0 1.5px #B89B5E}
.t-list .win .fc{flex:none;display:flex}.t-list .win .nm{min-width:0}
.t-list .win .fc>*+*{margin-left:-8px}
.t-list .t-fill,.t-list .win{margin:auto 0 0;padding-top:10px}
.mon{margin:56px 0 20px}
.faq{display:grid;gap:8px}.qa[hidden]{display:none}
.qa{background:var(--soft);border-radius:var(--r-inner);corner-shape:squircle;transition:background .2s}
.qa h3{margin:0;font:inherit}
.qa button[aria-controls]{display:flex;align-items:center;justify-content:space-between;gap:20px;width:100%;min-height:64px;padding:16px 24px;border:0;border-radius:inherit;corner-shape:squircle;background:none;color:var(--ink);font:600 18px/1.35 'Golos Text',sans-serif;text-align:left;cursor:pointer;-webkit-tap-highlight-color:transparent}
.qa button[aria-controls]:active{opacity:.6}.qa button[aria-controls]:focus-visible{outline:2px solid var(--court);outline-offset:-2px}
.qa i{position:relative;flex:none;width:18px;height:18px;transition:transform .32s cubic-bezier(.2,.8,.2,1)}
.qa i::before,.qa i::after{content:"";position:absolute;inset:8px 0;border-radius:1px;background:currentColor}.qa i::after{transform:rotate(90deg)}
.qa.on i{transform:rotate(45deg)}
.qa-a{display:grid;grid-template-rows:0fr;visibility:hidden;opacity:0;transition:grid-template-rows .32s cubic-bezier(.2,.8,.2,1),opacity .2s,visibility 0s .32s}
.qa.on .qa-a{grid-template-rows:1fr;visibility:visible;opacity:1;transition-delay:0s}
.qa-a>div{min-height:0;overflow:hidden}.qa-a>div>p{margin:0;padding:0 24px 24px;max-width:75ch}
.qa-ask.sent h3{display:none}.ask-ok{display:grid;justify-items:center;gap:16px;padding:32px 24px;text-align:center}.ask-ok[hidden],.ask-ok .btn[hidden]{display:none}.ask-ok .btn{min-height:48px;padding-inline:28px;border:0;font:600 16px/1.2 'Golos Text',sans-serif;cursor:pointer}.ask-ok p{margin:0;font-weight:600;font-size:18px;outline:0}
.qa-ask{background:none;box-shadow:inset 0 0 0 1.5px var(--line)}
.faq .rf-form{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:end;gap:16px 12px;max-width:none;padding:4px 24px 24px}
.faq .rf-form>:is(label:first-child,p){grid-column:1/-1}.faq .rf-form textarea{resize:vertical}.faq .rf-form[hidden]{display:none}
.faq .rf-form input:not(.hp),.faq .rf-form .btn{min-height:48px;box-sizing:border-box}.faq .rf-form .btn{justify-content:center;padding-inline:28px}
@media(hover:hover){.qa:not(.on):has(button[aria-controls]:hover){background:var(--line)}}
@media(max-width:600px){.qa button[aria-controls]{min-height:60px;padding:14px 16px;font-size:17px}.qa-a>div>p{padding:0 16px 20px}.faq .rf-form{grid-template-columns:minmax(0,1fr);padding:4px 16px 20px}}
@media(prefers-reduced-motion:reduce){.qa,.qa i,.qa-a{transition:none!important}}
@media(max-width:900px){.t-hero{grid-template-columns:1fr;gap:20px}.t-cover{order:-1}.ppl{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.pod{grid-template-columns:1fr}.pod-c.p1{order:-1}.ppl{gap:12px}.ppl .fc>*{width:80px;height:80px;font-size:22px}.ppl .fc>*+*{margin-left:-20px}.ppl li{padding:28px 8px 14px}.ppl li>span:last-child{font-size:14px}.place{grid-template-columns:1fr}.face{width:80px;height:80px}.p1 .face{width:104px;height:104px}.sec{margin-top:56px}.t-cover img{aspect-ratio:16/10}}
"""


# После отправки вместо заголовка и формы — «Спасибо» и кнопка «Задать еще вопрос»: всего MAX вопросов с одного браузера.
# Опубликованные из бота вопросы (questions.json) страница показывает сразу, до сборки.
ASK_JS = """(()=>{const MAX=3,box=document.querySelector('.faq'),f=document.getElementById('ask'),row=f.closest('.qa'),ok=box.querySelector('.ask-ok'),more=ok.querySelector('.btn'),b=f.querySelector('.btn'),er=f.querySelector('.rf-err'),KEY='td-ask-'+f.dataset.t;
let n=0;try{n=+localStorage.getItem(KEY)||0}catch{}
if(n>=MAX)row.hidden=true;
const set=(q,on)=>{q.classList.toggle('on',on);q.querySelector('button').setAttribute('aria-expanded',on)};
box.addEventListener('click',e=>{const t=e.target.closest('button[aria-controls]');if(!t)return;const q=t.closest('.qa'),on=!q.classList.contains('on');
box.querySelectorAll('.qa.on:not(.sent)').forEach(x=>set(x,false));if(on){set(q,true);if(q.contains(f))f.text.focus({preventScroll:true})}});
const chk=()=>{b.disabled=f.text.value.trim().length<5};f.addEventListener('input',chk);chk();
const sent=on=>{row.classList.toggle('sent',on);f.hidden=on;ok.hidden=!on};
more.addEventListener('click',()=>{box.querySelectorAll('.qa.on').forEach(x=>x!==row&&set(x,false));sent(false);f.text.focus({preventScroll:true})});
f.addEventListener('submit',async e=>{e.preventDefault();b.disabled=true;er.hidden=true;
try{const r=await fetch(f.action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'question',t:f.dataset.t,name:f.dataset.name,text:f.text.value.trim(),contact:f.contact.value.trim(),site:f.site.value})});
if(!r.ok)throw 0;n++;try{localStorage.setItem(KEY,n)}catch{}f.text.value='';more.hidden=n>=MAX;sent(true);ok.querySelector('p').focus({preventScroll:true})}catch{er.hidden=false}chk()});
fetch('/questions.json?'+Date.now(),{cache:'no-store'}).then(r=>r.ok?r.json():[]).catch(()=>[]).then(all=>all.filter(x=>x.t===f.dataset.t).forEach(x=>{
const d=document.createElement('div');d.className='qa';d.innerHTML=`<h3><button type="button" id="q-${x.id}" aria-expanded="false" aria-controls="a-${x.id}"><span></span><i aria-hidden="true"></i></button></h3><div class="qa-a" id="a-${x.id}" role="region" aria-labelledby="q-${x.id}"><div><p style="white-space:pre-line"></p></div></div>`;
d.querySelector('span').textContent=x.q;d.querySelector('p').textContent=x.a;row.before(d)}))})();"""


def plural(n, forms):
    n = abs(n)
    return forms[0] if n % 10 == 1 and n % 100 != 11 else forms[1] if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else forms[2]


def dt(s):
    if not s:
        return None
    return datetime.fromisoformat(s[:16]) if len(s) >= 16 else datetime.fromisoformat(s[:10])


def day(s):
    return f"{s.day} {MON[s.month - 1]} {s.year}"


def h1(t):
    """«Мужские пары · Меридиан» → «Мужские пары в Меридиане»."""
    m = re.fullmatch(r"(.+?) · (.+)", t["title"])
    if m and t.get("court") in LOC:
        return f"{m.group(1)} в {LOC[t['court']]}"
    return t["title"]


def initials(n):
    return "".join(w[0] for w in n.split()[:2]).upper()


def wins3(w):
    return L(f"{w} {plural(w, ('победа', 'победы', 'побед'))}", f"{w} g‘alaba", f"{w} win" + ("" if w == 1 else "s"))


def pts3(n):
    return L(f"{n} {plural(n, ('очко', 'очка', 'очков'))}", f"{n} ochko", f"{n} point" + ("" if n == 1 else "s"))


# Выбор дат у прошедших турниров: кнопка напротив заголовка, работает scripts/date-pick.js, без скрипта скрыта
DATES = ('<div class="dp-bar" hidden><button type="button" class="city-btn dp-btn" data-dates aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M4 10.5h16M8.5 3.5v4M15.5 3.5v4"/></svg><span class="dp-n"></span></button>'
         '<button type="button" class="dp-x" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg></button></div>')
DATES_JS = f'<p class="dp-none" hidden>{L("За эти даты турниров нет.", "Bu sanalarda turnir yo‘q.", "No tournaments on these dates.")}</p><script src="/scripts/date-pick.js?v=2"></script>'
HIDE_STARTED = "<script>document.querySelectorAll('.t-up>li[data-start]').forEach(e=>{if(Date.now()>=Date.parse(e.dataset.start+':00+05:00'))e.style.display='none'})</script>"


class Pages:
    def __init__(self, ctx):
        self.__dict__.update(ctx)  # ROOT, SITE, esc, head, TOP, NAV, FOOT, by_id, photos_of
        f = self.ROOT / "tournaments.json"
        self.db = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"tournaments": []}
        self.T = [t for t in self.db["tournaments"] if t.get("start")]
        self.now = datetime.now(TZ).replace(tzinfo=None)
        self.post_titles = {}
        for page in (self.ROOT / "post").glob("post-*/index.html"):
            text = page.read_text(encoding="utf-8")
            m = re.search(r"<h1>(.*?)</h1>", text, re.S)
            if m and 'id="post-link"' not in text:  # страница-переадресация ведет обратно на турнир: в «Публикациях» ей не место
                self.post_titles[page.parent.name] = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        nav = self.NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace(
            '<a href="/tournaments/">', '<a aria-current="page" href="/tournaments/">')
        self.top = self.TOP.replace("{NAV}", nav)

    # ---------- три языка ----------
    def court3(self, c):
        return c.get("ru"), c.get("uz") or c.get("ru"), c.get("en") or c.get("ru")

    def h1_3(self, t):
        """Heading in three languages: overrides title_uz/title_en, then the main page's post titles, then the phrase table."""
        ru = h1(t)
        if t.get("title_uz") and t.get("title_en"):
            return ru, t["title_uz"], t["title_en"]
        for p in t.get("posts", []):
            pt = self.post_t.get(p)
            if pt and pt[0] == t["title"] and pt[1] and pt[2]:
                return ru, pt[1], pt[2]
        m = re.fullmatch(r"(.+?)(?: · | в )(.+)", t["title"])
        head, place = (m.group(1), m.group(2)) if m else (t["title"], "")
        ph = PHRASE.get(head, (head, head))
        c = self.by_id.get(t.get("court") or "")
        if place and c:
            pl = self.court3(c)
            return ru, f"{ph[0]} · {pl[1]}", f"{ph[1]} · {pl[2]}"
        return ru, ph[0], ph[1]

    def n3(self, n):
        return name3(n)

    # ---------- кусочки ----------
    def face(self, p, cls="face"):
        if p.get("ph") and (self.ROOT / p["ph"]).exists():
            return f'<img class="{cls}" src="/{p["ph"]}"{alt3(*self.n3(p["n"]))} loading="lazy">'
        n = self.n3(p["n"])
        return f'<b class="{cls}" aria-hidden="true">{L(*[initials(x) for x in n])}</b>'

    def who(self, t, i, sep="&nbsp;/ "):
        return sep.join(Le(*self.n3(p["n"])) for p in t["entries"][i]["p"])

    def fc(self, t, i):
        return "".join(self.face(p, "") for p in t["entries"][i]["p"])

    def is_upcoming(self, t):
        s = dt(t.get("start"))
        return t.get("status") in ("open", "closed") and s and s.date() >= self.now.date()

    def score(self, s, side):
        out = []
        for x in s:
            sup = f"<sup>{x[2 + side]}</sup>" if len(x) == 4 and x[2 + side] < x[3 - side] else ""
            out.append(f"<span>{x[side]}{sup}</span>")
        return "".join(out)

    def match(self, t, m):
        rows = [f'<div class="{"w" if m.get("w") == side else ""}"><span>{self.who(t, i)}</span><b>{self.score(m["s"], side)}</b></div>'
                for side, i in ((0, m["a"]), (1, m["b"]))]
        return f'<div class="mt">{"".join(rows)}</div>'

    def final_text(self, m):
        if not m or not m.get("s"):
            return ""
        w = m.get("w", 0)
        sets = [(x[0], x[1]) if w == 0 else (x[1], x[0]) for x in m["s"]]
        sc = ", ".join(f"{a}:{b}" for a, b in sets)
        tb = [x for x in m["s"] if len(x) == 4]
        tbs = ""
        if tb:
            a, b = (tb[-1][2], tb[-1][3]) if w == 0 else (tb[-1][3], tb[-1][2])
            tbs = f"{a}:{b}"
        return L(f"Финал {sc}" + (f", тай-брейк {tbs}" if tbs else ""), f"Final {sc}" + (f", tay-breyk {tbs}" if tbs else ""),
                 f"Final {sc}" + (f", tiebreak {tbs}" if tbs else ""))

    # ---------- блоки ----------
    def podium(self, t):
        by = {}
        for p in t.get("podium") or []:
            by.setdefault(p["place"], []).append(p["e"])
        if len(by.get(1, [])) != 1:  # два зачёта (мужской и женский): победители — в таблицах итогов
            return ""
        pairs = t.get("unit") == "pairs"
        lbl = {1: L("Чемпионы", "Chempionlar", "Champions") if pairs else L("Чемпион", "Chempion", "Champion"),
               2: L("Финалисты", "Finalchilar", "Finalists") if pairs else L("Финалист", "Finalchi", "Finalist"),
               3: L("Третье место", "Uchinchi o‘rin", "Third place")}
        final = next((r["matches"][0] for b in t.get("brackets", [])[:1] for r in b["rounds"] if r["label"] == "Финал"), None)
        faces = lambda i: "".join(self.face(p) for p in t["entries"][i]["p"])
        card = lambda place, i, extra="": (f'<div class="pod-c p{place}"><div class="faces">{faces(i)}</div>'
                                           f'<span class="medal"><i>{place}</i>{lbl[place]}</span><h3>{self.who(t, i)}</h3>{extra}</div>')
        cells = []
        if 2 in by:
            cells.append(card(2, by[2][0]))
        ft = self.final_text(final)
        cells.append(card(1, by[1][0], f"<p>{ft}</p>" if ft else ""))
        if len(by.get(3, [])) == 1:
            cells.append(card(3, by[3][0]))
        elif by.get(3):
            inner = "".join(f'<div class="pp"><div class="faces">{faces(i)}</div><h3>{self.who(t, i)}</h3></div>' for i in by[3])
            cells.append(f'<div class="pod-c p3 two"><span class="medal"><i>3</i>{lbl[3]}</span>{inner}</div>')
        return f'<section class="sec"><h2>{L("Победители", "G‘oliblar", "Winners")}</h2><div class="pod">{"".join(cells)}</div></section>'

    def bracket(self, t, b):
        cols = "".join(f'<div><h3>{Le(*tr3(r["label"], ROUND3))}</h3><div class="rnd">{"".join(self.match(t, m) for m in r["matches"])}</div></div>' for r in b["rounds"])
        return f'<div class="brk">{cols}</div>'

    def brackets(self, t):
        bs = t.get("brackets") or []
        if not bs:
            return ""
        out = f'<section class="sec"><h2>{Le(*tr3(bs[0]["name"], BRACKET3))}</h2>{self.bracket(t, bs[0])}'
        for b in bs[1:]:
            out += f'<details class="sub"><summary>{Le(*tr3(b["name"], BRACKET3))}</summary>{self.bracket(t, b)}</details>'
        return out + "</section>"

    def groups(self, t):
        gs = t.get("groups") or []
        if not gs:
            return ""
        out, final = [], all(r.get("pts") for g in gs for r in g["rows"])  # pts — итоговая таблица американо по очкам
        for g in gs:
            rows = "".join(f'<tr><td class="n">{r.get("place") or k + 1}</td><td>{self.who(t, r["e"])}</td>'
                           f'<td class="v">{pts3(r["pts"]) if final else wins3(r.get("w") or 0)}</td></tr>' for k, r in enumerate(g["rows"]))
            out.append(f'<div class="grp"><h3>{Le(*tr3(g["name"], GROUP3))}</h3><table>{rows}</table></div>')
        return f'<section class="sec"><h2>{L("Итоги", "Natijalar", "Results") if final else L("Группы", "Guruhlar", "Groups")}</h2><div class="grps">{"".join(out)}</div></section>'

    @staticmethod
    def entered(t, upcoming):
        idx = list(range(len(t.get("entries") or [])))
        if not upcoming and (t.get("groups") or t.get("brackets")):  # после турнира — только те, кто сыграл
            played = {r["e"] for g in t.get("groups", []) for r in g["rows"]} | {m[k] for b in t.get("brackets", []) for r in b["rounds"] for m in r["matches"] for k in "ab"}
            idx = [i for i in idx if i in played]
        return idx

    def participants(self, t, upcoming):
        idx = self.entered(t, upcoming)
        if not idx:
            return ""
        unit = UNIT.get(t.get("unit"), UNIT["players"])
        n, lim = len(idx), t.get("limit")
        u3 = units3((lim or n) if upcoming else n, t.get("unit"))  # после турнира — сколько сыграло, а не лимит
        if upcoming:
            head = (L(f"Записались <small>{n} из {lim} {plural(lim, (unit[1], unit[2], unit[2]))}</small>", f"Yozilganlar <small>{n} / {u3[1]}</small>", f"Signed up <small>{n} of {u3[2]}</small>")
                    if lim else L(f"Записались <small>{u3[0]}</small>", f"Yozilganlar <small>{u3[1]}</small>", f"Signed up <small>{u3[2]}</small>"))
        else:
            head = L(f"Участники <small>{u3[0]}</small>", f"Ishtirokchilar <small>{u3[1]}</small>", f"Players <small>{u3[2]}</small>")
        items = "".join((f'<li><span class="n">{k + 1}</span>' if upcoming else "<li>") + f'<span class="fc">{self.fc(t, i)}</span><span>{self.who(t, i)}</span></li>'
                        for k, i in enumerate(idx))
        if upcoming and lim and lim > n and t.get("status") == "open" and (t.get("reg") or {}).get("url"):
            left = lim - n
            items += (f'<li class="free"><a href="{self.esc(t["reg"]["url"])}" rel="noopener">'
                      f'{L(f"Ещё {left} {plural(left, ("место", "места", "мест"))} →", f"Yana {left} ta o‘rin →", f"{left} more spot{"" if left == 1 else "s"} →")}</a></li>')
        return f'<section class="sec"><h2>{head}</h2><ul class="ppl">{items}</ul></section>'

    def facts(self, t):
        """Уровень и взнос — плашками под датой, как в карточке на главной: на телефоне цена видна до кнопки записи."""
        pills = [Le(*f(t[k])) for k, f in (("level", level3), ("fee", fee3)) if t.get(k)]
        return '<div class="facts">' + "".join(f'<span class="fact">{x}</span>' for x in pills) + "</div>" if pills else ""

    @staticmethod
    def reserve(t):
        """Мест нет, но запись открыта. Пара без напарника — свободное место для одного игрока, а не резерв."""
        e, lim = t.get("entries") or [], t.get("limit")
        half = t.get("unit") == "pairs" and any(len(x.get("p") or []) < 2 for x in e)
        return bool(t.get("status") == "open" and lim and len(e) >= lim and not half)

    def place(self, t):
        c = self.by_id.get(t.get("court") or "")
        if not c:
            return ""
        # venue (ручное поле): покрытие и тип корта турнира, как в t у корта, — hd, hi, hr… Без него — первое фото корта.
        ph = [x[2] for x in c.get("t", []) if len(x) > 2 and x[2] and x[0] + (x[1] or "") == t.get("venue")] or self.photos_of(c)
        img = f'<img src="/{ph[0]}"{alt3(*self.court3(c))} loading="lazy">' if ph else ""
        sub = [re.split(r"(?<=[.!?])\s", c.get(k) or c.get("dRu") or "")[0] for k in ("dRu", "dUz", "dEn")]
        return (f'<section class="sec"><h2>{L("Место", "Joy", "Venue")}</h2><a class="place" href="/courts/{c["id"]}/">{img}<div><h3>{Le(*self.court3(c))}</h3>'
                + (f'<p class="note">{Le(*sub)}</p>' if sub[0] else "") + "</div></a></section>")

    def faq(self, t):
        """Вопросы игрока перед турниром: первый запуск, жеребьевка, взнос, отказ, напарник, парковка.
        Вопрос выводится, только если на него есть точный ответ. Ответы организатора и ответы на вопросы читателей — поле faq: [[вопрос ×3], [ответ ×3]]."""
        items = []
        url, s = (t.get("reg") or {}).get("url") or "", dt(t["start"])
        playon, live = "playon.uz" in url, t.get("status") in ("open", "closed")
        if live and len(t["start"]) >= 16:
            a = [f"{s.day} {MON[s.month - 1]} в {s:%H:%M}.", f"{s.day}-{MON_UZ[s.month - 1]}, soat {s:%H:%M} da.", f"{s.day} {MON_EN[s.month - 1]} at {s:%H:%M}."]
            if playon:
                a = [a[0] + " Кто выходит на корт первым, видно после жеребьевки.", a[1] + " Kortga kim birinchi chiqishi qur’adan keyin ma’lum bo‘ladi.",
                     a[2] + " The draw shows who plays first."]
            items.append((("Когда первый запуск?", "Birinchi o‘yinlar qachon?", "When do the first matches start?"), a))
            if playon:
                d = s - timedelta(hours=1)
                link = lambda x: f'<a href="{self.esc(url)}" rel="noopener">{x}</a>'
                items.append((("Когда жеребьевка?", "Qur’a qachon?", "When is the draw?"),
                              (f"За час до начала, в {d:%H:%M}, если все места заняты. Сетка появится на {link('странице турнира')} в PlayOn.",
                               f"Barcha joylar band bo‘lsa, boshlanishidan bir soat oldin, {d:%H:%M} da. To‘r PlayOn’dagi {link('turnir sahifasida')} chiqadi.",
                               f"One hour before the start, at {d:%H:%M}, if all places are taken. The draw appears on the {link('tournament page')} on PlayOn.")))
        items += [(q, a) for q, a in t.get("faq") or []]
        if live and playon and t.get("fee") and t.get("pay"):
            rules = lambda x: f'<a href="https://playon.uz/reglament" rel="noopener">{x}</a>'
            c = t.get("contact") or {}
            who = lambda x: f'<a href="{self.esc(c["url"])}" rel="noopener">{x}</a>' if c.get("url") else x
            if t["pay"] == "org":
                pay = (f"{who('Организатору')} лично. В PlayOn платить не нужно.", f"Shaxsan {who('tashkilotchiga')}. PlayOn’da to‘lash shart emas.",
                       f"To the {who('organizer')} in person. You do not pay on PlayOn.")
                back = ("Да. Если вы уже отдали взнос, его возвращает организатор.", "Ha. Badalni bergan bo‘lsangiz, uni tashkilotchi qaytaradi.",
                        "Yes. If you have already paid, the organizer returns the fee.")
            else:
                pay = ("В PlayOn: взнос списывают с кошелька, когда вы записываетесь. Из листа ожидания деньги не списывают, пока вы не в основном составе.",
                       "PlayOn’da: yozilganingizda badal hamyondan yechiladi. Kutish ro‘yxatida turganingizda pul yechilmaydi.",
                       "On PlayOn: the fee comes from your wallet when you sign up. Players on the waiting list do not pay until they get a place.")
                back = (f"Да, не позднее чем за 24 часа до начала: взнос вернется на кошелек PlayOn. Позже — только через организатора. Так сказано в {rules('регламенте')}.",
                        f"Ha, boshlanishidan kamida 24 soat oldin: badal PlayOn hamyoniga qaytadi. Keyinroq — faqat tashkilotchi orqali. Bu {rules('reglamentda')} yozilgan.",
                        f"Yes, at least 24 hours before the start: the fee returns to your PlayOn wallet. Later, only through the organizer. See the {rules('rules')}.")
            items += [(("Куда оплатить взнос?", "Badalni qayerga to‘layman?", "Where do I pay the entry fee?"), pay),
                      (("Можно отказаться и вернуть взнос?", "Voz kechib, badalni qaytarib olsam bo‘ladimi?", "Can I withdraw and get the fee back?"), back)]
        if t.get("status") == "open" and playon and t.get("unit") == "pairs" and not self.reserve(t):
            items.append((("Нет напарника. Что делать?", "Sherigim yo‘q. Nima qilay?", "I have no partner. What can I do?"),
                          ("Оставьте заявку в списке «Ищут напарника» на странице турнира в PlayOn. Там видно, кто еще ищет пару.",
                           "PlayOn’dagi turnir sahifasida sherik izlayotganlar ro‘yxatiga ariza qoldiring. U yerda yana kim juft izlayotgani ko‘rinadi.",
                           "Add your request to the partner list on the tournament page on PlayOn. It shows who else needs a partner.")))
        if self.reserve(t):
            items.append((("Мест нет. Что дает резерв?", "Joy qolmagan. Zaxira nima beradi?", "The draw is full. What does the reserve list give me?"),
                          ("Если кто-то откажется, организатор возьмет игроков из резерва.", "Kimdir voz kechsa, tashkilotchi zaxiradagi o‘yinchilarni oladi.",
                           "If someone withdraws, the organizer takes players from the reserve list.")))
        if live and "parking" in ((self.by_id.get(t.get("court") or "") or {}).get("am") or []):
            items.append((("Есть ли парковка?", "Avtoturargoh bormi?", "Is there parking?"), ("Да, парковка есть.", "Ha, avtoturargoh bor.", "Yes, there is parking.")))
        level = t.get("level") or ""
        if live and "NTRP" in level:
            a = ["NTRP — шкала уровня любителей. 1.0 — новичок, 7.0 — профессионал.", "NTRP — havaskorlar darajasi shkalasi. 1.0 — yangi boshlovchi, 7.0 — professional.",
                 "NTRP is a scale of playing level. 1.0 is a beginner, 7.0 is a professional."]
            if "пары до" in level:
                x = level.split()[-1]
                a = [a[0] + f" «Пары до {x}» — сумма уровней двух игроков не больше {x}.", a[1] + f" «Juftlik {x} gacha» — ikki o‘yinchi darajasining yig‘indisi {x} dan oshmaydi.",
                     a[2] + f" “Pairs up to {x}” means that the levels of the two players add up to {x} at most."]
            a = [a[0] + " Свой уровень поможет определить тренер.", a[1] + " Darajangizni aniqlashga murabbiy yordam beradi.", a[2] + " A coach can help you find your level."]
            items.append((("Как узнать свой NTRP?", "NTRP darajamni qanday bilaman?", "How do I find my NTRP level?"), a))
        name = self.esc(f"{h1(t)}, {day(s)}")
        row = lambda i, q, a, cls="": (f'<div class="qa{cls}"><h3><button type="button" id="q{i}" aria-expanded="false" aria-controls="a{i}"><span>{L(*q)}</span><i aria-hidden="true"></i></button></h3>'
                                       f'<div class="qa-a" id="a{i}" role="region" aria-labelledby="q{i}"><div>{a}</div></div></div>')
        form = (f'<form class="rf-form" id="ask" action="{self.esc(self.REVIEW_URL)}" method="post" data-t="{t["id"]}" data-name="{name}">'
                f'<label><span>{L("Ваш вопрос о турнире", "Turnir haqida savolingiz", "Your question about the tournament")}</span><textarea name="text" required minlength="5" maxlength="1000" rows="3"></textarea></label>'
                f'<label><span>{L("Telegram или телефон для ответа, по желанию", "Javob uchun Telegram yoki telefon, xohishga ko‘ra", "Telegram or phone for the reply, optional")}</span>'
                '<input name="contact" maxlength="120" autocomplete="off" autocapitalize="off" spellcheck="false"></label>'
                '<input class="hp" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">'
                f'<button class="btn" type="submit">{L("Отправить", "Yuborish", "Send")}</button>'
                f'<p class="note rf-err" role="alert" hidden>{L("Не получилось отправить. Попробуйте еще раз чуть позже.", "Yuborib bo‘lmadi. Birozdan keyin qayta urinib ko‘ring.", "Couldn’t send. Please try again a little later.")}</p>'
                f'<p class="note">{L("Вопрос получит редакция Tennis Daily. Полезные ответы появятся на этой странице.", "Savolni Tennis Daily tahririyati oladi. Foydali javoblar shu sahifada chiqadi.", "The Tennis Daily editors get your question. Useful answers will appear on this page.")}</p></form>'
                f'<div class="ask-ok" hidden><p role="status" tabindex="-1">{L("Спасибо! Вопрос отправлен.", "Rahmat! Savol yuborildi.", "Thank you! Your question is sent.")}</p>'
                f'<button class="btn" type="button">{L("Задать еще вопрос", "Yana savol berish", "Ask another question")}</button></div>')
        rows = "".join(row(i, q, f"<p>{L(*a)}</p>") for i, (q, a) in enumerate(items))
        rows += row(len(items), ("Задать свой вопрос", "O‘z savolingizni berish", "Ask your own question"), form, " qa-ask")
        return (f'<section class="sec" id="faq"><h2>{L("Вопросы и ответы", "Savol-javob", "Questions and answers")}</h2>'
                f'<div class="faq">{rows}</div><script>{ASK_JS}</script></section>')

    def posts(self, t):
        items = [(p, self.post_t.get(p) or [self.post_titles[p]] * 3) for p in t.get("posts", []) if p in self.post_titles]
        if not items:
            return ""
        return f'<section class="sec"><h2>{L("Публикации", "Nashrlar", "Posts")}</h2><ul class="t-posts">' + "".join(
            f'<li><a href="/post/{p}/">{Le(*n)}</a></li>' for p, n in items) + "</ul></section>"

    def media(self, t):
        out = ""
        if t.get("videos"):
            out += f'<section class="sec"><h2>{L("Видео", "Video", "Videos")}</h2><div class="t-vid">' + "".join(
                f'<iframe src="https://www.youtube-nocookie.com/embed/{self.esc(v)}" title="Видео с турнира" loading="lazy" allowfullscreen></iframe>'
                for v in t["videos"]) + "</div></section>"
        ph = [p for p in t.get("photos") or [] if (self.ROOT / p).exists()]
        if ph:
            out += f'<section class="sec"><h2>{L("Фото", "Suratlar", "Photos")}</h2><div class="t-ph">' + "".join(
                f'<img src="/{self.esc(p)}"{alt3(*self.h1_3(t))} loading="lazy">' for p in ph) + "</div></section>"
        return out

    # ---------- страницы ----------
    def og(self, t, folder):
        cover = t.get("cover")
        if not cover or not (self.ROOT / cover).exists():
            return f"{self.SITE}img/og-site.jpg"
        with Image.open(self.ROOT / cover) as im:
            ImageOps.fit(im.convert("RGB"), (1200, 630)).save(folder / "preview.jpg", quality=84)
        return f"{self.SITE}tournaments/{t['id']}/preview.jpg"

    def date_line(self, t):
        s, e = dt(t.get("start")), dt(t.get("end"))
        d3 = day3(s)
        if e and len(t["start"]) == 10 and e.date() != s.date():  # несколько дней: «26 января — 2 февраля 2027»
            return L(f"{s.day} {MON[s.month - 1]} — {day(e)}", f"{d3[1]} — {e.day}-{MON_UZ[e.month - 1]}", f"{s.day} {MON_EN[s.month - 1]} – {day3(e)[2]}")
        txt = [f"{WD[s.weekday()]}, {d3[0]}", f"{d3[1]}, {WD_UZ[s.weekday()].lower()}", f"{WD_EN[s.weekday()]}, {d3[2]}"]
        if len(t["start"]) >= 16:
            tm = f", {s:%H:%M}" + (f"–{e:%H:%M}" if e and e.date() == s.date() else "")
            txt = [x + tm for x in txt]
        return L(*txt)

    def ld(self, t, url, image, upcoming):
        tz = lambda s: (s + ":00+05:00") if s and len(s) == 16 else s
        c = self.by_id.get(t.get("court") or "", {})
        d = {"@context": "https://schema.org", "@type": "SportsEvent", "name": h1(t), "url": url, "sport": "Tennis",
             "startDate": tz(t["start"]), "eventStatus": "https://schema.org/" + ("EventCancelled" if t.get("status") == "cancelled" else "EventScheduled"),
             "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "image": [image],
             "location": {"@type": "Place", "name": c.get("ru") or t.get("place"),
                          "address": {"@type": "PostalAddress", "addressLocality": t.get("city", "Ташкент"), "addressCountry": t.get("country", "UZ")}}}
        if t.get("end"):
            d["endDate"] = tz(t["end"])
        if c.get("ll"):
            d["location"]["geo"] = {"@type": "GeoCoordinates", "latitude": c["ll"][0], "longitude": c["ll"][1]}
        org = t.get("organizer") or {}
        if org.get("n"):
            d["organizer"] = {"@type": "Organization" if org.get("ph", "").startswith("img/") else "Person", "name": org["n"]}
        comp = [{"@type": "Person", "name": p["n"]} for i in self.entered(t, upcoming) for p in t["entries"][i]["p"]]
        if comp:
            d["competitor"] = comp
        price = re.match(r"([\d ]+) сум", t.get("fee") or "")
        if upcoming and (t.get("reg") or {}).get("url"):
            d["offers"] = {"@type": "Offer", "url": t["reg"]["url"], "priceCurrency": "UZS",
                           "availability": "https://schema.org/" + ("InStock" if t.get("status") == "open" else "SoldOut")}
            if price:
                d["offers"]["price"] = price.group(1).replace(" ", "")
        return ld_json(d)

    def description(self, t):
        s = dt(t["start"])
        c = self.by_id.get(t.get("court") or "", {})
        bits = [f"Турнир по теннису в {t.get('city_in', 'Ташкенте')}, {day(s)}" + (f", {c['ru']}" if c.get("ru") else "")]
        if t.get("level"):
            bits.append(t["level"])
        champs = [q["n"] for p in t.get("podium", []) if p["place"] == 1 for q in t["entries"][p["e"]]["p"]]
        if champs:
            bits.append(("Чемпионы — " if len(champs) > 1 else "Чемпион — ") + " и ".join(champs))
        elif self.is_upcoming(t):
            bits.append("Участники, условия и запись")
        return ". ".join(bits) + "."

    def page(self, t):
        e, ROOT, SITE = self.esc, self.ROOT, self.SITE
        folder = ROOT / "tournaments" / t["id"]
        folder.mkdir(parents=True, exist_ok=True)
        url = f"{SITE}tournaments/{t['id']}/"
        upcoming = self.is_upcoming(t)
        image = self.og(t, folder)
        s = dt(t["start"])
        hh, d3 = self.h1_3(t), day3(s)
        title = (f"{hh[0]}, {d3[0]} — теннисный турнир · Tennis Daily", f"{hh[1]}, {d3[1]} — tennis turniri · Tennis Daily",
                 f"{hh[2]}, {d3[2]} — tennis tournament · Tennis Daily")
        st, cls = STATUS.get(t.get("status"), ("", "")) if upcoming or t.get("status") in ("done", "cancelled", "doubt") else ("", "")
        if st:
            if self.reserve(t):
                st, cls = L(*STATUS3["reserve"]), ""
            else:
                st = L(*STATUS3[t["status"]])
        c = self.by_id.get(t.get("court") or "")
        org = t.get("organizer") or {}
        meta = [f"<span>{self.date_line(t)}</span>"]
        if c:
            meta.append(f'<a href="/courts/{c["id"]}/">{Le(*self.court3(c))}</a>')
        if org.get("n"):
            img = f'<img src="/{org["ph"]}"{alt3(*self.n3(org["n"]))}>' if org.get("ph") and (ROOT / org["ph"]).exists() else ""
            on = Le(*self.n3(org["n"]))
            tg = (t.get("contact") or {}).get("url")  # организатор-человек: ссылка на его Telegram стоит на имени
            name = (f'<a href="/clubs/{t["club"]}/">{on}</a>' if t.get("club") else
                    f'<a href="{e(tg)}" target="_blank" rel="noopener">{on}</a>' if tg else on)
            meta.append(f'<span class="t-org">{img}{name}</span>')
        cta = ""
        if upcoming:
            lim, n = t.get("limit"), len(t.get("entries") or [])
            unit = UNIT.get(t.get("unit"), UNIT["players"])
            if lim:
                label = L("Участники", "Ishtirokchilar", "Players") if t.get("unit") == "players" else L(unit[1].capitalize(), UNIT_UZ.get(t.get("unit"), "").capitalize() + "lar", UNIT_EN.get(t.get("unit"), ("", ""))[1].capitalize())
                cta += (f'<div class="t-fill"><div class="lbl"><span>{label}</span><span>{L(f"{n} из {lim}", f"{n} / {lim}", f"{n} of {lim}")}</span></div>'
                        f'<div class="bar2" aria-hidden="true"><i style="width:{min(100, round(100 * n / lim))}%"></i></div></div>')
            reg = t.get("reg") or {}
            if t.get("status") == "open" and reg.get("url"):
                # contact — запись лично у организатора (ручное поле: reg перезаписывает импорт)
                # отдельная ссылка у кнопки — только когда имя организатора уже ведет на страницу клуба
                ct = (t.get("contact") or {}) if t.get("club") else {}
                reserve = self.reserve(t)
                label = ["Записаться в резерв", "Zaxiraga yozilish", "Join the reserve list"] if reserve else ["Записаться", "Yozilish", "Sign up"]
                if ct.get("url") and t.get("src"):
                    sn = SRC[t["src"]["kind"]]
                    label = [label[0] + f" в {sn}", f"{sn} orqali " + label[1].lower(), label[2] + f" on {sn}"]
                label = L(*label)
                cl = ct.get("label") or "Организатор"
                dm = f'<a class="t-dm" href="{e(ct["url"])}" target="_blank" rel="noopener">{Le(cl, *CONTACT3.get(cl, (cl, cl)))}</a>' if ct.get("url") else ""
                cta += f'<div class="t-cta"><a class="btn{" btn-alt" if reserve else ""}" href="{e(reg["url"])}" rel="noopener">{label}</a>{dm}</div>'
            chk = []
            u = dt(reg.get("until"))
            if t.get("status") == "open" and u and u > self.now:
                chk.append((f"Заявки до {u.day} {MON[u.month - 1]}, {u:%H:%M}", f"Arizalar {u.day}-{MON_UZ[u.month - 1]}, {u:%H:%M} gacha",
                            f"Entries until {u.day} {MON_EN[u.month - 1]}, {u:%H:%M}"))
            ck = dt(t.get("checked"))
            if ck and t.get("src"):
                sn = SRC[t['src']['kind']]
                chk.append((f"сверено с {sn} {ck.day} {MON[ck.month - 1]} в {ck:%H:%M}", f"{sn} bilan {ck.day}-{MON_UZ[ck.month - 1]}, {ck:%H:%M} da solishtirildi",
                            f"checked against {sn} on {ck.day} {MON_EN[ck.month - 1]} at {ck:%H:%M}"))
            if chk:
                cta += f'<span class="chk">{L(*[" · ".join(x[i] for x in chk) for i in range(3)])}</span>'
        cover = t.get("cover")
        cover_html = ""
        poster = t.get("poster")  # афиша организатора: на странице целиком, дата уже на ней
        if poster and (ROOT / poster).exists():
            cover_html = f'<div class="t-cover t-poster"><img src="/{poster}"{alt3(*self.h1_3(t))}>{cover_logo.link(t) if poster == cover else ""}</div>'
        elif cover and (ROOT / cover).exists():
            cover_html = (f'<div class="t-cover{" t-wide" if t.get("cover_whole") or cover.endswith("-logo.webp") else ""}"><img src="/{cover}"{alt3(*self.h1_3(t))}><div class="t-date"><small>{self.wd2(s)}</small>'
                          f'<b>{s.day}</b><small>{self.mon3(s)}</small></div>{cover_logo.link(t)}</div>')
        about = f'<p class="about">{L(t["about"], t.get("about_uz") or t["about"], t.get("about_en") or t["about"])}</p>' if t.get("about") else ""
        src = ""
        if t.get("src") and (t.get("brackets") or t.get("entries")):
            a = f'<a href="{e(t["src"]["url"])}" rel="noopener">{SRC[t["src"]["kind"]]}</a>'
            br = bool(t.get("brackets"))
            src = '<p class="src">' + L(f'{"Сетка и счёт" if br else "Список участников"} — по {a}.',
                                        f'{"To‘r va hisob" if br else "Ishtirokchilar ro‘yxati"} — {a} ma’lumotlari bo‘yicha.',
                                        f'{"Draw and scores" if br else "Player list"} from {a}.') + "</p>"
        status = f'<span class="t-status {cls}">{st}</span>' if st else ""
        archive = f'<a href="/tournaments/archive/">{L("Архив", "Arxiv", "Archive")}</a> · '
        body = f"""
<p class="crumbs"><a href="/tournaments/">{L("Турниры", "Turnirlar", "Tournaments")}</a> · {"" if upcoming else archive}{L(*month3(s.month, s.year))}</p>
<div class="t-hero">
<div>
{status}
<h1>{Le(*hh)}</h1>
<p class="t-meta">{''.join(meta)}</p>
{self.facts(t)}{about}{cta}
</div>
{cover_html}
</div>
<div id="first"></div>
{self.podium(t)}{self.media(t)}{self.brackets(t)}{self.groups(t)}{self.participants(t, upcoming)}{self.place(t)}{self.faq(t) if upcoming else ""}{self.posts(t)}
{src}"""
        (folder / "index.html").write_text(self.head(title, self.description(t), url, image) + self.ld(t, url, image, upcoming) + FIRST
                                           + f"<style>{CSS}</style>\n</head>\n<body>\n<main class=\"prof\">\n{self.top}\n{body}\n{self.FOOT}\n</main>\n</body>\n</html>\n",
                                           encoding="utf-8")
        return url

    @staticmethod
    def wd2(s):
        return L(WD2[s.weekday()], WD2_UZ[s.weekday()], WD_EN[s.weekday()][:3])

    @staticmethod
    def mon3(s):
        return L(MON3[s.month - 1], MON3_UZ[s.month - 1], MON_EN[s.month - 1][:3])

    def card(self, t, logo=True):
        s = dt(t["start"])
        img = t.get("cover") if t.get("cover") and (self.ROOT / t["cover"]).exists() else None
        c = self.by_id.get(t.get("court") or "", {})
        place = self.court3(c) if c.get("ru") else (t.get("place"),) * 3 if t.get("place") not in (None, "", "Ташкент") else None
        lv = level3(t["level"]) if t.get("level") else None
        meta = [" · ".join(x[i] for x in (place, lv) if x) for i in range(3)]
        extra = ""
        if self.is_upcoming(t) and t.get("limit"):
            n, lim = len(t.get("entries") or []), t["limit"]
            extra = (f'<div class="t-fill"><div class="lbl"><span>{L("Записались", "Yozilganlar", "Signed up")}</span><span>{L(f"{n} из {lim}", f"{n} / {lim}", f"{n} of {lim}")}</span></div>'
                     f'<div class="bar2" aria-hidden="true"><i style="width:{min(100, round(100 * n / lim))}%"></i></div></div>')
        champs = [p["e"] for p in t.get("podium", []) if p["place"] == 1]
        if champs:
            extra = f'<p class="win"><span class="fc">{"".join(self.fc(t, i) for i in champs)}</span><span class="nm">{" / ".join(self.who(t, i) for i in champs)}</span></p>'
        cover = (f'<div class="cv"><img class="ph" src="/{img}"{alt3(*self.h1_3(t))} loading="lazy"><div class="t-date"><small>{self.wd2(s)}</small><b>{s.day}</b>'
                 f'<small>{self.mon3(s)}</small></div></div>') if img else ""
        start = f' data-start="{t["start"]}"' if self.is_upcoming(t) and "T" in t["start"] else ""
        if not start:
            e = (t.get("end") or t["start"])[:10]
            start = f' data-d="{t["start"][:10]}"' + (f' data-e="{e}"' if e > t["start"][:10] else "")
        lg = cover_logo.link(t) if logo and img else ""
        lg = f'<div class="cov-l">{lg}</div>' if lg else ""
        return f'<li{start}><a href="/tournaments/{t["id"]}/">{cover}<p class="meta">{Le(*meta)}</p><h3>{Le(*self.h1_3(t))}</h3>{extra}</a>{lg}</li>'

    def of_club(self, kid):
        """Турниры клуба для его страницы: ближайшие и прошедшие. Если прошедших больше шести, у заголовка есть выбор дат."""
        ts = [t for t in self.T if cover_logo.club_of(t) == kid]
        up = sorted([t for t in ts if self.is_upcoming(t)], key=lambda t: t["start"])
        past = sorted([t for t in ts if not self.is_upcoming(t) and t.get("status") not in ("cancelled", "doubt")], key=lambda t: t["start"], reverse=True)
        out = ""
        for name, cls, xs in ((("Ближайшие турниры", "Yaqin turnirlar", "Upcoming tournaments"), " t-up", up), (("Прошедшие турниры", "O‘tgan turnirlar", "Past tournaments"), "", past)):
            if xs:
                h2, pick = f'<h2 class="mon">{L(*name)}</h2>', xs is past and len(past) > 6
                out += (f'<div class="dp-row">{h2}{DATES}</div>' if pick else h2) + f'<ul class="t-list{cls}">{"".join(self.card(t, logo=False) for t in xs)}</ul>' + (DATES_JS if pick else "")
        return f"<style>{CSS}</style>\n{out}{HIDE_STARTED}" if out else ""

    def listing(self, path, ts, h1_l, lead, title, desc, blocks):
        """Страница-список: /tournaments/ — предстоящие, /tournaments/archive/ — прошедшие."""
        url = f"{self.SITE}{path}"
        folder = self.ROOT / path
        folder.mkdir(exist_ok=True)
        ld = {"@context": "https://schema.org", "@type": "ItemList", "name": desc, "url": url,
              "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{self.SITE}tournaments/{t['id']}/", "name": h1(t)}
                                  for i, t in enumerate(ts, 1)]}
        (folder / "index.html").write_text(
            self.head(title, desc, url, f"{self.SITE}img/og-site.jpg")
            + ld_json(ld)
            + f"<style>{CSS}</style>\n</head>\n<body>\n<main class=\"cat\">\n{self.top}\n{h1_l}\n"
            + f'<p class="lead">{lead}</p>\n' + blocks + f"\n{self.FOOT}\n</main>\n</body>\n</html>\n", encoding="utf-8")

    def landing(self):
        up = sorted([t for t in self.T if self.is_upcoming(t)], key=lambda t: t["start"])
        past = sorted([t for t in self.T if not self.is_upcoming(t) and t.get("status") not in ("cancelled", "doubt")], key=lambda t: t["start"], reverse=True)
        blocks = (f'<h2 class="mon">{L("Ближайшие", "Yaqin turnirlar", "Upcoming")}</h2><ul class="t-list t-up">{"".join(self.card(t) for t in up)}</ul>'
                  # начавшийся турнир уходит со страницы сам, как на главной
                  + HIDE_STARTED) if up else ""
        blocks += f'<p class="t-arch"><a href="/tournaments/archive/">{L("Архив турниров", "Turnirlar arxivi", "Tournament archive")} →</a></p>'
        self.listing("tournaments/", up, f"<h1>{L('Турниры', 'Turnirlar', 'Tournaments')}</h1>",
                     L("Ближайшие любительские турниры Узбекистана: запись, участники и свободные места.", "O‘zbekistondagi yaqin havaskorlar turnirlari: ro‘yxatga olish, ishtirokchilar va bo‘sh joylar.",
                       "Upcoming amateur tournaments in Uzbekistan: sign-up, players and open spots."),
                     ("Теннисные турниры в Узбекистане: расписание и запись · Tennis Daily", "O‘zbekistondagi tennis turnirlari: jadval va ro‘yxatga olish · Tennis Daily",
                      "Tennis tournaments in Uzbekistan: schedule and sign-up · Tennis Daily"),
                     "Ближайшие любительские теннисные турниры Узбекистана: запись, участники и свободные места.", blocks)
        months = {}
        for t in past:
            s = dt(t["start"])
            months.setdefault((s.year, s.month), []).append(t)
        blocks = DATES + "</div>" + "".join(f'<h2 class="mon">{L(*month3(m, y))}</h2><ul class="t-list">{"".join(self.card(t) for t in ts)}</ul>' for (y, m), ts in months.items()) + DATES_JS
        self.listing("tournaments/archive/", past,
                     f'<p class="crumbs"><a href="/tournaments/">{L("Турниры", "Turnirlar", "Tournaments")}</a></p>\n<div class="dp-head"><h1>{L("Архив турниров", "Turnirlar arxivi", "Tournament archive")}</h1>',
                     L("Прошедшие любительские турниры Узбекистана: участники, сетки, счёт и победители.", "O‘zbekistonda o‘tgan havaskorlar turnirlari: ishtirokchilar, to‘rlar, hisob va g‘oliblar.",
                       "Past amateur tournaments in Uzbekistan: players, draws, scores and winners."),
                     ("Архив теннисных турниров Узбекистана: сетки и победители · Tennis Daily", "O‘zbekiston tennis turnirlari arxivi: to‘rlar va g‘oliblar · Tennis Daily",
                      "Uzbekistan tennis tournament archive: draws and winners · Tennis Daily"),
                     "Прошедшие любительские теннисные турниры Узбекистана: участники, сетки, счёт и победители.", blocks)

    @staticmethod
    def who_plays(t):
        """Слова для поиска: «турниры для мужчин», «микст», «парный турнир»."""
        n = t["title"].lower()
        out = []
        if "мужск" in n:
            out.append("мужчин мужчины мужской men erkaklar")
        if "женск" in n:
            out.append("женщин женщины женский women ayollar")
        if "микст" in n or "смешан" in n:
            out.append("микст смешанный смешанные mixed aralash miksti")
        if t.get("unit") == "pairs":
            out.append("парный пары doubles juftlik")
        return " ".join(out)

    def search(self):
        out = []
        for t in self.T:
            if t.get("status") in ("cancelled", "doubt"):
                continue
            s = dt(t["start"])
            c = self.by_id.get(t.get("court") or "", {})
            names = " ".join(p["n"] for e in t.get("entries", []) for p in e["p"])
            d3, c3 = day3(s), self.court3(c) if c.get("ru") else None
            out.append({"url": f"/tournaments/{t['id']}/", "n": list(self.h1_3(t)), "s": [d3[i] + (f" · {c3[i]}" if c3 else "") for i in range(3)], "img": "/" + t["cover"] if t.get("cover") else "",
                        "t": t["start"][:10],
                        "k": f"турнир турниры turnir tournament {self.who_plays(t)} {t.get('level') or ''} {(t.get('organizer') or {}).get('n', '')} {names}"})
        return out


def build(ctx):
    """Пишет страницы; возвращает (адреса для sitemap.xml, записи для search.json, пункты для /sitemap/)."""
    p = Pages(ctx)
    urls = [f"{p.SITE}tournaments/", f"{p.SITE}tournaments/archive/"] + [p.page(t) for t in p.T]
    p.landing()
    sm = [("/tournaments/", ("Ближайшие турниры", "Yaqin turnirlar", "Upcoming tournaments")),
          ("/tournaments/archive/", ("Архив турниров", "Turnirlar arxivi", "Tournament archive"))] + [
        (f"/tournaments/{t['id']}/", tuple(f"{h}, {d}" for h, d in zip(p.h1_3(t), day3(dt(t["start"]))))) for t in p.T]
    return urls, p.search(), sm
