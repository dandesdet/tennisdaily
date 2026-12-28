#!/usr/bin/env python3
"""Турнир с MatchBall или PlayOn → запись в tournaments.json (страницы собирает build_courts_json.py).

Запуск из корня репозитория:
  python3 scripts/tournament_import.py <id> https://kz-matchball-app.onrender.com/t/517
  python3 scripts/tournament_import.py <id> https://playon.uz/tournaments/<код>
  python3 scripts/tournament_import.py --discover   # найти новые турниры в текущем списке PlayOn (без записи)
  python3 scripts/tournament_import.py --all        # обновить все незавершённые записи с источником
  python3 scripts/tournament_import.py --photos     # только подобрать фото участникам

<id> — адрес страницы /tournaments/<id>/, латиница и дефисы: meridian-doubles-2026-12-13.
Импорт обновляет только поля из источника (AUTO): даты, взнос, лимит, запись, участников, группы, сетки, призёров.
Название, текст, корт, организатора, фото и видео пишем руками — повторный импорт их не трогает.
Поле "keep": ["start", ...] защищает и автоматические поля от перезаписи.
Имена: "aliases" в tournaments.json ({"как в источнике": "Имя Фамилия"}), потом совпадение с именами на сайте
и в tennis-base (как scripts/avatars.py), потом транслитерация латиницы.
Фото: av/ на сайте → tennis-base (нужны opencv-python и ~/Downloads/tennis-base) → аватар из источника.
Решения по людям — в av/people.json, как у avatars.py: "skip" — не ставить фото (чужое, ребёнок, нет лица).
Турниры MatchBall с is_test или is_draft не импортируются. Телефоны организаторов не сохраняются.
"""
import difflib
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
DATA = ROOT / "tournaments.json"
MB_API = "https://api.matchball.kz/api/v2/tournaments/"
TZ = timezone(timedelta(hours=5))
AUTO = {"src", "start", "end", "fee", "pay", "limit", "unit", "reg", "status", "count", "entries", "groups", "brackets", "podium", "place"}
UA = {"User-Agent": "Mozilla/5.0 (tournament import)", "Accept": "application/json, text/html"}


def get(url, raw=False):
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
    return data if raw else data.decode("utf-8")


def now():
    return datetime.now(TZ).strftime("%Y-%m-%dT%H:%M")


# ---------- имена ----------
CYR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ',
               'a b v g d e yo j z i y k l m n o p r s t u f x s ch sh sh _ i _ e yu ya o q g h'.split()))


def latin(s):
    return ''.join(CYR.get(c, c) for c in s.lower()).replace('_', '')


def key(name):
    """Как avatars.key: одно и то же имя латиницей и кириллицей, в любом порядке слов, даёт один ключ."""
    s = re.sub(r'[^a-z ]', '', latin(name).replace("'", "").replace("‘", "").replace("ʻ", ""))
    for a, b in (('kh', 'x'), ('dj', 'j'), ('zh', 'j'), ('ts', 's'), ('ye', 'e'), ('yo', 'o'),
                 ('yu', 'u'), ('ya', 'a'), ('iy', 'i'), ('y', 'i'), ('ii', 'i'), ('h', 'x')):
        s = s.replace(a, b)
    return ' '.join(sorted(s.split()))


