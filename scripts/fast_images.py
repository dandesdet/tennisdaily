#!/usr/bin/env python3
"""Легкие копии картинок для быстрой загрузки. Оригиналы не меняются и остаются в src: их берут превью ссылок и окна просмотра.

Копии (WebP): img/s — 480 точек, поиск; img/thumbs — 720, карточки; img/l — 1280, большое фото на странице.
Обложки YouTube: img/thumbs/yt/<id>.webp. В каждый <img> добавляется srcset с копией — браузер качает ее вместо src.
Запускает build_courts_json.py; отдельно: uv run --no-project --with pillow python scripts/fast_images.py
Проверка (в precheck.py, без Pillow): stale(). Что из чего сделано — scripts/images.json."""
import hashlib, json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "scripts" / "images.json"
SIZES = {"s": ("img/s/", 480, 68), "t": ("img/thumbs/", 720, 70), "l": ("img/l/", 1280, 70)}
SMALL = 30_000   # файл легче 30 КБ копировать незачем
YT = re.compile(r"https://i\.ytimg\.com/vi/([\w-]+)/([\w-]+)\.jpg")
IMG = re.compile(r"<img\b[^>]*>")
SRC = re.compile(r'\bsrc="([^"]+)"')
book = json.loads(BOOK.read_text(encoding="utf-8")) if BOOK.exists() else {}
_hash = {}


def digest(p):
    if p not in _hash:
        _hash[p] = hashlib.sha1((ROOT / p).read_bytes()).hexdigest()[:10]
    return _hash[p]


def copy_path(p, size):
    return SIZES[size][0] + re.sub(r"\.\w+$", ".webp", p.removeprefix("img/"))


def save(im, out, width, q):
    from PIL import Image
    out.parent.mkdir(parents=True, exist_ok=True)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(out, "WEBP", quality=q, method=6)


def opened(src):
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(src))
    return im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") and "transparency" in im.info or im.mode == "RGBA" else "RGB")


def copy(p, size, force=False):
    """Путь легкой копии файла p; если копия не легче хотя бы на 15 % — сам p. force — копия нужна всегда (путь собирает скрипт на странице)."""
    p = p.lstrip("/")
    src, out = ROOT / p, copy_path(p, size)
    if not re.search(r"\.(webp|jpe?g|png)$", p) or not src.is_file() or (src.stat().st_size < SMALL and not force):
        return p
    key, h = f"{size}:{p}", digest(p)
    if book.get(key, "").split("-")[0] != h or (not book[key].endswith("-no") and not (ROOT / out).is_file()):
        _, width, q = SIZES[size]
        im = opened(src)
        if size == "s" and im.height > im.width:   # в поиске виден только центр 4:3
            h43 = round(im.width * 3 / 4); top = (im.height - h43) // 2
            im = im.crop((0, top, im.width, top + h43))
        save(im, ROOT / out, width, q)
        light = (ROOT / out).stat().st_size < src.stat().st_size * .85
        if not light and force:
            (ROOT / out).write_bytes(src.read_bytes()) if p.endswith(".webp") else None
        elif not light:
            (ROOT / out).unlink()
        book[key] = h if light or force else h + "-no"
    return p if book[key].endswith("-no") else out


def crop(p, name, frame, ratio=3 / 4):
    """Портрет для поиска: кадр face_frame() из build_courts_json.py, 480 точек в ширину."""
    out, key = f"img/s/coach/{name}.webp", f"c:{name}"
    h = digest(p) + "-" + ",".join(map(str, frame))
    if book.get(key) != h or not (ROOT / out).is_file():
        im = opened(ROOT / p).convert("RGB")
        w = im.width * 100 / frame[0]
        x, y = -frame[1] / 100 * w, -frame[2] / 100 * w / ratio
        save(im.crop((round(x), round(y), round(x + w), round(y + w / ratio))), ROOT / out, 480, 72)
        book[key] = h
    return out


