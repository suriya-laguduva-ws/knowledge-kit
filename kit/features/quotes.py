"""List every markdown block quote in the library, with its document and heading."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Quotes"
ORDER = 48

_ATX = re.compile(r" {0,3}#{1,6}(?:[ \t]+(.*?))?[ \t]*")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_QUOTE = re.compile(r" {0,3}> ?(.*)")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def quotes(text):
    """Return (heading, quote text) pairs for block quotes outside code fences."""
    found = []
    fence = ""
    heading = ""
    current = []

    def flush():
        if current:
            quote = "\n".join(current).strip()
            if quote:
                found.append((heading, quote))
            current.clear()

    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            flush()
            fence = marker[1]
            continue
        quote = _QUOTE.fullmatch(line)
        if quote:
            current.append(quote[1].rstrip())
            continue
        flush()
        atx = _ATX.fullmatch(line)
        if atx:
            heading = re.sub(r"(?:^|[ \t]+)#+$", "", atx[1] or "").strip() or heading
    flush()
    return found


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    items = []
    for document in documents:
        for heading, quote in quotes(_text(document)):
            under = f"<br><small>Under: {html.escape(heading)}</small>" if heading else ""
            items.append(
                f'<li><blockquote style="white-space: pre-wrap">{html.escape(quote)}</blockquote>'
                f"<small>Source: {html.escape(document['title'])}</small>{under}</li>"
            )
    if items:
        body = f'<ul class="quotes" style="list-style: none; padding-left: 0">{"".join(items)}</ul>'
    else:
        body = "<p>No quotes</p>"
    return html.page(request, TITLE, body)
