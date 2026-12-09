"""Страницы турниров /tournaments/<id>/ и архив /tournaments/ из tournaments.json.

Вызывает build_courts_json.py (build(...)); данные пишет scripts/tournament_import.py.
Пустые блоки не выводятся: нет сетки — нет «Плей-офф», нет фото — нет галереи.
"""
import json
import re
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageOps

MON = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MON_NOM = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
MON3 = ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
WD = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
WD2 = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
# «… в Меридиане»: заголовок «Мужские пары · Меридиан» на странице читается как фраза
LOC = {"meridian": "Меридиане", "olympic-reserve": "РТШОР", "uchqun": "Учкуне", "olympic-village": "Олимпийском городке", "humson": "Хумсоне"}
STATUS = {"open": ("Идёт запись", "live"), "closed": ("Запись закрыта", ""), "done": ("Завершён", "")}
UNIT = {"pairs": ("пара", "пары", "пар"), "players": ("игрок", "игрока", "игроков"), "teams": ("команда", "команды", "команд")}
SRC = {"playon": "PlayOn", "matchball": "MatchBall"}
TZ = timezone(timedelta(hours=5))

CSS = """
.crumbs{margin:28px 0 0;font-size:15px;color:var(--muted)}.crumbs a{color:var(--muted);text-decoration:none}.crumbs a:hover{color:var(--clay)}
.t-hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:40px;align-items:center;margin:16px 0 0}
.t-hero h1{margin:12px 0}.t-meta{display:flex;flex-wrap:wrap;align-items:center;gap:4px 16px;color:var(--muted);margin:0 0 20px}
.t-meta a{color:var(--ink)}.t-org{display:inline-flex;align-items:center;gap:8px}.t-org img{width:28px;height:28px;border-radius:50%;object-fit:cover}
.t-status{display:inline-block;padding:4px 12px;border-radius:999px;background:var(--soft);font-size:14px;font-weight:600;color:var(--ink)}
.t-status.live{background:#E1ECE4;color:var(--court)}
.t-cover{position:relative}.t-cover img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-img);background:var(--soft)}
.t-date{position:absolute;left:16px;top:16px;display:grid;place-items:center;min-width:72px;padding:8px 10px;border-radius:14px;background:#fff;box-shadow:0 2px 10px #0002;line-height:1.1;color:var(--ink)}
.t-date b{font:500 34px/1 'Literata',Georgia,serif}.t-date small{color:var(--muted);font-size:13px}
.t-fill{max-width:440px;margin:0 0 20px}.t-fill .lbl{display:flex;justify-content:space-between;font-size:15px;margin-bottom:6px}
.t-fill .bar2{height:8px;border-radius:99px;background:var(--line);overflow:hidden}.t-fill .bar2 i{display:block;height:100%;background:var(--court)}
.t-cta{display:flex;flex-wrap:wrap;align-items:center;gap:12px 20px}.t-cta .btn{min-height:56px;padding:0 28px;font-size:18px}
.t-dm{font-weight:600;color:var(--court);text-decoration:none}.t-dm::after{content:' →'}
.chk{display:block;margin-top:12px;font-size:14px;color:var(--muted)}
.sec{margin:72px 0 0}.sec>h2{margin:0 0 20px;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}.sec>h2 small{font:400 16px 'Golos Text',sans-serif;color:var(--muted)}
.about{max-width:760px;font-size:18px;margin:0 0 20px}
.pod{display:grid;grid-template-columns:1fr 1.25fr 1fr;gap:24px;align-items:end}
.pod-c{text-align:center;padding:28px 16px 24px;border-radius:var(--r-img);background:var(--soft)}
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
.mt{border:1px solid var(--line);border-radius:var(--r-inner);overflow:hidden;background:#fff}
.mt div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;padding:8px 12px;font-size:15px}
.mt div+div{border-top:1px solid var(--line)}.mt .w{font-weight:600}.mt div:not(.w){color:var(--muted)}
.mt b{font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap}.mt b span+span{margin-left:8px}.mt sup{font-size:11px;color:var(--muted);font-weight:400;margin-left:1px}
.sub{margin:32px 0 0}.sub>summary{cursor:pointer;width:max-content;max-width:100%;font-weight:600;color:var(--court);list-style:none;min-height:44px;display:flex;align-items:center}.sub>summary::-webkit-details-marker{display:none}.sub>summary::after{content:' ↓';white-space:pre}.sub[open]>summary::after{content:' ↑'}.sub>summary:hover{color:var(--clay)}.sub .brk{margin-top:12px}
.grps{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:24px}
.grp table{width:100%;border-collapse:collapse;font-size:15px}.grp td{padding:8px 0;border-top:1px solid var(--line)}.grp td.n{width:24px;color:var(--muted);font-variant-numeric:tabular-nums}.grp td.v{text-align:right;font-variant-numeric:tabular-nums;color:var(--muted);white-space:nowrap;padding-left:12px}
.ppl{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.ppl li{display:flex;align-items:center;gap:12px;padding:12px;border-radius:var(--r-inner);background:var(--soft);min-width:0}
.fc{display:flex;flex:none}.ppl .fc>*{width:44px;height:44px;border-radius:50%;border:2px solid var(--soft);object-fit:cover;background:#fff;display:grid;place-items:center;font:600 14px 'Golos Text',sans-serif;color:var(--muted)}
.ppl .fc>*+*{margin-left:-12px}.ppl li>span:last-child{font-size:15px;line-height:1.3;min-width:0}
.ppl li.free{background:none;border:1px dashed #C9C9C3;justify-content:center}
.ppl li.free a{font-weight:600;color:var(--court);text-decoration:none}.ppl li.free a:hover{color:var(--clay)}
.ppl .n{flex:none;width:18px;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.place{display:grid;grid-template-columns:240px minmax(0,1fr);gap:24px;align-items:center;color:inherit;text-decoration:none}
.place img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:var(--r-inner);background:var(--soft)}.place:hover h3{color:var(--court)}.place p{margin:0}
.t-posts{list-style:none;padding:0;margin:0}.t-posts li{padding:10px 0;border-top:1px solid var(--line)}
.t-vid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}.t-vid iframe{width:100%;aspect-ratio:16/9;border:0;border-radius:var(--r-inner)}
.t-ph{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}.t-ph img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-inner)}
.src{margin:40px 0 0;font-size:14px;color:var(--muted)}
.t-list{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px 32px}
.t-list a{display:block;color:inherit;text-decoration:none}.t-list a:hover h3{color:var(--court)}
.t-list .cv{position:relative}
.t-list .t-date{min-width:56px;padding:6px 8px;left:12px;top:12px}.t-list .t-date b{font-size:24px}
.t-list .meta{margin:12px 0 4px;color:var(--muted);font-size:15px}
.t-list .win{display:flex;align-items:center;gap:10px;margin:10px 0 0;font-size:15px}
.t-list .win .fc>*{width:32px;height:32px;border-radius:50%;border:2px solid #fff;object-fit:cover;background:var(--soft);display:grid;place-items:center;font:600 11px 'Golos Text',sans-serif;color:var(--muted);box-shadow:0 0 0 1.5px #B89B5E}
.t-list .win .fc>*+*{margin-left:-8px}
.t-list .t-fill{margin:10px 0 0}
.mon{margin:56px 0 20px}
@media(max-width:900px){.t-hero{grid-template-columns:1fr;gap:20px}.t-cover{order:-1}.ppl{grid-template-columns:repeat(2,minmax(0,1fr))}.t-list{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.pod{grid-template-columns:1fr}.pod-c.p1{order:-1}.ppl{grid-template-columns:1fr}.place{grid-template-columns:1fr}.t-list{grid-template-columns:1fr}.face{width:80px;height:80px}.p1 .face{width:104px;height:104px}.sec{margin-top:56px}.t-cover img{aspect-ratio:16/10}}
"""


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


