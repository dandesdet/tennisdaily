#!/usr/bin/env python3
"""Проверка перед пушем. Запуск из корня репозитория: python3 scripts/precheck.py

Ловит то, что нельзя публиковать: битые обложки YouTube, отсутствующие локальные файлы,
источник (.via) без логотипа, tg/teaser.txt в одном пуше с правками сайта,
в tg/teaser.txt — голый @ник, который Telegram превратит в чужую или битую ссылку.
Код выхода 1 — есть ошибки, каждая печатается строкой.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).parent))
import fast_images  # noqa: E402
import live_covers  # noqa: E402
from youtube_new import broken_covers  # noqa: E402


def missing_files(site):
    refs = set(re.findall(r'(?:src|href|poster)="([^"#?:]+\.(?:webp|jpg|jpeg|png|svg|gif|mp4|js|css))"', site))
    return sorted(r for r in refs if not Path(r.lstrip('/')).exists())


def via_without_logo(site):
    return [m.group(0)[:80] for m in re.finditer(r'<span class="via">(?!\s*<img)[^<]*', site)]


def search_stale(site):
    """search.json (site search) and sitemap/ are built by build_courts_json.py; a new post must reach them."""
    import json
    p = Path('search.json')
    if not p.exists():
        return ['search.json отсутствует']
    have = {x['id'] for x in json.loads(p.read_text(encoding='utf-8'))['posts']}
    posts = set(re.findall(r'<article\b[^>]*\bid="(post-[a-z0-9-]+)"[^>]*\bdata-d=', site))
    return sorted(posts - have)


def teaser_mixed():
    out = subprocess.run(['git', 'diff', '--name-only', 'origin/main...HEAD'],
                         capture_output=True, text=True).stdout.split()
    return 'tg/teaser.txt' in out and len(out) > 1


def teaser_bad_mentions():
    """Telegram сам делает ссылкой любой голый @ник и обрывает его на точке: «@tens.court.club» станет
    ссылкой на несуществующего @tens. Ники не из Telegram (Instagram и др.) пишем только внутри <a href>."""
    p = Path('tg/teaser.txt')
    if not p.exists():
        return []
    text = re.sub(r'<a\b[^>]*>.*?</a>', '', p.read_text(encoding='utf-8'), flags=re.S)
    bad = []
    for m in re.finditer(r'(?<![\w/])@([A-Za-z0-9_]+)((?:\.[A-Za-z0-9_]+)*)', text):
        if m.group(2) or not 5 <= len(m.group(1)) <= 32:
            bad.append(m.group(0))
    return bad


def coach_social_proof(site):
    """Пост или хайлайт в соцсети не доказывает регалию тренера: [текст](instagram…) в COACHES запрещен. Контакты лежат в links."""
    i = site.index('COACHES = [')
    return sorted(set(re.findall(r'\[[^\[\]]+\]\(https?://(?:www\.)?(?:instagram\.com|facebook\.com|t\.me|tiktok\.com)/[^)]*\)', site[i:site.index('\n];', i)])))


def empty_alts(site):
    """Картинка без alt. Исключения: окно просмотра (alt ставит скрипт) и размытая копия фото под карточкой тренера."""
    bad = [m for m in re.findall(r'<img\b[^>]*>', site) if not re.search(r'\balt="[^"]', m) and 'src=' in m and 'coach-fill' not in m]
    return [m[:110] for m in bad]


def without_added(site):
    """Клуб или тренер без added (дата появления на сайте): по ней главная показывает самых новых."""
    out = []
    for name in ('CLUBS', 'COACHES'):
        i = site.index(f'const {name} = [')
        out += re.findall(r"\n\s*\{\s*id:\s*'([\w-]+)',(?! added:'\d{4}-\d\d-\d\d)", site[i:site.index('\n];', i)])
    return out


def video_without_shade(site):
    return re.findall(r'<article class="vid wide" id="([^"]+)"(?![^>]*--shade:)', site)


def ticker_without_until(site):
    """Строка о турнире без итогов уходит из бегущей ленты сама: data-until анонса — начало турнира, строки «играют» — полночь после него."""
    start = {t['id']: t['start'] for t in json.loads(Path('tournaments.json').read_text(encoding='utf-8'))['tournaments'] if t.get('status') != 'done'}
    now = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()[:16]
    nav = re.search(r'<nav class="ticker".*?</nav>', site, re.S)
    links = re.findall(r'<a href="/tournaments/([^"/]+)/"(?: data-until="([^"]*)")?', nav.group(0) if nav else '')
    return [i for i, until in links if i in start and (len(until) != 16 or start[i] > now and not until.startswith(start[i]))]



def cards_outside(site):
    """С главной сначала внутрь сайта: карточка турнира со своей страницей не ведет наружу (cover_logo.inside_first)."""
    return [i for i, c in re.findall(r'<article class="ev" id="([^"]+)"(.*?)</article>', site, re.S)
            if 'class="ph-link" href="/tournaments/' in c and re.search(r'<a (?:class="(?:cta|dm|cov-logo)"[^>]*? )?href="https?:', c)]



def news_errors(site):
    """News has its own page, with the original sources restored there."""
    errors = []
    for pid, card in re.findall(r'<article class="nw" id="(post-[a-z0-9-]+)"[^>]*>(.*?)</article>', site, re.S):
        if re.search(r'<a\b[^>]*\shref="(?:https?://|tel:|mailto:)', card):
            errors.append(f"NEWS outside\t{pid}: run scripts/build_courts_json.py")
        if f'<h3 data-ru><a href="/post/{pid}/">' not in card:
            errors.append(f"NEWS missing link\t{pid}: run scripts/build_courts_json.py")
        path = Path('post') / pid / 'index.html'
        page = path.read_text(encoding='utf-8') if path.exists() else ''
        if '<article class="news-article">' not in page or 'location.replace(to)' in page:
            errors.append(f"NEWS missing full page\t{pid}: run scripts/build_courts_json.py")
        for url in set(re.findall(r'data-news-href="([^"]+)"', card)):
            if not re.search(r'\shref="' + re.escape(url) + r'"', page):
                errors.append(f"NEWS missing source\t{pid}: {url}")
    return errors

def dead_links():
    """Ссылки в никуда: нет страницы или якоря, закрытая группа Telegram, страница турнира ведет на переадресацию к самой себе."""
    pages = {str(p): p.read_text(encoding="utf-8") for p in Path(".").rglob("*.html") if not p.parts[0].startswith(".")}
    ids, bad = {}, set()
    for page, s in pages.items():
        here = "/" + page.removesuffix("index.html")
        for href in re.findall(r'<a\b[^>]*?\shref="([^"]*)"', re.sub(r"<script.*?</script>|<!--.*?-->", "", s, flags=re.S)):
            if "t.me/c/" in href:
                bad.add(f"{here} -> {href}: закрытая группа, посторонним не откроется")
            u = urlsplit(urljoin("https://tennisdaily.uz" + here, unescape(href)))
            if u.netloc != "tennisdaily.uz":
                continue
            path = unquote(u.path).lstrip("/")
            path += "index.html" if not path or path.endswith("/") else ""
            if not Path(path).exists():
                bad.add(f"{here} -> {href}: нет страницы")
            elif u.fragment and u.fragment != "add-coach" and path in pages:  # #add-coach открывает скрипт
                if path not in ids:
                    ids[path] = set(re.findall(r'\b(?:id|name)="([^"]+)"', pages[path]))
                if unquote(u.fragment) not in ids[path]:
                    bad.add(f"{here} -> {href}: нет якоря")
            if here.startswith("/tournaments/") and path.startswith("post/") and 'id="post-link"' in pages.get(path, ""):
                bad.add(f"{here} -> {href}: переадресация, а не страница")
    return sorted(bad)


def main():
    site = open('index.html', encoding='utf-8').read()
    errors = [f'BROKEN cover\t{u}' for u in broken_covers(site)]
    errors += [f'MISSING file\t{f}' for f in missing_files(site)]
    errors += [f'VIA without logo\t{v}' for v in via_without_logo(site)]
    errors += [f'TEASER mention\t{m}: Telegram сделает из этого ссылку на чужой или несуществующий ник, оберните в <a href>' for m in teaser_bad_mentions()]
    errors += [f'SEARCH stale\t{x}: запустите scripts/build_courts_json.py' for x in search_stale(site)]
    errors += [f'COACH social proof\t{x}: соцсеть не доказательство, уберите ссылку или найдите официальный источник' for x in coach_social_proof(site)]
    errors += [f'VIDEO without shade\t{x}: запустите scripts/video_shade.py' for x in video_without_shade(site)]
    errors += [f"NO added date\t{x}: добавьте после id added:'ГГГГ-ММ-ДДTЧЧ:ММ' — когда карточка появилась на сайте" for x in without_added(site)]
    errors += [f'EMPTY alt\t{x}: опишите картинку на трех языках (alt + data-l)' for x in empty_alts(site)]
    errors += [f'HEAVY image\t{x}: запустите scripts/build_courts_json.py' for x in fast_images.stale()]
    errors += [f'NO live cover\t{x}: запустите python3 scripts/live_covers.py' for x in live_covers.missing(site)]
    errors += [f'TICKER until\t{x}: data-until анонса — начало турнира из tournaments.json, строки «играют» — полночь' for x in ticker_without_until(site)]
    errors += [f'DEAD link\t{x}' for x in dead_links()]
    errors += [f'CARD outside\t{x}: ссылка наружу с главной, запустите scripts/build_courts_json.py' for x in cards_outside(site)]
    errors += news_errors(site)
    if teaser_mixed():
        errors.append('TEASER mixed\ttg/teaser.txt пушится вместе с другими файлами')
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
