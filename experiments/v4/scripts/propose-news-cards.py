"""Prepare a reviewable update to the v4 cards from collected news."""

import argparse
from datetime import date
from hashlib import sha256
from html import escape, unescape
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit


CATEGORIES = {
    "data": ("데이터", "Data", "원문에서 데이터와 변경 사항을 확인하세요.", "See the source for the data and release details."),
    "tool": ("도구 업데이트", "Tool release", "원문에서 릴리스와 변경 사항을 확인하세요.", "See the release notes for changes."),
    "paper": ("논문", "Research", "원문에서 연구 방법과 결과를 확인하세요.", "See the paper for its methods and findings."),
}
DECK = re.compile(r'(<div class="news-feature-covers" id="bioNewsCovers">)(.*?)(\n  </div>)', re.S)
CARD = re.compile(r'<article class="news-feature"[^>]*data-news-kind="(data|tool|paper)"[^>]*>.*?</article>', re.S)
COVER_FILE = re.compile(r'(data|tool|paper)-[a-f0-9]{16}\.webp')


def current_metadata(article):
    url = unescape(re.search(r'class="news-source" href="([^"]+)"', article)[1])
    day = date.fromisoformat(re.search(r'<time datetime="([^"]+)"', article)[1])
    return url, day


def render_card(item, cover):
    category = item["category"]
    kind_ko, kind_en, text_ko, text_en = CATEGORIES[category]
    title = escape(item["title"])
    source = escape(item["source"])
    url = escape(item["url"])
    day = date.fromisoformat(item["published_on"])
    identifier = sha256(item["url"].encode()).hexdigest()[:16]
    style = f' style="--news-image: url(assets/news-covers/{cover})"' if cover else ""
    return f'''<article class="news-feature" data-news-id="news-{identifier}" data-news-kind="{category}"{style}>
      <div class="news-feature-image" aria-hidden="true"></div>
      <div class="news-feature-copy">
        <div class="news-meta"><span class="news-kind" data-i18n-en="{kind_en}">{kind_ko}</span><time datetime="{day.isoformat()}">{day:%Y.%m.%d}</time></div>
        <h3>{title}</h3>
        <p data-i18n-en="{text_en}">{text_ko}</p>
        <a class="news-source" href="{url}" target="_blank" rel="noopener noreferrer"><span data-i18n-en="Read original">원문 보기</span><span class="news-source-name">{source}</span></a>
      </div>
    </article>'''


def prepare_update(page, candidates, cover_dir):
    original = page.read_text(encoding="utf-8")
    deck = DECK.search(original)
    if deck is None:
        raise ValueError("The v4 news deck was not found.")
    articles = {match[1]: match[0] for match in CARD.finditer(deck[2])}
    if set(articles) != set(CATEGORIES) or len(list(CARD.finditer(deck[2]))) != len(CATEGORIES):
        raise ValueError("Expected exactly one existing card per news category.")

    previous = {kind: current_metadata(article) for kind, article in articles.items()}
    published_urls = {url for url, _ in previous.values()}
    cover_manifest = cover_dir / "manifest.json"
    covers = {
        (record["category"], record["url"]): record["cover"]
        for record in json.loads(cover_manifest.read_text(encoding="utf-8"))
    } if cover_manifest.is_file() else {}
    changes = {}
    for item in sorted(candidates, key=lambda record: (record["published_on"], record["url"]), reverse=True):
        kind = item["category"]
        if kind not in articles or kind in changes or item["url"] in published_urls:
            continue
        url = urlsplit(item["url"])
        if url.scheme != "https" or not url.hostname:
            continue
        if date.fromisoformat(item["published_on"]) <= previous[kind][1]:
            continue
        filename = covers.get((kind, item["url"]))
        if filename and not (COVER_FILE.fullmatch(filename) and filename.startswith(f"{kind}-") and (cover_dir / filename).is_file()):
            raise ValueError("Invalid generated cover filename or missing file.")
        changes[kind] = item, filename
        published_urls.add(item["url"])

    if not changes:
        return 0

    asset_dir = page.parent / "assets" / "news-covers"
    for kind, (item, filename) in changes.items():
        if filename:
            asset_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cover_dir / filename, asset_dir / filename)
        articles[kind] = render_card(item, filename)

    visible = []
    for index, article in enumerate(articles.values()):
        opening, remainder = article.split(">", 1)
        opening = opening.removesuffix(" hidden")
        visible.append(f'{opening}{" hidden" if index else ""}>{remainder}')

    updated = original[:deck.start(2)] + "\n    " + "\n    ".join(visible) + original[deck.end(2):]
    page.write_text(updated, encoding="utf-8")
    for asset in asset_dir.glob("*.webp"):
        if COVER_FILE.fullmatch(asset.name) and f"assets/news-covers/{asset.name}" not in updated:
            asset.unlink()
    return len(changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("candidates", type=Path)
    parser.add_argument("covers", type=Path)
    args = parser.parse_args()
    items = json.loads(args.candidates.read_text(encoding="utf-8"))["items"]
    count = prepare_update(args.page, items, args.covers)
    print(f"Prepared {count} new v4 cards for review.")


if __name__ == "__main__":
    main()
