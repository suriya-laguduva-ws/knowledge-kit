"""List the web links in the library, grouped by document."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Links"
ORDER = 90

_MARKDOWN = re.compile(r"\[([^\]\n]*)\]\(\s*(https?://[^\s)]+)[^)]*\)")
_BARE = re.compile(r"https?://[^\s<>\"'\[\]()]+")
_TRAILING = ".,;:!?*_"


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def _clean(address):
    return address.rstrip(_TRAILING)


def extract(text):
    """Return [{"address", "text", "count"}] in order of first appearance. Text is "" for a bare address."""
    found = []
    for match in _MARKDOWN.finditer(text):
        found.append((match.start(), match.group(1).strip(), _clean(match.group(2))))
    remainder = _MARKDOWN.sub(lambda m: " " * len(m.group(0)), text)
    for match in _BARE.finditer(remainder):
        address = _clean(match.group(0))
        if "//" in address and len(address.split("//", 1)[1]) > 0:
            found.append((match.start(), "", address))
    found.sort(key=lambda item: item[0])
    links = {}
    for _, label, address in found:
        link = links.setdefault(address, {"address": address, "text": "", "count": 0})
        link["count"] += 1
        if label and not link["text"]:
            link["text"] = label
    return list(links.values())


def collect(documents):
    """Return [(document, links)] for the documents that have links."""
    result = []
    for doc in documents:
        links = extract(_text(doc))
        if links:
            result.append((doc, links))
    return result


def _render(link):
    address = html.escape(link["address"])
    label = f'{html.escape(link["text"])} - ' if link["text"] else ""
    count = f' (x{link["count"]})' if link["count"] > 1 else ""
    return f"<li>{label}<code>{address}</code>{count}</li>"


def handle(request):
    try:
        documents = library.list_all(request.config.data_dir)
        groups = collect(documents)
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the links: {html.escape(str(error))}</p>', status=500
        )
    if not groups:
        return html.page(request, TITLE, "<p>No links</p>")
    body = "".join(
        f'<h2>{html.escape(doc["title"])}</h2><ul>' + "".join(_render(link) for link in links) + "</ul>"
        for doc, links in groups
    )
    return html.page(request, TITLE, body)
