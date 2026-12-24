#!/usr/bin/env python3
"""Build content/site.json from the current static pages."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def inner(html: str, pattern: str) -> str:
    match = re.search(pattern, html, re.S)
    if not match:
        raise SystemExit(f"missing pattern: {pattern}")
    return match.group(1).strip()


def text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html)).strip()


class MakingParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lede = ""
        self.sections: list[dict] = []
        self._section = None
        self._track = None
        self._piece = None
        self._capture = None
        self._buf = ""
        self._in_h1 = False
        self._in_lede = False
        self._in_h2 = False
        self._in_h3 = False
        self._in_note = False
        self._in_plate_title = False
        self._in_plate_meta = False
        self._in_jump = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self._in_h1 = True
        elif tag == "p" and attrs.get("class") == "lede":
            self._in_lede = True
            self._buf = ""
        elif tag == "nav" and attrs.get("class") == "jump":
            self._in_jump = True
        elif tag == "section" and "section" in attrs.get("class", "").split():
            self._section = {
                "id": attrs.get("id", ""),
                "heading": "",
                "kind": "gallery",
                "wide": False,
                "tracks": [],
                "pieces": [],
            }
        elif tag == "h2" and self._section is not None:
            self._in_h2 = True
            self._buf = ""
        elif tag == "article" and attrs.get("class") == "track":
            self._section["kind"] = "music"
            self._track = {"title": "", "note": "", "audio": "", "cover": None, "alt": ""}
        elif tag == "h3" and self._track is not None:
            self._in_h3 = True
            self._buf = ""
        elif tag == "p" and attrs.get("class") == "note" and self._track is not None:
            self._in_note = True
            self._buf = ""
        elif tag == "audio" and self._track is not None:
            src = attrs.get("src", "")
            self._track["audio"] = src.replace("../", "")
        elif tag == "div" and attrs.get("class") == "gallery" or (
            tag == "div" and attrs.get("class") == "gallery wide"
        ):
            if self._section is not None:
                self._section["wide"] = "wide" in attrs.get("class", "").split()
        elif tag == "button" and "piece" in attrs.get("class", "").split():
            self._piece = {
                "title": attrs.get("data-title", ""),
                "materials": attrs.get("data-materials", ""),
                "alt": attrs.get("data-alt", ""),
                "image": None,
                "width": None,
                "height": None,
                "ratio": "11",
            }
        elif tag == "span" and self._piece is not None and "slot" in attrs.get("class", "").split():
            classes = attrs.get("class", "").split()
            for name in classes:
                if name.startswith("ratio-"):
                    self._piece["ratio"] = name.split("-", 1)[1]
        elif tag == "img" and self._piece is not None:
            src = attrs.get("src", "")
            self._piece["image"] = src.replace("../", "")
            self._piece["width"] = int(attrs["width"]) if attrs.get("width") else None
            self._piece["height"] = int(attrs["height"]) if attrs.get("height") else None
            if attrs.get("alt"):
                self._piece["alt"] = attrs.get("alt")
        elif tag == "span" and attrs.get("class") == "plate-title":
            self._in_plate_title = True
            self._buf = ""
        elif tag == "span" and attrs.get("class") == "plate-meta":
            self._in_plate_meta = True
            self._buf = ""

    def handle_endtag(self, tag):
        if tag == "p" and self._in_lede:
            self.lede = self._buf.strip()
            self._in_lede = False
        elif tag == "h2" and self._in_h2 and self._section is not None:
            self._section["heading"] = self._buf.strip()
            self._in_h2 = False
        elif tag == "h3" and self._in_h3 and self._track is not None:
            self._track["title"] = self._buf.strip()
            self._in_h3 = False
        elif tag == "p" and self._in_note and self._track is not None:
            self._track["note"] = self._buf.strip()
            self._in_note = False
        elif tag == "article" and self._track is not None:
            self._section["tracks"].append(self._track)
            self._track = None
        elif tag == "span" and self._in_plate_title:
            if self._piece is not None and not self._piece["title"]:
                self._piece["title"] = self._buf.strip()
            self._in_plate_title = False
        elif tag == "span" and self._in_plate_meta:
            self._in_plate_meta = False
        elif tag == "button" and self._piece is not None:
            self._section["pieces"].append(self._piece)
            self._piece = None
        elif tag == "section" and self._section is not None:
            self.sections.append(self._section)
            self._section = None
        elif tag == "nav" and self._in_jump:
            self._in_jump = False

    def handle_data(self, data):
        if self._in_lede or self._in_h2 or self._in_h3 or self._in_note or self._in_plate_title or self._in_plate_meta:
            self._buf += data


def parse_making() -> dict:
    parser = MakingParser()
    parser.feed(read("making/index.html"))
    return {"lede": parser.lede, "sections": parser.sections}


def parse_writing() -> dict:
    html = read("writing/index.html")
    lede = text(inner(html, r'<p class="lede">(.*?)</p>'))
    essays = []
    for block in re.findall(r'<li class="mono-row">(.*?)</li>', html, re.S):
        href = inner(block, r'<a href="([^"]+)"')
        slug = href.split("/")[0]
        metas = [text(m) for m in re.findall(r'<span class="rail-meta">(.*?)</span>', block, re.S)]
        essays.append(
            {
                "slug": slug,
                "number": text(inner(block, r'<span class="rail-no">(.*?)</span>')),
                "kind": metas[0] if metas else "Essay",
                "date": metas[1] if len(metas) > 1 else "",
                "topics": metas[2] if len(metas) > 2 else "",
                "title": text(inner(block, r'<span class="essay-title">(.*?)</span>')),
                "author": text(inner(block, r'<span class="meta">(.*?)</span>')),
            }
        )
    pages = {}
    for essay in essays:
        page = read(f"writing/{essay['slug']}/index.html")
        essay["pageTitle"] = text(inner(page, r"<title>(.*?)</title>"))
        essay["kicker"] = text(inner(page, r'<p class="kicker">(.*?)</p>'))
        essay["bodyHtml"] = inner(page, r'<div class="prose reader">(.*?)</div>\s*</main>')
        pages[essay["slug"]] = True
    return {"lede": lede, "essays": essays}


def parse_building() -> dict:
    html = read("building/index.html")
    lede = text(inner(html, r'<p class="lede">(.*?)</p>'))
    projects = []
    for block in re.findall(r'<article class="spec"[^>]*>(.*?)</article>', html, re.S):
        ident = re.search(r'id="([^"]+)"', block)
        article_open = re.search(r'<article class="spec"([^>]*)>', html)
        kicker_html = inner(block, r'<p class="kicker">(.*?)</p>')
        placeholder = "[PLACEHOLDER]" in kicker_html
        number = text(re.sub(r"<span class=\"mark\">.*?</span>", "", kicker_html))
        href = None
        link = re.search(r'<a class="code" href="([^"]+)"', block)
        if link:
            href = link.group(1)
        body_ps = re.findall(r"<p(?: class=\"meta\")?>(.*?)</p>", inner(block, r'<div class="body">(.*?)</div>'), re.S)
        summary = text(body_ps[0]) if body_ps else ""
        role = text(body_ps[1]).replace("Role · ", "") if len(body_ps) > 1 else ""
        projects.append(
            {
                "id": re.search(r'<article class="spec" id="([^"]+)"', html[html.find(block) - 80 : html.find(block) + 20] or "") ,
                "number": number,
                "title": text(inner(block, r"<h2>(.*?)</h2>")),
                "href": href,
                "summary": summary,
                "role": role,
                "placeholder": placeholder,
            }
        )
    # ids from original articles
    ids = re.findall(r'<article class="spec" id="([^"]+)">', html)
    for project, ident in zip(projects, ids):
        project["id"] = ident
    return {"lede": lede, "projects": projects}


def parse_now() -> dict:
    html = read("now/index.html")
    lede = text(inner(html, r'<p class="lede">(.*?)</p>'))
    heading = text(inner(html, r'<h2 class="sr-only">(.*?)</h2>'))
    rows = []
    for block in re.findall(r'<article class="mono-row">(.*?)</article>', html, re.S):
        rows.append(
            {
                "number": text(inner(block, r'<span class="rail-no">(.*?)</span>')),
                "label": text(inner(block, r'<span class="rail-meta">(.*?)</span>')),
                "text": text(inner(block, r"<p>(.*?)</p>")),
            }
        )
    updated = text(inner(html, r'<p class="meta">(.*?)</p>'))
    return {"lede": lede, "heading": heading, "rows": rows, "updated": updated}


def parse_about() -> dict:
    html = read("about/index.html")
    portrait = re.search(r'<img src="([^"]+)" alt="([^"]*)"', html)
    links = []
    for block in re.findall(r'<li class="mono-row">(.*?)</li>', html, re.S):
        label = text(inner(block, r'<span class="rail-meta">(.*?)</span>'))
        if label == "CV":
            href = re.search(r'href="([^"]+)"', block).group(1).replace("../", "")
            links.append({"label": "CV", "kind": "cv", "href": href})
        else:
            href = re.search(r'href="([^"]+)"', block).group(1)
            text_label = text(inner(block, r"<a [^>]*>(.*?)</a>"))
            links.append({"label": label, "kind": "link", "href": href, "text": text_label})
    return {
        "name": text(inner(html, r'<p class="lede">(.*?)</p>')),
        "portrait": portrait.group(1).replace("../", ""),
        "portraitAlt": portrait.group(2),
        "links": links,
    }


def main() -> None:
    data = {
        "making": parse_making(),
        "writing": parse_writing(),
        "building": parse_building(),
        "now": parse_now(),
        "about": parse_about(),
    }
    out = ROOT / "content" / "site.json"
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
