#!/usr/bin/env python3
"""Apply the storefront upgrade to the current Styvoa Firebase Hosting public directory."""

import argparse
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlencode

PAGES = ("index", "shop", "product", "cart", "checkout", "payment", "account")
ROOT = Path(__file__).resolve().parent
START = "<!-- sty-marketplace:start -->"
END = "<!-- sty-marketplace:end -->"
HOME_START = "<!-- sty-home-shopping:start -->"
HOME_END = "<!-- sty-home-shopping:end -->"
DEPARTMENTS = (
    ("Furniture", "furniture"),
    ("Lighting", "lighting & electrical"),
    ("Kitchen & dining", "kitchen & dining"),
    ("Storage", "storage & organization"),
    ("Wall décor", "wall décor"),
    ("Rugs & curtains", "rugs & curtains"),
)


def category_navigation():
    links = [('<a href="/shop.html">All products</a>')]
    for label, department in DEPARTMENTS:
        href = "/shop.html?" + urlencode({"department": department})
        links.append(f'<a href="{escape(href)}">{escape(label)}</a>')
    links.append('<a href="/shop.html?saved=1">Wishlist</a>')
    return (
        START + '<nav class="sty-market-links" aria-label="Shop departments">'
        + "".join(links) + "</nav>" + END
    )


def home_shopping():
    tiles = []
    for label, department in DEPARTMENTS:
        href = "/shop.html?" + urlencode({"department": department})
        tiles.append(f'<a href="{escape(href)}">{escape(label)}<span aria-hidden="true">↗</span></a>')
    return (
        HOME_START + '<section class="sty-home-shopping" aria-labelledby="sty-home-shop-title">'
        '<div><h2 id="sty-home-shop-title">Shop by department</h2>'
        '<a href="/shop.html">Browse all products</a></div>'
        '<nav aria-label="Browse shop departments">' + "".join(tiles) + "</nav></section>" + HOME_END
    )


def transform(source, page, css):
    source = re.sub(re.escape(HOME_START) + r".*?" + re.escape(HOME_END), "", source, flags=re.S)
    source = re.sub(re.escape(START) + r".*?" + re.escape(END), "", source, flags=re.S)
    source = re.sub(r'<style id="sty-marketplace">.*?</style>\n?', "", source, flags=re.S)
    source = re.sub(r'<script defer src="/sty-marketplace-catalog-v1\.js"></script>', "", source)
    source = re.sub(r'<script defer src="/sty-marketplace-browse-v2\.js"></script>', "", source)
    markers = ('id="sty-market-header"', "</head>", "</body>")
    if any(marker not in source for marker in markers):
        raise ValueError(f"{page}.html does not match the current Styvoa Hosting layout")

    def update_header(match):
        header = match[0]
        header = header.replace("Check order status", "Track order")
        return header + (category_navigation() if page in ("index", "shop", "product") else "")

    source, count = re.subn(
        r'<header\b[^>]*id="sty-market-header"[^>]*>.*?</header>',
        update_header, source, count=1, flags=re.S,
    )
    if count != 1:
        raise ValueError(f"{page}.html has an incomplete shopping header")
    source = re.sub(
        r'<body(?: data-sty-storefront="[^"]+")?>',
        lambda match: f'<body data-sty-storefront="{page}">',
        source, count=1,
    )
    source = source.replace("</head>", f'<style id="sty-marketplace">\n{css}</style>\n</head>', 1)
    if page == "index":
        source, found = re.subn(
            r'(<section\b[^>]*id="sty-departments"[^>]*>)',
            lambda match: home_shopping() + match[0], source, count=1,
        )
        if not found:
            raise ValueError("index.html is missing its department section")
    if page == "shop":
        if 'id="instant-catalog"' not in source:
            raise ValueError("shop.html is missing the current instant catalog")
        source = re.sub(r'<script[^>]+src="/styvoa-shop-refine-v19\.js[^"]*"[^>]*></script>', "", source)
        source = source.replace("</body>", '<script defer src="/sty-marketplace-catalog-v1.js"></script></body>', 1)
    if page != "payment":
        source = source.replace("</body>", '<script defer src="/sty-marketplace-browse-v2.js"></script></body>', 1)
    return source


def search_names(shop):
    snapshot = re.search(r'<script type="application/json" id="sty-v3-data">(.*?)</script>', shop, re.S)
    if snapshot is None:
        raise ValueError("shop.html is missing its public catalog snapshot")
    rows = json.loads(snapshot[1])
    return sorted({row["name"].strip() for row in rows if isinstance(row.get("name"), str) and row["name"].strip()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public_directory", type=Path)
    args = parser.parse_args()
    public = args.public_directory.resolve()
    css = (ROOT / "marketplace.css").read_text(encoding="utf-8")
    changes = {}
    for page in PAGES:
        path = public / f"{page}.html"
        changes[path] = transform(path.read_text(encoding="utf-8"), page, css)
    changes[public / "sty-marketplace-catalog-v1.js"] = (ROOT / "catalog.js").read_text(encoding="utf-8")
    changes[public / "sty-marketplace-browse-v2.js"] = (ROOT / "browse.js").read_text(encoding="utf-8")
    changes[public / "sty-marketplace-search-v2.json"] = json.dumps(
        search_names(changes[public / "shop.html"]), ensure_ascii=False,
    )
    for path, contents in changes.items():
        temp = path.with_name(f".{path.name}.marketplace-tmp")
        temp.write_text(contents, encoding="utf-8")
        temp.replace(path)
    print(f"Updated {len(PAGES)} existing Styvoa pages in {public}")


if __name__ == "__main__":
    main()
