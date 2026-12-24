#!/usr/bin/env python3
"""Цвет затемнения под подписью горизонтальных видео: средний цвет нижней полосы обложки. Запускать после добавления видео (нужен Pillow).

Пишет style="--shade:R G B" в карточки .vid.wide без него; --all пересчитывает все.
"""
import io
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CARD = re.compile(r'(<article class="vid wide" id="[^"]+" data-d="[^"]+")( style="--shade:[^"]*")?(>.*?<img src=")([^"]+)', re.S)


def lum(c):
    return sum(k * ((v / 255 + .055) / 1.055) ** 2.4 for k, v in zip((.2126, .7152, .0722), c))


def shade(src):
    data = urllib.request.urlopen(src, timeout=20).read() if src.startswith("http") else (ROOT / src.lstrip("/")).read_bytes()
    im = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = im.size
    cut = max(0, (h - w * 9 / 16) / 2)  # у hqdefault черные поля сверху и снизу
    low = h - cut
    c = im.crop((0, int(low - (h - 2 * cut) * .2), w, int(low))).resize((1, 1), Image.BOX).getpixel((0, 0))
    while lum(c) > .045:  # белая подпись читается: контраст не ниже 7:1 на сплошном цвете
        c = tuple(v * .96 for v in c)
    return "%d %d %d" % tuple(round(v) for v in c)


page = ROOT / "index.html"
html = page.read_text(encoding="utf-8")
todo = {m[4] for m in CARD.finditer(html) if not m[2] or "--all" in sys.argv}
with ThreadPoolExecutor(8) as pool:
    colors = dict(zip(todo, pool.map(shade, todo)))
page.write_text(CARD.sub(lambda m: f'{m[1]} style="--shade:{colors[m[4]]}"{m[3]}{m[4]}' if m[4] in colors else m[0], html), encoding="utf-8")
print(f"Цвет затемнения: {len(colors)} видео")
