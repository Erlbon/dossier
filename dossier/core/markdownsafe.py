"""What may be shown of a Markdown file, and what may be done with its links (spec V4: the safe subset).

Raw HTML in a Markdown file is shown as text, never as markup: a ``<script>``, a ``<form>`` or an ``<img>`` that points somewhere
stays a harmless string. (Code blocks and code spans are left alone, so their ``<`` stays a ``<``; the autolink ``<https://...>`` keeps
working.) Links are limited to ``http``, ``https``, ``mailto`` and paths on this computer; anything else (``javascript:``, ``file:``
on another host, ``data:``...) is refused. A file over 256 KB is not rendered: it is shown as its source. Text is drawn on the window's
own thread, so what takes Qt many seconds there is kept off the page (``slow_to_render``, ``plain_page``).
Qt-free; the window draws it.
"""
from __future__ import annotations

import os
import re
from typing import Optional
from urllib.parse import unquote, urlparse

from .platform import is_full_path

MAX_RENDER = 256 * 1024
MAX_PARTS = 10_000                                              # table cells and rows, list items (4 each), pictures (20 each): 2 to 3 s in Qt
_TABLE_ROW = re.compile(r"^[^\n|]*\|", re.M)
_LIST_ITEM = re.compile(r"^[ \t>]*(?:[-+*]|\d{1,9}[.)])[ \t]", re.M)
_HELD = re.compile(r"\x00(\d+)\x00")
MAX_PLAIN = 8_000_000
MAX_LINES = 300_000
_LONG_WORD = re.compile(r"\S{2000}")                            # Qt's time grows with the square of a word's and a line's length
_LONG_LINE = re.compile(r"[^\n]{50000}")
WEB = ("http", "https")
_FENCE = re.compile(r"^(?P<mark>`{3,}|~{3,})[^\n]*\n.*?^(?P=mark)[ \t]*$", re.S | re.M)
_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1", re.S)
_AUTOLINK = re.compile(r"<((?:https?://|mailto:)[^\s<>]+)>")


def too_big(size: int) -> bool:
    return size > MAX_RENDER


def slow_to_render(markdown: str) -> bool:
    parts = (markdown.count("|") + len(_TABLE_ROW.findall(markdown)) + 4 * len(_LIST_ITEM.findall(markdown))
             + 20 * markdown.count("!["))
    return parts > MAX_PARTS or _LONG_WORD.search(markdown) is not None


def plain_page(text: str) -> tuple:
    """``(text, cut)``: at most the first ``MAX_PLAIN`` characters and ``MAX_LINES`` lines, very long words and lines broken up."""
    lines = text[:MAX_PLAIN].split("\n", MAX_LINES)
    cut = len(text) > MAX_PLAIN or len(lines) > MAX_LINES
    page = "\n".join(lines[:MAX_LINES])
    for long in (_LONG_WORD, _LONG_LINE):
        page = long.sub(lambda m: m.group() + "\n", page)
    return page, cut


def _escape_plain(text: str) -> str:
    keep = []

    def hold(m: "re.Match") -> str:
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    text = _AUTOLINK.sub(hold, text.replace("\x00", "\ufffd"))
    return _HELD.sub(lambda m: keep[int(m.group(1))], text.replace("<", "&lt;"))


def escape_html(markdown: str) -> str:
    """The Markdown with every raw ``<`` turned into ``&lt;`` outside code, so the renderer shows HTML as text."""
    out = []
    pos = 0
    for fence in _FENCE.finditer(markdown):
        out.append(_escape_spans(markdown[pos:fence.start()]))
        out.append(fence.group(0))
        pos = fence.end()
    out.append(_escape_spans(markdown[pos:]))
    return "".join(out)


def _escape_spans(text: str) -> str:
    out = []
    pos = 0
    for span in _SPAN.finditer(text):
        out.append(_escape_plain(text[pos:span.start()]))
        out.append(span.group(0))
        pos = span.end()
    out.append(_escape_plain(text[pos:]))
    return "".join(out)


def classify_link(url: str, base_dir: str = "") -> tuple:
    """``(kind, target)``: ``web`` (http or https), ``mail``, ``file`` (a path on this computer, made absolute against ``base_dir``),
    ``anchor`` (a heading in the same file) or ``("", "")`` for a link that is refused."""
    url = (url or "").strip()
    if not url:
        return "", ""
    if url.startswith("#"):
        return "anchor", url[1:]
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if len(scheme) == 1 and url[1:2] in (":",):                     # C:\folder\file: a drive letter, not a scheme
        return "file", url
    if scheme in WEB and parsed.netloc:
        return "web", url
    if scheme == "mailto" and parsed.path:
        return "mail", url
    if scheme == "file" and not parsed.netloc:
        path = unquote(parsed.path)
        if re.match(r"^/[A-Za-z]:", path):
            path = path[1:]
        return "file", os.path.normpath(path)
    if scheme:
        return "", ""                                               # javascript:, data:, ftp:, anything else
    path = unquote(parsed.path)
    if not path:
        return "", ""
    full = path if is_full_path(path) else os.path.join(base_dir, path)
    return "file", os.path.normpath(full)


def local_target(url: str, base_dir: str) -> Optional[str]:
    kind, target = classify_link(url, base_dir)
    return target if kind == "file" else None
