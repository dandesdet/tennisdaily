#!/usr/bin/env python3
"""Серия обложек турнира через Gemini: python3 scripts/covers.py <id турнира> [номера сцен]

Папка ~/Desktop/tennisdaily-covers/<id>/scenes.json: {"event": "...", "place": ["фото корта", ...], "style": "картинка", "scenes": {"1": "...", "2": "..."}}
Правила берутся из COVERS.md. Ключ: ~/.config/tennisdaily/gemini.key. На сайт ничего не пишет.
"""
import base64
import json
import mimetypes
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = Path.home() / "Desktop/tennisdaily-covers" / sys.argv[1]
KEY = (Path.home() / ".config/tennisdaily/gemini.key").read_text().strip()
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-nano-banana-3:generateContent"
job = json.loads((DIR / "scenes.json").read_text(encoding="utf-8"))
rules = re.search(r"<!-- rules -->\n(.*?)<!-- /rules -->", (ROOT / "COVERS.md").read_text(encoding="utf-8"), re.S).group(1)


def image(path):
    p = ROOT / path
    return {"inline_data": {"mime_type": mimetypes.guess_type(p.name)[0] or "image/webp", "data": base64.b64encode(p.read_bytes()).decode()}}


def draw(n):
    places = job["place"]
    text = (f"Create a wide 16:9 cover illustration for an amateur tennis tournament.\nEVENT: {job['event']}\n"
            f"The first {len(places)} image(s) show the REAL court: use the place only, ignore any people in them. "
            "The last image is only the reference for painting style and character quality (bold gouache and oil figures, chiseled light planes, "
            f"cream rim light, softer background): do not copy its people, clothes, objects or decorations.\nSCENE: {job['scenes'][n]}\nRULES:\n{rules}")
    body = {"contents": [{"parts": [{"text": text}, *map(image, places), image(job["style"])]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": "16:9", "imageSize": "2K"}}}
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


with ThreadPoolExecutor(4) as pool:
    print(*pool.map(draw, sys.argv[2:] or job["scenes"]), sep="\n")
