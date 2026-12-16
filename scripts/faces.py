#!/usr/bin/env python3
"""Рамки лиц на фото тренеров -> scripts/faces.json: {файл: [x, y, ширина, высота]} в долях кадра.
По ним build_courts_json.py кадрирует фото так, чтобы лицо было видно целиком.
Запуск после добавления фото: uv run --no-project --with opencv-python-headless python scripts/faces.py"""
import glob
import json
from pathlib import Path

import cv2

MODEL = Path.home() / "Downloads/tennis-base/face_detector.onnx"
out = {}
for f in sorted(glob.glob("img/coaches/*.webp")):
    im = cv2.imread(f)
    h, w = im.shape[:2]
    k = 640 / max(h, w)
    im = cv2.resize(im, (int(w * k), int(h * k)))
    h, w = im.shape[:2]
    _, found = cv2.FaceDetectorYN.create(str(MODEL), "", (w, h), 0.6).detect(im)
    if found is None:
        print("НЕТ ЛИЦА", f)
        continue
    x, y, fw, fh = max(found, key=lambda q: q[2] * q[3])[:4]
    out[f] = [round(float(v), 3) for v in (x / w, y / h, fw / w, fh / h)]
Path("scripts/faces.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print(len(out), "лиц")
