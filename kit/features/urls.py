"""List the web links in the library, grouped by document. Addresses are shown, never opened."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Links"
ORDER = 70

_MARKDOWN_LINK = re.compile(r"\[([^\]\n]*)\]\(\s*<?(https?://[^\s)>]+)>?[^)\n]*\)", re.IGNORECASE)
_BARE = re.compile(r"https?://[^\s<>\[\]()\"'`]+", re.IGNORECASE)
_TRAILING = ".,;:!?*_"


def _document_text(document):
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, KeyError, UnicodeDecodeError):
        passages = document.get("passages", [])
        return "\n".join(p["text"] if isinstance(p, dict) else p for p in passages)


def find_links(text):
    """Return [(address, link text or "", count)] in order of first appearance."""
    found = {}

    def add(address, label):
        address = address.rstrip(_TRAILING)
        if not re.fullmatch(r"https?://[^/?#\s]+.*", address, re.IGNORECASE):
            return
        entry = found.setdefault(address, [label, 0])
        entry[1] += 1
        if not entry[0] and label:
            entry[0] = label

    def markdown(match):
        add(match[2], match[1].strip())
        return " " * len(match[0])

    rest = _MARKDOWN_LINK.sub(markdown, text)
    for match in _BARE.finditer(rest):
        add(match[0], "")
    return [(address, label, count) for address, (label, count) in found.items()]


def links_by_document(data_dir):
    """Return [(title, links)] for each document that has addresses."""
    groups = []
    for document in library.list_all(data_dir):
        links = find_links(_document_text(document))
        if links:
            groups.append((document["title"], links))
    return groups


def _item(address, label, count):
    shown = html.escape(address)
    text = f"{html.escape(label)}: {shown}" if label else shown
    suffix = f" (×{count})" if count > 1 else ""
    return f"<li>{text}{suffix}</li>"


def handle(request):
    try:
        groups = links_by_document(request.config.data_dir)
    except Exception as error:
        return html.page(request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500)
    if not groups:
        return html.page(request, TITLE, "<p>No links</p>")
    sections = []
    for title, links in groups:
        items = "".join(_item(*link) for link in links)
        sections.append(f'<section class="card"><h2>{html.escape(title)}</h2><ul>{items}</ul></section>')
    return html.page(request, TITLE, "".join(sections))
