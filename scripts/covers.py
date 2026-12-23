#!/usr/bin/env python3
"""Серия обложек турнира через Gemini: python3 scripts/covers.py <id турнира> [номера сцен]

Экономно: сначала python3 scripts/covers.py <id> --preview (все сцены мелко на одной картинке 1K, образец — фото места из "place", без них scheme.png), потом чистовик только выбранной сцены: python3 scripts/covers.py <id> 2
Показать в боте: python3 scripts/covers.py <id> --send 1-v2.jpg 2-v2.jpg 3-v2.jpg 4-v1.jpg «подпись» (нужен Pillow)
Комментарии из бота: python3 scripts/covers.py <id> --comments

Папка ~/Desktop/tennisdaily-covers/<id>/scenes.json: {"event": "...", "place": ["фото корта", ...], "style": "картинка", "scenes": {"1": "...", "2": "..."}}
С "poster" (текст: стиль и правила) — плакат, правила COVERS.md в запрос не идут. Без "style" картинка — фотография, а не рисунок. Правила берутся из COVERS.md. Ключ: ~/.config/tennisdaily/gemini.key. На сайт ничего не пишет.
"""
import base64
import io
import json
import mimetypes
import re
import secrets
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = Path.home() / "Desktop/tennisdaily-covers" / sys.argv[1]
KV = "31ca43b4e93743c7a705fab4d419b1df"
WORKER = "https://delicate-cloud-ab08.danya2a01.workers.dev/covers"


def kv(*args):
    r = subprocess.run(["wrangler", "kv", "key", *args, "--namespace-id", KV, "--remote"], capture_output=True, text=True, timeout=60)
    if r.returncode:
        sys.exit("wrangler: " + r.stderr[-400:])
    return r.stdout


def send(files, caption):
    """Альбом в бот: номер варианта — в углу картинки."""
    from PIL import Image, ImageDraw, ImageFont
    font, images = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 64), []
    for i, f in enumerate(files, 1):
        im = Image.open(DIR / f).convert("RGB").resize((1600, 900), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.ellipse((1484, 20, 1580, 116), fill="white")
        d.text((1532, 68), str(i), fill="black", font=font, anchor="mm")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        images.append(base64.b64encode(buf.getvalue()).decode())
    job = secrets.token_hex(16)
    with tempfile.NamedTemporaryFile("w", suffix=".json") as tmp:
        json.dump({"tournament": sys.argv[1], "caption": caption, "images": images}, tmp)
        tmp.flush()
        kv("put", f"covers_job:{job}", "--path", tmp.name, "--ttl", "3600")
    r = subprocess.run(["curl", "-s", "-m", "60", "-w", " %{http_code}", "--data", job, WORKER], capture_output=True, text=True)
    print("Бот:", r.stdout)


def comments():
    for k in json.loads(kv("list", "--prefix", f"cover_note:{sys.argv[1]}:")):
        print(k["name"].rsplit(":", 1)[1], kv("get", k["name"], "--text").strip(), sep=" | ")


if "--send" in sys.argv:
    send(sys.argv[3:-1], sys.argv[-1])
    sys.exit()
if "--comments" in sys.argv:
    comments()
    sys.exit()
KEY = (Path.home() / ".config/tennisdaily/gemini.key").read_text().strip()
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-nano-banana-3:generateContent"
job = json.loads((DIR / "scenes.json").read_text(encoding="utf-8"))
rules = re.search(r"<!-- rules -->\n(.*?)<!-- /rules -->", (ROOT / "COVERS.md").read_text(encoding="utf-8"), re.S).group(1)


def image(path):
    p = ROOT / path
    return {"inline_data": {"mime_type": mimetypes.guess_type(p.name)[0] or "image/webp", "data": base64.b64encode(p.read_bytes()).decode()}}


def draw(n):
    if job.get("poster"):  # плакат: свой стиль и свои правила вместо COVERS.md
        return ask(n, f"{job['poster']}\nEVENT: {job['event']}\nSCENE: {job['scenes'][n]}", job["place"])
    places = job["place"]
    look = ("The last image is only the reference for painting style and character quality (bold gouache and oil figures, chiseled light planes, "
            "cream rim light, softer background): do not copy its people, clothes, objects or decorations."
            if job.get("style") else
            "STYLE: a real sports photograph, not an illustration, not a painting, not a 3D render. Full-frame camera, natural daylight, true colours, "
            "real skin with pores, sweat and small imperfections, real fabric folds, real racket strings, natural depth of field, light film grain, no retouched plastic look.")
    text = (f"Create a wide 16:9 cover {'illustration' if job.get('style') else 'photograph'} for an amateur tennis tournament.\nEVENT: {job['event']}\n"
            f"The first {len(places)} image(s) show the REAL court: use the place only, ignore any people in them. "
            f"Ignore any text printed on them.\n{look}\nSCENE: {job['scenes'][n]}\nRULES:\n{rules}")
    return ask(n, text, [*places, *filter(None, [job.get("style")])])


def ask(n, text, images, size="2K"):
    body = {"contents": [{"parts": [{"text": text}, *map(image, images)]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": "16:9", "imageSize": size}}}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"x-goog-api-key": KEY, "Content-Type": "application/json"})
    try:
        res = json.load(urllib.request.urlopen(req, timeout=110))
    except urllib.error.HTTPError as e:
        return f"{n}: ошибка {e.code} " + e.read().decode()[:300].replace(KEY, "<ключ>")
    except OSError as e:
        return f"{n}: {type(e).__name__}"
    for c in res.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData")
            if d and not p.get("thought"):
                k = len(list(DIR.glob(f"{n}-v*.jpg"))) + 1  # прежние варианты не затираем
                (DIR / f"{n}-v{k}.jpg").write_bytes(base64.b64decode(d["data"]))
                return f"{n}: {n}-v{k}.jpg"
    return f"{n}: нет картинки"


if "--preview" in sys.argv:
    text = (f"{job['poster']}\nEVENT: {job['event']}\nTASK: ONE image, a contact sheet of {len(job['scenes'])} small separate thumbnails in a 2x2 grid, equal 16:9 cells, "
            "thin white gaps, no captions or numbers. "
            + ("The attached photos show the REAL place, use them as the CELLs say.\n" if job["place"] else
               "The attached image is a rough scheme of the cells: keep its composition, places of heroes and title, "
               "repaint everything in the STYLE, ignore its white date badges and leave calm background there.\n")
            + "\n".join(f"CELL {n} (left to right, top to bottom): {t}" for n, t in job["scenes"].items()))
    print(ask("preview", text, job["place"] or [DIR / "scheme.png"], "1K"))
    sys.exit()
with ThreadPoolExecutor(4) as pool:
    print(*pool.map(draw, sys.argv[2:] or job["scenes"]), sep="\n")