LAT = [("o'", "у"), ("o‘", "у"), ("oʻ", "у"), ("g'", "г"), ("g‘", "г"), ("gʻ", "г"), ("sh", "ш"), ("ch", "ч"), ("kh", "х"),
       ("zh", "ж"), ("dj", "дж"), ("ts", "ц"), ("ya", "я"), ("yu", "ю"), ("yo", "е"), ("ye", "е"), ("a", "а"), ("b", "б"),
       ("v", "в"), ("g", "г"), ("d", "д"), ("e", "е"), ("j", "ж"), ("z", "з"), ("i", "и"), ("y", "й"), ("k", "к"), ("l", "л"),
       ("m", "м"), ("n", "н"), ("o", "о"), ("p", "п"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("f", "ф"), ("x", "х"),
       ("h", "х"), ("q", "к"), ("w", "в"), ("c", "к"), ("'", ""), ("‘", ""), ("ʻ", "")]


def translit(w):
    out, s = "", w.lower()
    while s:
        for a, b in LAT:
            if s.startswith(a):
                out, s = out + b, s[len(a):]
                break
        else:
            out, s = out + s[0], s[1:]
    out = out.replace("ии", "ий")
    return out[:1].upper() + out[1:]


def cap(w):
    return "-".join(x[:1].upper() + x[1:].lower() for x in w.split("-"))


class Names:
    """Имя из источника («Фамилия Имя», латиница или кириллица) → «Имя Фамилия», как на сайте."""

    def __init__(self, db):
        self.aliases = db.get("aliases", {})
        self.known = {}
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        for n in re.findall(r'class="a"[^>]*title="([^"]+)"', html):
            self.known.setdefault(key(n), n)
        for block in re.findall(r'<span class="f"><span data-ru>([^<]+)</span>', html):  # призёры в карточках итогов
            for n in re.split(r" / | · |, |: ", block):
                if re.fullmatch(r"[А-ЯЁ][а-яё]+ [А-ЯЁ][а-яё\-]+", n.strip()):
                    self.known.setdefault(key(n.strip()), n.strip())
        self.site = dict(self.known)  # написание с сайта — для нечёткого совпадения
        for t in db["tournaments"]:
            for e in t.get("entries", []):
                for p in e["p"]:
                    if not re.search(r"[A-Za-z]", p["n"]):
                        self.known.setdefault(key(p["n"]), p["n"])
        try:
            from avatars import load_base
            by_id, edits, names, *_ = load_base()
            for k, ids in names.items():
                for i in ids:
                    p, ed = by_id.get(i, {}), edits.get(i, {})
                    full = (ed.get("name") or f"{p.get('first', '')} {p.get('last', '')}").strip()
                    if re.fullmatch(r"[А-ЯЁа-яёҚқҒғҲҳЎў]+ [А-ЯЁа-яёҚқҒғҲҳЎў\-]+", full):
                        self.known.setdefault(key(full), " ".join(cap(w) for w in full.split()))
        except Exception:  # нет tennis-base или opencv — обходимся именами сайта
            pass

    def __call__(self, raw):
        out = self.convert(re.sub(r"\s+", " ", raw).strip())
        return self.aliases.get(out, out)  # псевдоним можно задать и по готовому имени

    def convert(self, raw):
        if raw in self.aliases:
            return self.aliases[raw]
        if key(raw) in self.known:
            return self.known[key(raw)]
        k = key(raw)
        close = difflib.get_close_matches(k, list(self.site), n=2, cutoff=0.86)
        if len(close) == 1 or (len(close) == 2 and difflib.SequenceMatcher(None, k, close[0]).ratio() - difflib.SequenceMatcher(None, k, close[1]).ratio() > .05):
            return self.site[close[0]]  # «Мумтожонов» → «Мумтозхонов», как на сайте
        w = raw.split(" ")
        if len(w) == 2:  # в источниках «Фамилия Имя»
            w = [w[1], w[0]]
        return " ".join(translit(x) if re.search(r"[A-Za-z]", x) else cap(x) for x in w)


# ---------- данные ----------
def load():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding="utf-8"))
    return {"aliases": {}, "tournaments": []}