class Pages:
    def __init__(self, ctx):
        self.__dict__.update(ctx)  # ROOT, SITE, esc, head, TOP, NAV, FOOT, by_id, photos_of
        f = self.ROOT / "tournaments.json"
        self.db = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"tournaments": []}
        self.T = [t for t in self.db["tournaments"] if t.get("status") != "cancelled" and t.get("start")]
        self.now = datetime.now(TZ).replace(tzinfo=None)
        self.post_titles = {}
        for page in (self.ROOT / "post").glob("post-*/index.html"):
            m = re.search(r"<h1>(.*?)</h1>", page.read_text(encoding="utf-8"), re.S)
            if m:
                self.post_titles[page.parent.name] = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        nav = self.NAV.replace(' aria-current="page" href="/courts/"', ' href="/courts/"').replace(
            '<a href="/tournaments/">Турниры</a>', '<a aria-current="page" href="/tournaments/">Турниры</a>')
        self.top = self.TOP.replace("{NAV}", nav)

    # ---------- кусочки ----------
    def face(self, p, cls="face"):
        if p.get("ph") and (self.ROOT / p["ph"]).exists():
            return f'<img class="{cls}" src="/{p["ph"]}" alt="{self.esc(p["n"])}" loading="lazy">'
        return f'<b class="{cls}" title="{self.esc(p["n"])}">{initials(p["n"])}</b>'

    def who(self, t, i, sep=" / "):
        return sep.join(self.esc(p["n"]) for p in t["entries"][i]["p"])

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
        txt = "Финал " + ", ".join(f"{a}:{b}" for a, b in sets)
        tb = [x for x in m["s"] if len(x) == 4]
        if tb:
            a, b = (tb[-1][2], tb[-1][3]) if w == 0 else (tb[-1][3], tb[-1][2])
            txt += f", тай-брейк {a}:{b}"
        return txt

    # ---------- блоки ----------
    def podium(self, t):
        by = {}
        for p in t.get("podium") or []:
            by.setdefault(p["place"], []).append(p["e"])
        if 1 not in by:
            return ""
        pairs = t.get("unit") == "pairs"
        lbl = {1: "Чемпионы" if pairs else "Чемпион", 2: "Финалисты" if pairs else "Финалист", 3: "Третье место"}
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
        return f'<section class="sec"><h2>Победители</h2><div class="pod">{"".join(cells)}</div></section>'

    def bracket(self, t, b):
        cols = "".join(f'<div><h3>{self.esc(r["label"])}</h3><div class="rnd">{"".join(self.match(t, m) for m in r["matches"])}</div></div>' for r in b["rounds"])
        return f'<div class="brk">{cols}</div>'

    def brackets(self, t):
        bs = t.get("brackets") or []
        if not bs:
            return ""
        out = f'<section class="sec"><h2>{self.esc(bs[0]["name"])}</h2>{self.bracket(t, bs[0])}'
        for b in bs[1:]:
            out += f'<details class="sub"><summary>{self.esc(b["name"])}</summary>{self.bracket(t, b)}</details>'
        return out + "</section>"

    def groups(self, t):
        gs = t.get("groups") or []
        if not gs:
            return ""
        out = []
        for g in gs:
            rows = "".join(f'<tr><td class="n">{r.get("place") or k + 1}</td><td>{self.who(t, r["e"])}</td>'
                           f'<td class="v">{r.get("w") or 0} {plural(r.get("w") or 0, ("победа", "победы", "побед"))}</td></tr>' for k, r in enumerate(g["rows"]))
            out.append(f'<div class="grp"><h3>{self.esc(g["name"])}</h3><table>{rows}</table></div>')
        return f'<section class="sec"><h2>Группы</h2><div class="grps">{"".join(out)}</div></section>'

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
        if upcoming:
            head = f"Записались <small>{n} из {lim} {plural(lim, unit)}</small>" if lim else f"Записались <small>{n} {plural(n, unit)}</small>"
        else:
            head = f"Участники <small>{n} {plural(n, unit)}</small>"
        items = "".join((f'<li><span class="n">{k + 1}</span>' if upcoming else "<li>") + f'<span class="fc">{self.fc(t, i)}</span><span>{self.who(t, i)}</span></li>'
                        for k, i in enumerate(idx))
        if upcoming and lim and lim > n and t.get("status") == "open" and (t.get("reg") or {}).get("url"):
            left = lim - n
            items += f'<li class="free"><a href="{self.esc(t["reg"]["url"])}" rel="noopener">Ещё {left} {plural(left, ("место", "места", "мест"))} →</a></li>'
        return f'<section class="sec"><h2>{head}</h2><ul class="ppl">{items}</ul></section>'

    def facts(self, t):
        rows = [(a, self.esc(t[k])) for a, k in (("Уровень", "level"), ("Взнос", "fee")) if t.get(k)]
        if not rows:
            return ""
        return '<section class="sec"><h2>Условия</h2><dl>' + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in rows) + "</dl></section>"

    def place(self, t):
        c = self.by_id.get(t.get("court") or "")
        if not c:
            return ""
        ph = self.photos_of(c)
        img = f'<img src="/{ph[0]}" alt="" loading="lazy">' if ph else ""
        sub = re.split(r"(?<=[.!?])\s", c.get("dRu") or "")[0]
        return (f'<section class="sec"><h2>Место</h2><a class="place" href="/courts/{c["id"]}/">{img}<div><h3>{self.esc(c.get("ru"))}</h3>'
                + (f'<p class="note">{self.esc(sub)}</p>' if sub else "") + "</div></a></section>")

    def posts(self, t):
        items = [(p, self.post_titles[p]) for p in t.get("posts", []) if p in self.post_titles]
        if not items:
            return ""
        return '<section class="sec"><h2>Публикации</h2><ul class="t-posts">' + "".join(
            f'<li><a href="/post/{p}/">{self.esc(n)}</a></li>' for p, n in items) + "</ul></section>"

    def media(self, t):
        out = ""
        if t.get("videos"):
            out += '<section class="sec"><h2>Видео</h2><div class="t-vid">' + "".join(
                f'<iframe src="https://www.youtube-nocookie.com/embed/{self.esc(v)}" title="Видео с турнира" loading="lazy" allowfullscreen></iframe>'
                for v in t["videos"]) + "</div></section>"
        ph = [p for p in t.get("photos") or [] if (self.ROOT / p).exists()]
        if ph:
            out += '<section class="sec"><h2>Фото</h2><div class="t-ph">' + "".join(
                f'<img src="/{self.esc(p)}" alt="{self.esc(h1(t))}" loading="lazy">' for p in ph) + "</div></section>"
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
        txt = f"{WD[s.weekday()]}, {day(s)}"
        if len(t["start"]) >= 16:
            txt += f", {s:%H:%M}" + (f"–{e:%H:%M}" if e and e.date() == s.date() else "")
        return txt

    def ld(self, t, url, image, upcoming):
        tz = lambda s: (s + ":00+05:00") if s and len(s) == 16 else s
        c = self.by_id.get(t.get("court") or "", {})
        d = {"@context": "https://schema.org", "@type": "SportsEvent", "name": h1(t), "url": url, "sport": "Tennis",
             "startDate": tz(t["start"]), "eventStatus": "https://schema.org/EventScheduled",
             "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "image": [image],
             "location": {"@type": "Place", "name": c.get("ru") or t.get("place"),
                          "address": {"@type": "PostalAddress", "addressLocality": "Ташкент", "addressCountry": "UZ"}}}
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
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

    def description(self, t):
        s = dt(t["start"])
        c = self.by_id.get(t.get("court") or "", {})
        bits = [f"Турнир по теннису в Ташкенте, {day(s)}" + (f", {c['ru']}" if c.get("ru") else "")]
        if t.get("level"):
            bits.append(t["level"])
        champ = next((p["e"] for p in t.get("podium", []) if p["place"] == 1), None)
        if champ is not None:
            bits.append(("Чемпионы — " if t.get("unit") == "pairs" else "Чемпион — ") + " и ".join(p["n"] for p in t["entries"][champ]["p"]))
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
        title = f"{h1(t)}, {day(s)} — теннисный турнир · Tennis Daily"
        st, cls = STATUS.get(t.get("status"), ("", "")) if upcoming or t.get("status") == "done" else ("", "")
        c = self.by_id.get(t.get("court") or "")
        org = t.get("organizer") or {}
        meta = [f"<span>{self.date_line(t)}</span>"]
        if c:
            meta.append(f'<a href="/courts/{c["id"]}/">{e(c.get("ru"))}</a>')
        if org.get("n"):
            img = f'<img src="/{org["ph"]}" alt="">' if org.get("ph") and (ROOT / org["ph"]).exists() else ""
            name = f'<a href="/clubs/{t["club"]}/">{e(org["n"])}</a>' if t.get("club") else e(org["n"])
            meta.append(f'<span class="t-org">{img}{name}</span>')
        cta = ""
        if upcoming:
            lim, n = t.get("limit"), len(t.get("entries") or [])
            unit = UNIT.get(t.get("unit"), UNIT["players"])
            if lim:
                label = "Участники" if t.get("unit") == "players" else unit[1].capitalize()
                cta += (f'<div class="t-fill"><div class="lbl"><span>{label}</span><span>{n} из {lim}</span></div>'
                        f'<div class="bar2" aria-hidden="true"><i style="width:{min(100, round(100 * n / lim))}%"></i></div></div>')
            reg = t.get("reg") or {}
            if t.get("status") == "open" and reg.get("url"):
                # contact — запись лично у организатора (ручное поле: reg перезаписывает импорт)
                ct = t.get("contact") or {}
                label = "Записаться в резерв" if lim and n >= lim else "Записаться"
                if ct.get("url") and t.get("src"):
                    label += f' в {SRC[t["src"]["kind"]]}'
                dm = f'<a class="t-dm" href="{e(ct["url"])}" target="_blank" rel="noopener">{e(ct.get("label") or "Организатор")}</a>' if ct.get("url") else ""
                cta += f'<div class="t-cta"><a class="btn" href="{e(reg["url"])}" rel="noopener">{label}</a>{dm}</div>'
            chk = []
            u = dt(reg.get("until"))
            if t.get("status") == "open" and u and u > self.now:
                chk.append(f"Заявки до {u.day} {MON[u.month - 1]}, {u:%H:%M}")
            ck = dt(t.get("checked"))
            if ck and t.get("src"):
                chk.append(f"сверено с {SRC[t['src']['kind']]} {ck.day} {MON[ck.month - 1]} в {ck:%H:%M}")
            if chk:
                cta += f'<span class="chk">{" · ".join(chk)}</span>'
        cover = t.get("cover")
        cover_html = ""
        if cover and (ROOT / cover).exists():
            cover_html = (f'<div class="t-cover"><img src="/{cover}" alt="{e(h1(t))}"><div class="t-date"><small>{WD2[s.weekday()]}</small>'
                          f'<b>{s.day}</b><small>{MON3[s.month - 1]}</small></div></div>')
        about = f'<p class="about">{t["about"]}</p>' if t.get("about") else ""
        src = ""
        if t.get("src") and (t.get("brackets") or t.get("entries")):
            src = (f'<p class="src">{"Сетка и счёт" if t.get("brackets") else "Список участников"} — по '
                   f'<a href="{e(t["src"]["url"])}" rel="noopener">{SRC[t["src"]["kind"]]}</a>.</p>')
        status = f'<span class="t-status {cls}">{st}</span>' if st else ""
        body = f"""
<p class="crumbs"><a href="/tournaments/">Турниры</a> · {MON_NOM[s.month - 1]} {s.year}</p>
<div class="t-hero">
<div>
{status}
<h1>{e(h1(t))}</h1>
<p class="t-meta">{''.join(meta)}</p>
{about}{cta}
</div>
{cover_html}
</div>
{self.podium(t)}{self.media(t)}{self.brackets(t)}{self.groups(t)}{self.participants(t, upcoming)}{self.facts(t)}{self.place(t)}{self.posts(t)}
{src}"""
        (folder / "index.html").write_text(self.head(title, self.description(t), url, image) + self.ld(t, url, image, upcoming)
                                           + f"<style>{CSS}</style>\n</head>\n<body>\n<main>\n{self.top}\n{body}\n{self.FOOT}\n</main>\n</body>\n</html>\n",
                                           encoding="utf-8")
        return url

    def card(self, t):
        s = dt(t["start"])
        img = t.get("cover") if t.get("cover") and (self.ROOT / t["cover"]).exists() else None
        c = self.by_id.get(t.get("court") or "", {})
        meta = " · ".join(x for x in (c.get("ru") or t.get("place"), t.get("level")) if x)
        extra = ""
        if self.is_upcoming(t) and t.get("limit"):
            n, lim = len(t.get("entries") or []), t["limit"]
            extra = (f'<div class="t-fill"><div class="lbl"><span>Записались</span><span>{n} из {lim}</span></div>'
                     f'<div class="bar2" aria-hidden="true"><i style="width:{min(100, round(100 * n / lim))}%"></i></div></div>')
        champ = next((p["e"] for p in t.get("podium", []) if p["place"] == 1), None)
        if champ is not None:
            extra = f'<p class="win"><span class="fc">{self.fc(t, champ)}</span>{self.who(t, champ)}</p>'
        cover = (f'<div class="cv"><img class="ph" src="/{img}" alt="" loading="lazy"><div class="t-date"><small>{WD2[s.weekday()]}</small><b>{s.day}</b>'
                 f'<small>{MON3[s.month - 1]}</small></div></div>') if img else ""
        return f'<li><a href="/tournaments/{t["id"]}/">{cover}<p class="meta">{self.esc(meta)}</p><h3>{self.esc(h1(t))}</h3>{extra}</a></li>'

    def landing(self):
        up = sorted([t for t in self.T if self.is_upcoming(t)], key=lambda t: t["start"])
        past = sorted([t for t in self.T if not self.is_upcoming(t) and t.get("status") == "done"], key=lambda t: t["start"], reverse=True)
        blocks = f'<h2 class="mon">Ближайшие</h2><ul class="t-list">{"".join(self.card(t) for t in up)}</ul>' if up else ""
        months = {}
        for t in past:
            s = dt(t["start"])
            months.setdefault((s.year, s.month), []).append(t)
        for (y, m), ts in months.items():
            blocks += f'<h2 class="mon">{MON_NOM[m - 1]} {y}</h2><ul class="t-list">{"".join(self.card(t) for t in ts)}</ul>'
        url = f"{self.SITE}tournaments/"
        folder = self.ROOT / "tournaments"
        folder.mkdir(exist_ok=True)
        ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Любительские турниры по теннису в Ташкенте", "url": url,
              "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{self.SITE}tournaments/{t['id']}/", "name": h1(t)}
                                  for i, t in enumerate(up + past, 1)]}
        (folder / "index.html").write_text(
            self.head("Теннисные турниры в Ташкенте: запись, сетки и победители · Tennis Daily",
                      "Любительские теннисные турниры Ташкента: запись, участники, сетки, счёт и победители.", url, f"{self.SITE}img/og-site.jpg")
            + '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
            + f"<style>{CSS}</style>\n</head>\n<body>\n<main>\n{self.top}\n<h1>Турниры</h1>\n"
            + '<p class="lead">Любительские турниры Ташкента: запись, участники, сетки, счёт и победители.</p>\n'
            + blocks + f"\n{self.FOOT}\n</main>\n</body>\n</html>\n", encoding="utf-8")

    def search(self):
        out = []
        for t in self.T:
            s = dt(t["start"])
            c = self.by_id.get(t.get("court") or "", {})
            names = " ".join(p["n"] for e in t.get("entries", []) for p in e["p"])
            d = day(s) + (f" · {c['ru']}" if c.get("ru") else "")
            out.append({"url": f"/tournaments/{t['id']}/", "n": [h1(t)] * 3, "s": [d] * 3, "img": "/" + t["cover"] if t.get("cover") else "",
                        "k": f"турнир турниры turnir tournament {t.get('level') or ''} {(t.get('organizer') or {}).get('n', '')} {names}"})
        return out


def build(ctx):
    """Пишет страницы; возвращает (адреса для sitemap.xml, записи для search.json, пункты для /sitemap/)."""
    p = Pages(ctx)
    urls = [f"{p.SITE}tournaments/"] + [p.page(t) for t in p.T]
    p.landing()
    sm = [("/tournaments/", "Все турниры")] + [(f"/tournaments/{t['id']}/", f"{h1(t)}, {day(dt(t['start']))}") for t in p.T]
    return urls, p.search(), sm
