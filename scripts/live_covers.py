#!/usr/bin/env python3
"""Живые обложки для ряда коротких видео, как в Shorts и Reels: 6 секунд без звука (ролик до 8 секунд — целиком), легкий файл video/live/<id>.mp4.

Берет самый подвижный отрезок ролика. Делает только недостающие. Нужны yt-dlp и ffmpeg: python3 scripts/live_covers.py [id …]
Только ролики своего канала: чужие не скачиваем. Проверка в precheck.py — missing()."""
import re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "video" / "live"
CHANNEL, LEN, W, H, FPS = "@dandesdet", 6, 32, 56, 5


def reel_ids(site):
    a = site.index('class="vids reel"')
    return re.findall(r'class="vplay" data-id="([\w-]+)"', site[a:site.index('<div class="vids">', a)])


def missing(site):
    return [i for i in reel_ids(site) if not (OUT / f"{i}.mp4").is_file()]


def liveliest(f, dur):
    """Начало отрезка, где кадр меняется сильнее всего; последнюю секунду не берем."""
    if dur <= LEN + 2:
        return 0
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    n = W * H
    fr = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]
    d = [min(sum(abs(a - b) for a, b in zip(x, y)) / n, 12) for x, y in zip(fr, fr[1:])]   # потолок: склейка кадров — не движение
    span = LEN * FPS
    starts = range(0, max(1, len(d) - span - FPS))
    return max(starts, key=lambda s: sum(d[s:s + span])) / FPS


def make(vid):
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "bv*[width<=720][vcodec^=avc1]/bv*[width<=720]", "--print", "after_move:%(uploader_id)s\t%(duration)s\t%(filepath)s",
                            "-o", f"{t}/v.%(ext)s", f"https://www.youtube.com/watch?v={vid}"], capture_output=True, text=True)
        try:
            who, dur, f = r.stdout.strip().split("\t")
        except ValueError:
            return f"{vid}: не скачался — {r.stderr.strip()[:200]}"
        if who != CHANNEL:
            return f"{vid}: канал {who}, не {CHANNEL} — пропущен"
        dur, ss = float(dur), 0
        ss = liveliest(f, dur)
        OUT.mkdir(parents=True, exist_ok=True)
        tmp = f"{t}/o.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", f, "-t", str(dur if dur <= LEN + 2 else LEN), "-an", "-vf", "scale=540:960:force_original_aspect_ratio=increase,crop=540:960,format=yuv420p",
                        "-c:v", "libx264", "-profile:v", "high", "-preset", "veryslow", "-crf", "30", "-maxrate", "650k", "-bufsize", "1300k", "-g", "60", "-movflags", "+faststart", "-map_metadata", "-1", tmp], check=True)
        (OUT / f"{vid}.mp4").write_bytes(Path(tmp).read_bytes())
        return f"{vid}: с {ss:.1f} с, {(OUT / f'{vid}.mp4').stat().st_size // 1024} КБ"


if __name__ == "__main__":
    todo = sys.argv[1:] or missing((ROOT / "index.html").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(make, todo):
            print(line, flush=True)
    sys.exit(1 if any(not (OUT / f"{i}.mp4").is_file() for i in todo) else 0)
