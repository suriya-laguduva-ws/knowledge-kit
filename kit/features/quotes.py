"""List the markdown block quotes of the library with their document and heading."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Quotes"
ORDER = 33

_ATX = re.compile(r" {0,3}#{1,6}(?:[ \t]+(.*?))?[ \t]*")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_QUOTE = re.compile(r" {0,3}>(?: ?)(.*)")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def extract(text):
    """Return (heading, quote) pairs for the block quotes outside code fences."""
    found = []
    heading = ""
    fence = ""
    lines = []
    current = ""

    def flush():
        if lines:
            quote = "\n".join(lines).strip()
            if quote:
                found.append((current, quote))
            lines.clear()

    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        quote = _QUOTE.fullmatch(line)
        if quote:
            if not lines:
                current = heading
            lines.append(quote[1].rstrip())
            continue
        flush()
        if marker:
            fence = marker[1]
            continue
        atx = _ATX.fullmatch(line)
        if atx:
            heading = re.sub(r"(?:^|[ \t]+)#+$", "", atx[1] or "").strip()
    flush()
    return found


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    items = []
    for document in documents:
        for heading, quote in extract(_text(document)):
            source = html.escape(document["title"])
            if heading:
                source += f" &rsaquo; {html.escape(heading)}"
            items.append(
                f'<blockquote style="white-space: pre-wrap">{html.escape(quote)}'
                f"<footer>{source}</footer></blockquote>"
            )
    body = "".join(items) if items else "<p>No quotes</p>"
    return html.page(request, TITLE, body)
