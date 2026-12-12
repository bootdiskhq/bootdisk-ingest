"""Read-only observations from HjemmePC HTML menu pages.

This first profile is intentionally conservative: it turns individual HTML
detail pages into source-post candidates and leaves aggregate menu sections
unresolved. Original HTML bytes are hashed before any text projection.
"""
from __future__ import annotations

import hashlib
import html
import posixpath
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit


class MenuPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.title_depth = 0
        self.parts = []
        self.links = []
        self._link = None
        self._skip_depth = 0
        self._bold_depth = 0
        self._bold_text = []
        self._section = None
        self.bold_records = []

    def handle_starttag(self, tag, attrs):
        attrs = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in {"p", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n")
        if tag == "title":
            self.title_depth += 1
        if tag in {"b", "strong"}:
            self._bold_depth += 1
            if self._bold_depth == 1:
                self._bold_text = []
        if tag == "area" and attrs.get("href"):
            self.links.append({"href": attrs["href"], "label": html.unescape(attrs.get("alt", ""))})
        if tag == "a":
            self._link = {"href": attrs.get("href", ""), "label": []}
        if tag == "img" and attrs.get("alt") and self._link is not None:
            self._link["label"].append(attrs["alt"])

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if tag in {"p", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n")
        if tag == "title" and self.title_depth:
            self.title_depth -= 1
        if tag in {"b", "strong"} and self._bold_depth:
            self._bold_depth -= 1
            if self._bold_depth == 0:
                if self._section is not None:
                    self._finish_section()
                heading = " ".join(" ".join(self._bold_text).split()).strip(" :\t\r\n")
                self._section = {"title": heading, "text": [], "links": []}
        if tag == "a" and self._link is not None:
            self._link["label"] = " ".join(self._link["label"]).strip()
            self.links.append(self._link)
            if self._section is not None and self._bold_depth == 0:
                self._section["links"].append(dict(self._link))
            self._link = None

    def handle_data(self, data):
        if self._skip_depth:
            return
        value = " ".join(data.split())
        if not value:
            return
        self.parts.append(value)
        if self.title_depth:
            self.title.append(value)
        if self._bold_depth:
            self._bold_text.append(value)
        elif self._section is not None:
            self._section["text"].append(value)
        if self._link is not None:
            self._link["label"].append(value)

    def _finish_section(self):
        if self._section is None:
            return
        self._section["text"] = " ".join(self._section["text"]).strip()
        self._section["links"] = [link for link in self._section["links"] if link.get("href")]
        if self._section["title"]:
            self.bold_records.append(self._section)
        self._section = None

    def finish(self):
        self._finish_section()


def parse_page(raw: bytes, source_path: str) -> dict:
    """Return a faithful, plain-text projection with byte-level evidence."""
    try:
        source = raw.decode("cp1252")
    except UnicodeDecodeError:
        source = raw.decode("cp1252", errors="replace")
    parser = MenuPage()
    parser.feed(source)
    parser.finish()
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", " ".join(parser.parts))
    text = re.sub(r"\n{2,}", "\n", text).strip()
    title = re.sub(r"\s+", " ", " ".join(parser.title)).strip()
    return {
        "path": source_path,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "size": len(raw),
        "title": html.unescape(title),
        "text": html.unescape(text),
        "links": [
            {
                "href": item["href"],
                "label": html.unescape(item["label"]),
            }
            for item in parser.links
            if item["href"]
        ],
        "bold_records": parser.bold_records,
    }


def resolve_local_link(page_path: str, href: str) -> str | None:
    """Resolve a local HTML href without allowing traversal or external URLs."""
    parts = urlsplit(href.strip())
    if parts.scheme or parts.netloc or not parts.path or "\\" in parts.path:
        return None
    decoded = unquote(parts.path, encoding="cp1252", errors="replace")
    target = posixpath.normpath(
        decoded.lstrip("/") if decoded.startswith("/")
        else posixpath.join(posixpath.dirname(page_path), decoded)
    )
    if target in ("", ".", "..") or target.startswith("../") or target.startswith("/"):
        return None
    return target


def is_download(href: str) -> bool:
    suffix = posixpath.splitext(urlsplit(href).path)[1].lower()
    return suffix in {".exe", ".zip", ".cab", ".rar", ".arj", ".7z", ".iso"}
