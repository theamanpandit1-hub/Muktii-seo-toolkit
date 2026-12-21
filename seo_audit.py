#!/usr/bin/env python3
"""A small command-line auditor for HTML SEO signals."""
from __future__ import annotations

import argparse
import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError

MAX_BYTES = 2 * 1024 * 1024


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.headings = []
        self.images = []
        self.links = []
        self.meta = {}
        self.canonical = []
        self.lang = ""
        self._title = None
        self._heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang") or ""
        elif tag == "title":
            self._title = []
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = (tag, [])
        elif tag == "meta":
            key = (attrs.get("name") or attrs.get("property") or "").lower().strip()
            if key:
                self.meta.setdefault(key, []).append(attrs.get("content") or "")
        elif tag == "link":
            if "canonical" in (attrs.get("rel") or "").lower().split():
                self.canonical.append(attrs.get("href") or "")
        elif tag == "img":
            self.images.append({"src": attrs.get("src") or "", "alt": attrs.get("alt")})
        elif tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])

    def handle_data(self, data):
        if self._title is not None:
            self._title.append(data)
        if self._heading is not None:
            self._heading[1].append(data)

    def handle_endtag(self, tag):
        if tag == "title" and self._title is not None:
            self.titles.append(" ".join("".join(self._title).split()))
            self._title = None
        if self._heading is not None and tag == self._heading[0]:
            self.headings.append({"level": tag, "text": " ".join("".join(self._heading[1]).split())})
            self._heading = None


def audit(html: str, source: str = "") -> dict:
    """Return source information, observed signals and advisory findings."""
    parser = PageParser()
    parser.feed(html)
    parser.close()
    def first(key):
        return next(iter(parser.meta.get(key, [])), "").strip()
    checks = []
    def check(name, status, message):
        checks.append({"name": name, "status": status, "message": message})

    title = parser.titles[0] if parser.titles else ""
    desc = first("description")
    h1 = [h["text"] for h in parser.headings if h["level"] == "h1"]
    missing_alt = [im["src"] for im in parser.images if im["alt"] is None]
    check("title", "pass" if title else "warning",
          f"Title: {title}" if title else "No non-empty title found.")
    if len(parser.titles) > 1:
        check("title_duplicates", "warning", "Multiple title elements were found.")
    if title and len(title) > 65:
        check("title_length", "info", f"Title has {len(title)} characters; consider a concise title.")
    check("description", "pass" if desc else "warning",
          f"Description: {desc}" if desc else "No non-empty meta description found.")
    if desc and len(desc) > 160:
        check("description_length", "info", f"Description has {len(desc)} characters; review for concision.")
    if len(parser.meta.get("description", [])) > 1:
        check("description_duplicates", "warning", "Multiple meta descriptions were found.")
    check("h1", "pass" if len(h1) == 1 and h1[0] else "info",
          f"{len(h1)} H1 elements found; review heading structure.")
    check("canonical", "pass" if len(parser.canonical) == 1 and parser.canonical[0].strip() else "info",
          f"Canonical values: {', '.join(parser.canonical)}" if parser.canonical else
          "No canonical element; add one when a preferred duplicate URL needs to be specified.")
    robots = [v.lower() for key in ("robots", "googlebot") for v in parser.meta.get(key, [])]
    directives = {part.strip() for value in robots for part in value.split(",")}
    hidden = "noindex" in directives or "none" in directives
    check("robots", "warning" if hidden else "info",
          "A meta index exclusion directive was found; verify that it is intentional." if hidden else
          "No meta noindex directive detected. This does not establish indexability.")
    check("language", "pass" if parser.lang.strip() else "info",
          f"Page language: {parser.lang}" if parser.lang.strip() else "HTML language is not declared.")
    check("image_alt", "warning" if missing_alt else "pass",
          f"{len(missing_alt)} of {len(parser.images)} images lack an alt attribute. Decorative images may use alt=\"\".")
    og_missing = [k for k in ("og:title", "og:description", "og:image") if not first(k)]
    check("open_graph", "info" if og_missing else "pass",
          "Missing social metadata: " + ", ".join(og_missing) if og_missing else "Basic Open Graph metadata is present.")
    return {
        "source": source,
        "signals": {"title": title, "description": desc, "canonical": parser.canonical,
                    "robots_meta": robots, "headings": parser.headings,
                    "image_count": len(parser.images), "images_without_alt": missing_alt,
                    "links_count": len(parser.links), "language": parser.lang},
        "checks": checks,
        "limitations": "Static HTML checks only; no rendering, ranking prediction, crawl or Google indexing verification."
    }


def load_source(source: str) -> tuple[str, str]:
    if source.lower().startswith(("http://", "https://")):
        parsed = urlsplit(source)
        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Provide a valid public http(s) URL without credentials.")
        request = Request(source, headers={"User-Agent": "MuktiiSEOAudit/0.1"})
        with urlopen(request, timeout=15) as response:
            kind = response.headers.get_content_type()
            if kind not in ("text/html", "application/xhtml+xml"):
                raise ValueError(f"Expected HTML, received {kind}.")
            raw = response.read(MAX_BYTES + 1)
            encoding = response.headers.get_content_charset() or "utf-8"
            source = response.geturl()
    else:
        with Path(source).open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        encoding = "utf-8-sig"
    if len(raw) > MAX_BYTES:
        raise ValueError("HTML exceeds the 2 MiB input limit.")
    try:
        decoded = raw.decode(encoding, errors="replace")
    except LookupError:
        decoded = raw.decode("utf-8", errors="replace")
    return decoded, source


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect SEO signals in a public webpage or a local HTML file.")
    parser.add_argument("source", help="Public http(s) URL or local HTML file")
    parser.add_argument("--json", action="store_true", help="Print a machine-readable JSON report")
    args = parser.parse_args(argv)
    try:
        html, source = load_source(args.source)
        result = audit(html, source)
    except (OSError, ValueError, URLError) as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=True, indent=2))
    else:
        print(f"MUKTII SEO Audit | {result['source']}")
        for item in result["checks"]:
            print(f"[{item['status'].upper()}] {item['name']}: {item['message']}")
        print("\n" + result["limitations"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