def cover(url):
    """Копия обложки YouTube. Новая обложка на YouTube узнается по ETag; без сети остается прежняя копия."""
    if url in cover_of:
        return cover_of[url]
    vid = YT.match(url)[1]
    out, key = f"img/thumbs/yt/{vid}.webp", f"y:{vid}"
    old = book.get(key, "")
    try:
        r = urllib.request.Request(url, method="HEAD")
        tag = urllib.request.urlopen(r, timeout=6).headers.get("ETag", "").strip('W/"')
        if old != f"{url} {tag}" or not (ROOT / out).is_file():
            import io
            save(opened(io.BytesIO(urllib.request.urlopen(url, timeout=10).read())), ROOT / out, 540 if "/oar" in url else 720, 70)
            book[key] = f"{url} {tag}"
    except OSError as e:
        print(f"YouTube cover {vid}: {e}")
    return out if (ROOT / out).is_file() else None


def pages():
    skip = {".cache", ".wrangler", "node_modules", "tests", ".git", "court"}
    return [p for p in ROOT.rglob("index.html") if not skip & set(p.relative_to(ROOT).parts)]


def size_of(tag):
    """Большое фото — 1280, карточка — 720. Кадр с увеличением (карточки тренеров) показывает часть снимка: ему нужна большая копия."""
    zoom = re.search(r"width:([\d.]+)%", tag), re.search(r"scale\(([\d.]+)\)", tag)
    if 'data-w="l"' in tag or 'loading="lazy"' not in tag or (zoom[0] and float(zoom[0][1]) > 130) or (zoom[1] and float(zoom[1][1]) > 1.3):
        return "l"
    return "t"


def wire(html):
    def one(m):
        tag = re.sub(r' srcset="[^"]*"', "", m[0])
        src = SRC.search(tag)
        if not src or "${" in tag:
            return m[0]
        u = src[1]
        if YT.match(u):
            c = cover_of.get(YT.match(u)[0])
        elif re.match(r"(?:https?:|data:|//)", u):
            return m[0]
        else:
            c = copy(u.split("?")[0], size_of(tag))
            c = None if c == u.split("?")[0].lstrip("/") else c
        return tag[:-1] + f' srcset="/{c}">' if c else tag
    return IMG.sub(one, html)


cover_of = {}


def save_book():
    BOOK.write_text(json.dumps(dict(sorted(book.items())), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


def covers(text):
    """Копии всех обложек YouTube из текста — параллельно, один раз за запуск."""
    urls = sorted({m[0] for tag in IMG.findall(text) for m in YT.finditer(tag)} - set(cover_of))
    with ThreadPoolExecutor(16) as ex:
        cover_of.update(zip(urls, ex.map(cover, urls)))


def run():
    texts = {p: p.read_text(encoding="utf-8") for p in pages()}
    covers("".join(texts.values()))
    n = 0
    for p, t in texts.items():
        new = wire(t)
        if new != t:
            p.write_text(new, encoding="utf-8"); n += 1
    save_book()
    print(f"Light images: {len(book)} checked, {n} pages updated")


def stale():
    """Тяжелые картинки без копии, устаревшие и пропавшие копии."""
    bad = set()
    for p in pages():
        for tag in IMG.findall(p.read_text(encoding="utf-8")):
            src, ss = SRC.search(tag), re.search(r'srcset="/([^"]+)"', tag)
            if not src or "${" in tag:
                continue
            u = src[1].split("?")[0].lstrip("/")
            if ss and not (ROOT / ss[1]).is_file():
                bad.add(f"{ss[1]} нет файла ({p.relative_to(ROOT)})")
            elif YT.match(src[1]):
                if not ss: bad.add(f"{src[1]} без копии ({p.relative_to(ROOT)})")
            elif (ROOT / u).is_file() and (ROOT / u).stat().st_size >= SMALL and re.search(r"\.(webp|jpe?g|png)$", u):
                if book.get(f"{size_of(tag)}:{u}", "").split("-")[0] != digest(u):
                    bad.add(f"{u} без свежей копии ({p.relative_to(ROOT)})")
    d = json.loads((ROOT / "search.json").read_text(encoding="utf-8"))
    for x in (x for v in d.values() for x in v):
        f = ROOT / x.get("img", "").lstrip("/")
        if f.is_file() and f.stat().st_size > 70_000:
            bad.add(f"{x['img']} в поиске весит {f.stat().st_size // 1024} КБ")
    return sorted(bad)


if __name__ == "__main__":
    run()
