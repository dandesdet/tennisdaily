"""Keep news cards internal and generate the full, multilingual article pages."""

import re
from html import unescape
from i18n import FIRST
from build_post_previews import PostParser, preferred_text, preview_image

ARTICLE = re.compile(r'<article class="nw" id="(post-[a-z0-9-]+)" data-d="(\d{4}-\d\d-\d\d)"[^>]*>(.*?)</article>', re.S)
HEADING = re.compile(r'<h3 data-(ru|uz|en)>(.*?)</h3>', re.S)
OUTSIDE = re.compile(r'<a\b([^>]*?)\s+href="((?:https?://|tel:|mailto:)[^"]+)"([^>]*)>')


def internalize(match):
    pid, _, body = match.groups()
    page = f'/post/{pid}/'

    def save_destination(anchor):
        before, url, after = anchor.groups()
        before = re.sub(r'\s+target="[^"]*"', '', before)
        after = re.sub(r'\s+target="[^"]*"', '', after)
        return f'<a{before} href="{page}" data-news-href="{url}"{after}>'

    body = OUTSIDE.sub(save_destination, body)
    body = HEADING.sub(lambda h: h[0] if h[2].startswith(f'<a href="{page}">') else
                       f'<h3 data-{h[1]}><a href="{page}">{h[2]}</a></h3>', body)
    return match[0].replace(match[3], body, 1)


def sync_index(path):
    """The real external destinations remain in the source for every future rebuild."""
    site = path.read_text(encoding='utf-8')
    updated = ARTICLE.sub(internalize, site)
    if updated != site:
        path.write_text(updated, encoding='utf-8')


def text(markup):
    return unescape(re.sub(r'<[^>]+>', '', markup)).strip()


def article_content(body, pid):
    """Restore sources and normalize relative paths for the standalone page."""
    body = re.sub(r'href="/post/' + re.escape(pid) + r'/" data-news-href="([^"]+)"', r'href="\1"', body)
    body = HEADING.sub('', body)
    # Media inside an inert template stays unloaded on the news feed.
    body = re.sub(r'<template data-news-media>(.*?)</template>', r'\1', body, flags=re.S)
    body = re.sub(r'<time\b[^>]*>.*?</time>', '', body, flags=re.S)
    body = re.sub(r'\b(href|src)="((?:courts|clubs|trainers|img|post|av)/[^"#]*)"', r'\1="/\2"', body)
    return body.strip()


def build(site, root, head, top, foot, L, nb_html):
    parser = PostParser()
    parser.feed(site)
    for match in ARTICLE.finditer(site):
        pid, _, body = match.groups()
        headings = {lang: text(markup) for lang, markup in HEADING.findall(body)}
        if set(headings) != {'ru', 'uz', 'en'}:
            raise ValueError(f'News must have three headings: {pid}')
        names = tuple(headings[lang] for lang in ('ru', 'uz', 'en'))
        dates = re.findall(r'<time\b[^>]*>.*?</time>', body, re.S)
        folder = root / 'post' / pid
        folder.mkdir(parents=True, exist_ok=True)
        post = parser.posts[pid]
        preview, size = preview_image(post, folder)
        url = f'https://tennisdaily.uz/post/{pid}/'
        page_head = head(tuple(n + ' · Tennis Daily' for n in names), preferred_text(post.descriptions), url, preview)
        page_head = page_head.replace('property="og:type" content="website"', 'property="og:type" content="article"')
        if size:
            page_head = page_head.replace('property="og:image:width" content="1200"', f'property="og:image:width" content="{size[0]}"')
            page_head = page_head.replace('property="og:image:height" content="630"', f'property="og:image:height" content="{size[1]}"')
        content = nb_html(article_content(body, pid))
        content = re.sub(r'<img class="nph"[^>]*>', lambda m: m[0].replace(' loading="lazy"', ''), content, count=1)
        page = page_head + FIRST + f'''
</head>
<body>
<main class="news-page">
{top}
<article class="news-article">
<h1>{L(*names)}</h1>
<p class="lead post-date">{''.join(dates)}</p>
{content}
<div id="first"></div>
<p><a href="/#news">{L('Все новости', 'Barcha yangiliklar', 'All news')} →</a></p>
</article>
{foot}
</main>
</body>
</html>
'''
        (folder / 'index.html').write_text(page, encoding='utf-8')
