#!/usr/bin/env python3
"""Логотип клуба-организатора на обложке турнира: белая плашка в правом нижнем углу (пользователь, 24.12.2026).

  python3 scripts/cover_logo.py <id турнира>            — берет cover из tournaments.json, пишет img/<имя>-logo.webp и ставит его вместо прежней обложки
  python3 scripts/cover_logo.py <id> --out /tmp/x.webp  — только показать, на сайте ничего не меняет
  --src <файл>   — другая исходная картинка без плашки;  --logo <файл> — другой логотип

Афиши организаторов не трогаем: логотип на них уже есть. Нужен Pillow."""
import argparse, html, json, pathlib, re
from PIL import Image, ImageChops, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
FC, TF, UT = "img/fc_logo.webp", "img/groups/tf.webp", "img/clubs/universal-tennis.webp"
LOGO = {"Любовь Смирнова": TF, "Tennis Family": TF, "Tennis Family Uzbekistan": TF, "Абдукарим Мирзаев": FC, "Рахматжон Закиров": FC, "Абдулазиз Каримходжаев": FC,
        "Малика Оразалиева": UT, "Universal Tennis": UT, "Полина Арсентьева": "img/groups/amateur-tashkent-logo.webp"}   # турниры Тахира Хидоятова — без логотипа (пользователь, 24.12.2026)
# Логотип на обложке — ссылка на клуб (пользователь, 28.12.2026). Нет страницы клуба — ссылка на организатора.
CLUB = {FC: "fight-club", UT: "universal-tennis", TF: "tennis-family"}
W, H, PAD, EDGE, BOX = 1600, 900, 18, 40, (240, 130)   # холст, поле плашки, отступ от края, место под логотип


def trimmed(path):
    im = Image.open(path).convert("RGBA")
    flat = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
    e = round(im.width * .03); flat = flat.crop((e, e, im.width - e, im.height - e))   # бледная рамка по краю файла
    diff = ImageChops.difference(flat, Image.new("RGB", im.size, "white")).convert("L").point(lambda v: 255 if v > 24 else 0)
    flat = flat.crop(diff.getbbox())
    k = min(BOX[0] / flat.width, BOX[1] / flat.height)
    return flat.resize((round(flat.width * k), round(flat.height * k)), Image.LANCZOS)


def plate(src, logo):
    im, lg = Image.open(src).convert("RGB"), trimmed(logo)
    if im.size != (W, H):
        raise SystemExit(f"{src}: нужна картинка {W}×{H}, а не {im.width}×{im.height}")
    w, h = lg.width + 2 * PAD, lg.height + 2 * PAD
    x, y = W - EDGE - w, H - EDGE - h
    mask = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), 24 * 4, fill=255)
    im.paste(Image.new("RGB", (w, h), "white"), (x, y), mask.resize((w, h), Image.LANCZOS))
    im.paste(lg, (x + PAD, y + PAD))
    return im


def club_of(t):
    """Клуб, который проводит турнир: поле club или клуб, чей логотип стоит у организатора."""
    return t.get("club") or CLUB.get(LOGO.get((t.get("organizer") or {}).get("n")))


def link(t):
    """Прозрачная ссылка поверх плашки: место и размер считаются так же, как в plate()."""
    org = (t.get("organizer") or {}).get("n")
    logo, club = LOGO.get(org), club_of(t)
    url = f"/clubs/{club}/" if club else (t.get("contact") or {}).get("url")
    stamped = (t.get("cover") or "").endswith("-logo.webp")
    badge = club == "tennis-family" and not stamped  # Preserve club posters and archival photographs intact.
    if not url or not logo or not (stamped or badge):
        return ""
    if badge:
        pos = f"right:{EDGE / W:.2%};bottom:{EDGE / H:.2%};width:14%;aspect-ratio:1;background-image:url(/{logo})"
    else:
        lg = trimmed(ROOT / logo)
        pos = (f"right:{EDGE / W:.2%};bottom:{EDGE / H:.2%};width:{(lg.width + 2 * PAD) / W:.2%};height:{(lg.height + 2 * PAD) / H:.2%}")
    al = ["Страница клуба", "Klub sahifasi", "Club page"] if club else ["Написать организатору", "Tashkilotchiga yozish", "Message the organizer"]
    if badge:
        al = ["Клуб Tennis Family", "Tennis Family klubi", "Tennis Family club"]
    cls = "cov-logo cov-badge" if badge else "cov-logo"
    ext = "" if club else ' target="_blank" rel="noopener"'
    return (f'<a class="{cls}" href="{html.escape(url)}"{ext} style="{pos}" aria-label="{al[0]}" '
            f"data-l='{json.dumps({'aria-label': al}, ensure_ascii=False)}'></a>")


