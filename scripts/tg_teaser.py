"""Prepares the channel digest for .github/workflows/telegram.yml: writes /tmp/teaser.html, prints the path of the photo or nothing.
The photo is the cover of the first news item: preview.jpg of the first linked page of the site. tg/teaser.jpg, if present, replaces it."""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT = 1024  # Telegram counts a caption without tags, in UTF-16 units


def photo(text):
    visible = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
    if len(visible.encode("utf-16-le")) // 2 > LIMIT:
        return ""
    own = ROOT / "tg/teaser.jpg"
    first = re.search(r'href="https://tennisdaily\.uz/([\w/-]+?)/?["?#]', text)
    cover = own if own.exists() else ROOT / first[1] / "preview.jpg" if first else None
    return str(cover.relative_to(ROOT)) if cover and cover.exists() else ""


if __name__ == "__main__":
    text = (ROOT / "tg/teaser.txt").read_text(encoding="utf-8")
    # метка источника: приложение Telegram не передает браузеру, откуда пришел человек
    tagged = re.sub(r'href="(https://tennisdaily\.uz[^"#?]*)(#[^"]*)?"', r'href="\1?utm_source=telegram\2"', text)
    Path("/tmp/teaser.html").write_text(tagged, encoding="utf-8")
    print(photo(text))
