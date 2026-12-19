"""Show the markdown headings of a document as an indented tree."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Outline"
ORDER = 32

_ATX = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*")
_SETEXT = re.compile(r" {0,3}(=+|-+)[ \t]*")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_INDENT_EM = 1.5


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def headings(text):
    """Return (level, title) pairs for the headings outside code fences."""
    found = []
    fence = ""
    previous = ""
    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            previous = ""
            continue
        atx = _ATX.fullmatch(line)
        if atx:
            title = re.sub(r"(?:^|[ \t]+)#+$", "", atx[2] or "").strip()
            if title:
                found.append((len(atx[1]), title))
            previous = ""
            continue
        if previous and _SETEXT.fullmatch(line):
            found.append((1 if line.strip()[0] == "=" else 2, previous))
            previous = ""
            continue
        previous = "" if line.startswith(("    ", "\t")) else line.strip()
    return found


def _tree(found):
    items = "".join(
        f'<li style="margin-left: {(level - 1) * _INDENT_EM}em" data-level="{level}">{html.escape(title)}</li>'
        for level, title in found
    )
    return f'<ul class="outline" style="list-style: none; padding-left: 0">{items}</ul>'


def _picker(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    if not documents:
        return html.page(request, TITLE, "<p>The library has no documents.</p>")
    rows = "".join(
        f'<li><a href="/outline?id={html.escape(doc["id"], quote=True)}">{html.escape(doc["title"])}</a></li>'
        for doc in documents
    )
    return html.page(request, TITLE, f"<p>Choose a document.</p><ul>{rows}</ul>")


def handle(request):
    if "id" not in request.query:
        return _picker(request)
    document = library.get(request.config.data_dir, request.query["id"])
    if document is None:
        return html.page(
            request, "Document not found", '<p class="error">This document is not in the library.</p>', status=404
        )
    found = headings(_text(document))
    body = _tree(found) if found else "<p>No headings</p>"
    body += '<p><a href="/outline">Back to the document list</a></p>'
    return html.page(request, f"Outline: {document['title']}", body)