def inside_first(card):
    """С главной сначала внутрь сайта, потом наружу: «Записаться» ведет на страницу турнира, имя организатора — без ссылки.
    Запись и Telegram организатора стоят на странице турнира. Карточка без своей страницы не меняется."""
    page = re.search(r'<a class="ph-link" href="(/tournaments/[^"/]+/)"', card)
    if not page:
        return card
    card = re.sub(r'(<a class="cta"[^>]*?) href="https?:[^"]*"(?: target="_blank")?(?: rel="noopener")?', rf'\1 href="{page[1]}"', card)
    card = re.sub(r'\s*<a class="dm" href="https?:[^"]*"[^>]*>.*?</a>', "", card, flags=re.S)
    return re.sub(r'(<span class="via">(?:<img[^>]*>)?)<a href="https?:[^"]*"[^>]*>(.*?)</a>', r"\1\2", card, flags=re.S)


def sync_index():
    """Ставит ссылки на логотипы в карточках главной и убирает из них ссылки наружу. Запускает сборка, руками не писать."""
    data = json.loads((ROOT / "tournaments.json").read_text(encoding="utf-8"))
    by = {t["id"]: t for t in (data if isinstance(data, list) else data["tournaments"])}
    p = ROOT / "index.html"; old = p.read_text(encoding="utf-8")
    s = re.sub(r'<a class="cov-logo(?: cov-badge)?"[^>]*></a>', "", old)
    s = re.sub(r'(<div class="ph"><a class="ph-link" href="/tournaments/([^"/]+)/"[^>]*><img src="[^"]+"[^>]*></a>)',
               lambda m: m[1] + (link(by[m[2]]) if m[2] in by and club_of(by[m[2]]) else ""), s)
    s = re.sub(r'<article class="ev".*?</article>', lambda m: inside_first(m[0]), s, flags=re.S)
    s = re.sub(r'\s*<p class="ct"><a href="https://www\.youtube\.com/shorts/[^"]*"[^>]*>(?:(?!</p>).)*</p>', "", s, flags=re.S)  # короткий ролик открывается у нас
    if s != old:
        p.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("id"); a.add_argument("--out"); a.add_argument("--src"); a.add_argument("--logo")
    a = a.parse_args()
    tj = ROOT / "tournaments.json"; text = tj.read_text(encoding="utf-8"); data = json.loads(text)
    t = next(t for t in (data if isinstance(data, list) else data["tournaments"]) if t["id"] == a.id)
    logo = a.logo or LOGO.get(t["organizer"]["n"])
    if not logo:
        raise SystemExit(f"{t['organizer']['n']}: в LOGO нет логотипа, обложка остается без плашки")
    old = t["cover"]
    if not a.out and old.endswith("-logo.webp") and not a.src:
        raise SystemExit("Плашка уже стоит")
    im = plate(a.src or ROOT / old, ROOT / logo)
    if a.out:
        im.save(a.out, quality=86, method=6); raise SystemExit
    new = old if old.endswith("-logo.webp") else old.replace(".webp", "-logo.webp")
    im.save(ROOT / new, quality=86, method=6)
    for p in (tj, ROOT / "index.html"):
        s = p.read_text(encoding="utf-8"); p.write_text(s.replace(old, new), encoding="utf-8")
    print(old, "→", new)