def save(db):
    db["tournaments"].sort(key=lambda t: t.get("start") or "", reverse=True)
    DATA.write_text(json.dumps(db, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def entry_index(entries, people):
    """people: [(имя, аватар)] → индекс записи в entries (одна пара — одна запись)."""
    want = sorted(n for n, _ in people)
    for i, e in enumerate(entries):
        if sorted(p["n"] for p in e["p"]) == want:
            for n, av in people:
                p = next(p for p in e["p"] if p["n"] == n)
                if av and not p.get("av"):
                    p["av"] = av
            return i
    entries.append({"p": [{"n": n, **({"av": av} if av else {})} for n, av in people]})
    return len(entries) - 1


def score(sets):
    out = []
    for a, b, ta, tb in sets:
        if a is None or b is None or a == "" or b == "":
            continue
        row = [int(a), int(b)]
        if ta is not None and tb is not None:
            row += [int(ta), int(tb)]
        out.append(row)
    return out


def podium_from(rounds):
    """Призёры по сетке на выбывание: финал — 1 и 2; третье — победитель матча за третье место,
    а если его не играли — оба проигравших полуфиналиста."""
    third = next((r["matches"][0] for r in rounds if r["label"] == "Матч за третье место"), None)
    rounds = [r for r in rounds if r["label"] != "Матч за третье место"]
    if not rounds or rounds[-1]["label"] != "Финал" or rounds[-1]["matches"][0].get("w") is None:
        return []
    f = rounds[-1]["matches"][0]
    win = lambda m: m["a"] if m["w"] == 0 else m["b"]
    lose = lambda m: m["b"] if m["w"] == 0 else m["a"]
    pod = [{"place": 1, "e": win(f)}, {"place": 2, "e": lose(f)}]
    if third and third.get("w") is not None:
        pod.append({"place": 3, "e": win(third)})
    elif len(rounds) > 1:
        pod += [{"place": 3, "e": lose(m)} for m in rounds[-2]["matches"] if m.get("w") is not None]
    return pod


# ---------- MatchBall ----------
STAGE = {"round-2": "Полуфиналы", "round-4": "1/4 финала", "round-8": "1/8 финала", "round-16": "1/16 финала", "round-32": "1/32 финала"}
BRACKET = {"main": "Плей-офф", "masters": "Плей-офф", "futures": "Фьючерс"}


def matchball(mid, names):
    t = json.loads(get(f"{MB_API}{mid}?lang=ru"))["data"]["tournament"]
    li = {}
    for c in (26, 25):
        for x in json.loads(get(f"{MB_API}?city_id={c}&lang=ru"))["data"]:
            if x["id"] == int(mid):
                li = x
    if li.get("is_test") or li.get("is_draft"):
        raise SystemExit(f"MatchBall {mid}: тестовый или черновик — не публикуем")
    duo = (t.get("tournament_type") or {}).get("duo")
    entries, by_duo = [], {}
    src = {"kind": "matchball", "id": int(mid), "url": f"https://kz-matchball-app.onrender.com/t/{mid}"}

    def split(p):
        parts = [x.strip() for x in p["display_name"].split("/")]
        avs = [p.get("avatar_1") or "", p.get("avatar_2") or ""]
        return [(names(n), avs[j] if j < 2 else "") for j, n in enumerate(parts)]

    for p in json.loads(get(f"{MB_API}{mid}/participants/summary?lang=ru"))["data"]:
        if p.get("canceled_at"):
            continue
        by_duo[p.get("duo_id") or p.get("participant_id")] = entry_index(entries, split(p))
    count = len(entries)

    def people_of(o):
        if not o:
            return None
        if "first_client" in o:
            return [(names(f'{c["last_name"]} {c["first_name"]}'), c.get("avatar") or "") for c in (o["first_client"], o["second_client"]) if c]
        if "first_name" in o:
            return [(names(f'{o["last_name"]} {o["first_name"]}'), o.get("avatar") or "")]
        return None

    def ref(m, side):
        did = m.get(f"player{side}_duo_id") or m.get(f"player{side}_participant_id")
        if did in by_duo:
            return by_duo[did]
        ppl = people_of(m.get(f"duo{side}") or m.get(f"player{side}"))
        if not ppl:
            return None
        by_duo[did] = entry_index(entries, ppl)
        return by_duo[did]

    def mt(m):
        a, b = ref(m, 1), ref(m, 2)
        if a is None or b is None:
            return None
        x = {"a": a, "b": b, "s": score([(s["player1_score"], s["player2_score"], s["player1_tiebreak"], s["player2_tiebreak"]) for s in m.get("sets") or []])}
        win = m.get("winner_duo_id") or m.get("winner_participant_id")
        if win:
            x["w"] = 0 if win == (m.get("player1_duo_id") or m.get("player1_participant_id")) else 1
        if m.get("player1_retired") or m.get("player2_retired"):
            x["ret"] = True
        return x

    groups = []
    if t.get("has_groups"):
        for k, gr in enumerate(json.loads(get(f"{MB_API}{mid}/groups?lang=ru"))["data"].get("groups") or []):
            rows = []
            for p in gr["participants"]:
                i = entry_index(entries, split(p))
                by_duo.setdefault(p.get("duo_id") or p.get("participant_id"), i)
                rows.append({"e": i, "place": p.get("place"), "w": p.get("wins"), "g": [p.get("games_won"), p.get("games_total")]})
            groups.append({"name": f"Группа {chr(65 + k)}", "rows": sorted(rows, key=lambda r: r["place"] or 99),
                           "matches": [x for x in (mt(m) for m in gr.get("matches") or []) if x]})
    brackets = []
    if "1" in (json.loads(get(f"{MB_API}{mid}/brackets?lang=ru"))["data"].get("places") or []):
        for bt in ("main", "masters", "futures"):
            b = json.loads(get(f"{MB_API}{mid}/bracket?place=1&bracket_type={bt}&lang=ru"))
            stages = {}
            for m in (b.get("left") or []) + (b.get("right") or []):
                stages.setdefault(m["stage"], []).append(m)
            rounds = [{"label": STAGE.get(s, s), "matches": [x for x in map(mt, v) if x]}
                      for s, v in sorted(stages.items(), key=lambda kv: -int(re.sub(r"\D", "", kv[0]) or 0))]
            for k, label in (("finalMatch", "Финал"), ("thirdPlaceMatch", "Матч за третье место")):
                m = b.get(k) and mt(b[k])
                if m:
                    rounds.append({"label": label, "matches": [m]})
            rounds = [r for r in rounds if r["matches"]]
            if rounds:
                brackets.append({"name": BRACKET[bt], "rounds": rounds})
    if len(brackets) > 1 and brackets[0]["name"] == "Плей-офф":
        brackets[0]["name"] = "Мастерс"  # рядом с «Фьючерсом» главная сетка называется по-своему
    podium = []
    try:
        res = json.loads(get(f"{MB_API}{mid}/results?lang=ru")).get("results") or []
    except Exception:
        res = []
    for r in res[:1]:  # первая — главная сетка
        for p in r["places"]:
            if p["place"] and p["place"] <= 3:
                ppl = [(names(x["fullname"]), x.get("avatar") or "") for x in p.get("players") or []] or [(names(p["fullname"]), p.get("avatar") or "")]
                podium.append({"place": p["place"], "e": entry_index(entries, ppl)})
    if not podium and brackets:
        podium = podium_from(brackets[0]["rounds"])
    sched = re.search(r"(\d{1,2}:\d\d)\s*[–—-]\s*(\d{1,2}:\d\d)", t.get("tournament_schedule") or "")
    d = t.get("tournament_start_date")
    st = (li.get("start") or "").replace(" ", "T")[:16] or (f"{d}T{sched.group(1).zfill(5)}" if sched else d)
    en = (li.get("end") or "").replace(" ", "T")[:16] or (f"{t.get('tournament_end_date') or d}T{sched.group(2).zfill(5)}" if sched else None)
    price = t.get("price")
    return {
        "src": src, "start": st, "end": en, "count": count,
        "unit": "teams" if t.get("is_team_tournament") else "pairs" if duo else "players", "limit": t.get("number_of_players"),
        "fee": (f"{price:,}".replace(",", " ") + (" сум с игрока" if duo else " сум")) if price else None,
        "place": (t.get("sport_complex") or {}).get("name"),
        "reg": {"url": src["url"], "until": (t.get("application_deadline") or "").replace(" ", "T")[:16] or None},
        "status": {4: "done", 5: "cancelled"}.get(t.get("status"), "open" if t.get("status") == 1 else "closed"),
        "entries": entries, "groups": groups, "brackets": brackets, "podium": podium,
        "_title": t.get("name") or "", "_organizer": names((t.get("organizer") or {}).get("full_name") or ""),
    }


# ---------- PlayOn ----------
PLAYON_LIST = "https://playon.uz/tournaments"


def playon_id(url):
    parsed = urlsplit(url)
    if parsed.netloc and parsed.netloc.lower() != "playon.uz":
        return None
    match = re.fullmatch(r"/tournaments/([a-z0-9]{20,})/?", parsed.path)
    return match.group(1) if match else None


class PlayOnListing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            tid = playon_id(dict(attrs).get("href", ""))
            if tid:
                self.ids.add(tid)


def playon_listing(html):
    listing = PlayOnListing()
    listing.feed(html)
    total = re.search(r">Предстоящие</span>\s*<span[^>]*>(\d+)</span>", html)
    if not total or int(total.group(1)) != len(listing.ids):
        raise ValueError("PlayOn: не удалось сверить полный список предстоящих турниров")
    return listing.ids


def discover_playon(db, names):
    ids = playon_listing(get(PLAYON_LIST))
    known = {playon_id((t.get("src") or {}).get("url") or "") for t in db["tournaments"]}
    print(f"PlayOn: {len(ids)} предстоящих, {len(ids - known)} отсутствуют в tournaments.json")
    for tid in sorted(ids - known):
        url = f"{PLAYON_LIST}/{tid}"
        data = playon(url, names)
        if not data["start"] or not data["_title"]:
            raise ValueError(f"PlayOn: не удалось прочитать турнир {url}")
        print(f"{data['start']} · {data['_title']} · {data['place']} · {data['status']} · "
              f"{data['count']}/{data['limit']} {data['unit']} · резерв: {data['_waitlist']} · {url}")


def playon_rsc(url):
    s = get(url)
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', s, re.S)
    return "".join(c.encode().decode("unicode_escape", "ignore") for c in chunks).encode("latin-1", "ignore").decode("utf-8", "ignore")


def playon(url, names):
    tid = playon_id(url)
    if not tid:
        raise ValueError(f"PlayOn: неверная ссылка на турнир {url}")
    url = f"{PLAYON_LIST}/{tid}"
    t = playon_rsc(url)
    dec = json.JSONDecoder()
    i = t.find('{"@context":"https://schema.org","@type":"SportsEvent"')
    ld = dec.raw_decode(t, i)[0] if i >= 0 else {}
    avatar = {}
    for m in re.finditer(r'"src":"(/api/uploads/avatars/[^"]+)","alt":"([^"]+)"', t):
        avatar.setdefault(names(m.group(2)), "https://playon.uz" + m.group(1))
    entries = []
    for p in ld.get("performer") or []:
        entry_index(entries, [(names(n), avatar.get(names(n), "")) for n in (x.strip() for x in p["name"].split("/"))])
    side = lambda s: [(names(p["full"]), "https://playon.uz" + p["avatarUrl"] if p.get("avatarUrl") else avatar.get(names(p["full"]), "")) for p in s["players"]]
    brackets = []
    for m in re.finditer(r'"rounds":\[', t):
        try:
            rounds = dec.raw_decode(t, m.start() + len('"rounds":'))[0]
        except ValueError:
            continue
        if not rounds or not isinstance(rounds[0], dict) or not rounds[0].get("matches"):
            continue
        kind = rounds[0]["matches"][0].get("bracket")
        out = []
        for r in rounds:
            ms = []
            for x in r["matches"]:
                if not (x.get("a") or {}).get("players") or not (x.get("b") or {}).get("players"):
                    continue
                if "место группы" in json.dumps([x["a"]["players"], x["b"]["players"]], ensure_ascii=False).lower():
                    continue  # до конца групп PlayOn ставит в сетку «A: 1-е место группы» вместо игроков
                mm = {"a": entry_index(entries, side(x["a"])), "b": entry_index(entries, side(x["b"])),
                      "s": score([(s["a"], s["b"], s.get("tbA"), s.get("tbB")) for s in x["a"].get("sets") or []])}
                if x["a"].get("won"):
                    mm["w"] = 0
                elif x["b"].get("won"):
                    mm["w"] = 1
                ms.append(mm)
            if ms:
                out.append({"label": {"1/2": "Полуфиналы", "1/4": "1/4 финала", "1/8": "1/8 финала"}.get(r.get("label"), r.get("label") or ""), "matches": ms})
        if out:
            brackets.append({"name": "Плей-офф" if kind == "MAIN" else "Утешительная сетка", "rounds": out})
    # Матч за третье место PlayOn показывает отдельно, под основной сеткой
    if brackets and brackets[0]["name"] == "Плей-офф":
        for m in re.finditer(r'"className":"mt-3 lg:max-w-sm","children":\["\$","\$L[0-9a-f]+",null,', t):
            try:
                x = dec.raw_decode(t, m.end())[0]
            except ValueError:
                continue
            if not (x.get("a") or {}).get("players") or not (x.get("b") or {}).get("players"):
                continue
            mm = {"a": entry_index(entries, side(x["a"])), "b": entry_index(entries, side(x["b"])),
                  "s": score([(s["a"], s["b"], s.get("tbA"), s.get("tbB")) for s in x["a"].get("sets") or []])}
            if x["a"].get("won") or x["b"].get("won"):
                mm["w"] = 0 if x["a"].get("won") else 1
            brackets[0]["rounds"].append({"label": "Матч за третье место", "matches": [mm]})
            break
    cnt = re.search(r"Участники · (\d+)(?:(?:/| из )(\d+))?( пар)?", t)
    waitlist = re.search(r'Лист ожидания · (\d+)', t)
    org = re.search(r'"children":"Организатор: ([^"]+)"', t)
    offer = ld.get("offers") or {}
    doubles = bool(entries) and all(len(e["p"]) == 2 for e in entries)
    status = "open" if offer.get("availability", "").endswith("InStock") else "closed"
    fin = [r for b in brackets[:1] for r in b["rounds"] if r["label"] == "Финал"]
    if fin and fin[0]["matches"][0].get("w") is not None:
        status = "done"
    if ld.get("eventStatus", "").endswith("EventCancelled"):
        status = "cancelled"
    price = int(float(offer["price"])) if offer.get("price") else None
    return {
        "src": {"kind": "playon", "url": url},
        "start": (ld.get("startDate") or "")[:16] or None, "end": (ld.get("endDate") or "")[:16] or None,
        "unit": "pairs" if doubles else "players",
        # парный турнир с записью по одному: лимит в парах, участники поодиночке — считаем игроков
        "limit": int(cnt.group(2)) * (2 if cnt.group(3) and not doubles else 1) if cnt and cnt.group(2) else None,
        "count": int(cnt.group(1)) if cnt else len(entries),
        "fee": (f"{price:,}".replace(",", " ") + (" сум за пару" if doubles else " сум")) if price else None,
        # кому платят взнос: org — организатору лично, app — в PlayOn
        "pay": ("org" if '"children":[" · ","организатору лично"]' in t else "app") if price else None,
        "place": (ld.get("location") or {}).get("name"),
        "reg": {"url": url},
        "status": status, "entries": entries, "groups": [], "brackets": brackets,
        "podium": podium_from(brackets[0]["rounds"]) if brackets and brackets[0]["name"] == "Плей-офф" else [],
        "_title": ld.get("name") or "", "_organizer": names(org.group(1)) if org else "",
        "_waitlist": int(waitlist.group(1)) if waitlist else 0,
    }


# ---------- фото ----------
def slug_name(name):
    first, last = name.split()[0], name.split()[-1]
    path = f'av/{re.sub("[^a-z]", "", latin(last).replace("x", "kh"))}.webp'
    if (ROOT / path).exists():
        path = path.replace(".webp", f'-{re.sub("[^a-z]", "", latin(first).replace("x", "kh"))}.webp')
    return path


def photos(db):
    """Участникам без фото: av/ сайта → tennis-base → аватар источника. Возвращает имена без фото."""
    from PIL import Image
    manual = json.loads((ROOT / "av/people.json").read_text(encoding="utf-8")) if (ROOT / "av/people.json").exists() else {}
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    have = {k: s for s, k in re.findall(r'<img class="a" src="(av/[^"]+)" alt="[^"]*"[^>]*? title="([^"]+)"', html)}
    for t in db["tournaments"]:
        for e in t.get("entries", []):
            for p in e["p"]:
                if p.get("ph"):
                    have.setdefault(p["n"], p["ph"])
    try:
        import avatars as A
        base = A.load_base()
    except Exception as ex:
        raise SystemExit(f"Для фото нужны opencv-python и tennis-base: {ex}")
    by_id, edits, names, picks, own, covers = base
    missing, review, tried = set(), [], set()
    for t in db["tournaments"]:
        for e in t.get("entries", []):
            for p in e["p"]:
                n = p["n"]
                if p.get("ph") or manual.get(n) == "skip":
                    continue
                if n in have:
                    p["ph"] = have[n]
                    continue
                if n in tried:
                    continue
                tried.add(n)
                img = None
                ids = A.find(n, manual, names, picks, edits) if len(n.split()) >= 2 else []
                if len(ids) == 1:
                    for s in A.sources(ids[0], by_id, edits, own, covers):
                        try:
                            if isinstance(s, dict):
                                img = A.region(s)
                            else:
                                im = A.read(s)
                                img = A.face_crop(im)[0] if im is not None else None
                        except Exception:
                            img = None
                        if img:
                            break
                if img is None and p.get("av"):
                    try:
                        import cv2
                        import numpy as np
                        raw = Image.open(BytesIO(get(p["av"], raw=True))).convert("RGB")
                        img = A.face_crop(cv2.cvtColor(np.array(raw), cv2.COLOR_RGB2BGR))[0]
                    except Exception:
                        img = None
                if img is None:
                    missing.add(n)
                    continue
                path = slug_name(n)
                img.save(ROOT / path, "WEBP", quality=86)
                p["ph"] = have[n] = path
                review.append(img)
                print(f"ФОТО  {n} → {path}")
    for t in db["tournaments"]:  # тот же человек в других турнирах
        for e in t.get("entries", []):
            for p in e["p"]:
                if not p.get("ph") and p["n"] in have and manual.get(p["n"]) != "skip":
                    p["ph"] = have[p["n"]]
    if review:
        sheet = Image.new("RGB", (192 * min(len(review), 12), 192 * ((len(review) + 11) // 12)), "white")
        for k, im in enumerate(review):
            sheet.paste(im, (192 * (k % 12), 192 * (k // 12)))
        sheet.save(ROOT / "av/review.jpg", quality=85)
        print("Проверьте лица глазами: av/review.jpg (в гит не добавлять), порядок — как строки ФОТО")
    return sorted(missing - set(have))


def upsert(db, tid, data):
    rec = next((t for t in db["tournaments"] if t["id"] == tid), None)
    if rec is None:
        rec = {"id": tid}
        db["tournaments"].append(rec)
    keep = set(rec.get("keep", []))
    ph = {p["n"]: p["ph"] for e in rec.get("entries", []) for p in e["p"] if p.get("ph")}
    for e in data.get("entries", []):  # фото уже есть: не сохранять его второй раз под новым именем
        for p in e["p"]:
            if p["n"] in ph:
                p.setdefault("ph", ph[p["n"]])
    for k, v in data.items():
        if k in AUTO and k not in keep and (v not in (None, [], "") or k not in rec):
            rec[k] = v
    rec.setdefault("title", re.sub(r"[^\w\s«»—–\-.,:№/()]", "", data.get("_title", "")).strip() or tid)
    if data.get("_organizer"):
        rec.setdefault("organizer", {"n": data["_organizer"]})
    rec["checked"] = now()
    return rec


def run(tid, url, db, names):
    if "matchball" in url:
        data = matchball(re.search(r"(\d+)/?$", url).group(1), names)
    elif "playon.uz" in url:
        data = playon(url, names)
    else:
        raise SystemExit("Нужна ссылка MatchBall (…/t/<номер>) или PlayOn (playon.uz/tournaments/…)")
    rec = upsert(db, tid, data)
    print(f"{tid}: {rec['status']}, записей {len(rec['entries'])}, сеток {len(rec['brackets'])}, групп {len(rec['groups'])}, призёров {len(rec['podium'])}")


def main():
    db = load()
    names = Names(db)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--discover" in sys.argv:
        discover_playon(db, names)
        return
    if "--all" in sys.argv:
        for t in list(db["tournaments"]):
            if t.get("src") and (t.get("status") != "done" or "--force" in sys.argv):
                run(t["id"], t["src"]["url"], db, names)
    elif len(args) == 2:
        if not re.fullmatch(r"[a-z0-9-]{3,60}", args[0]):
            raise SystemExit("id: латиница, цифры и дефисы")
        run(args[0], args[1], db, names)
    elif "--photos" not in sys.argv:
        raise SystemExit(__doc__)
    save(db)
    if "--no-photos" not in sys.argv:
        missing = photos(db)
        save(db)
        if missing:
            print("Нет фото (попросить у пользователя или поискать в круге общения):\n  " + "\n  ".join(missing))


if __name__ == "__main__":
    main()
