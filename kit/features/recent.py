"""List the documents whose files changed most recently."""

import os
from datetime import datetime

from kit import html
from kit.core import library

TITLE = "Recent"
ORDER = 85
LIMIT = 10


def _mtime(document):
    """File modification time as a float, or None if the file is not on the disk."""
    try:
        return os.stat(document["path"]).st_mtime
    except (OSError, ValueError):
        return None


def recent(documents, limit=LIMIT):
    """Return (document, mtime) pairs, newest first. Documents with no file come last."""
    rows = [(doc, _mtime(doc)) for doc in documents]
    found = sorted((r for r in rows if r[1] is not None), key=lambda r: (-r[1], r[0]["title"].casefold(), r[0]["id"]))
    missing = [r for r in rows if r[1] is None]
    return (found + missing)[:limit]


def _when(mtime):
    if mtime is None:
        return "File not found"
    try:
        return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
    except (OSError, OverflowError, ValueError):
        return "File not found"


def handle(request):
    try:
        documents = library.list_all(request.config.data_dir)
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500
        )
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty</p>")
    rows = "".join(
        f'<li><strong>{html.escape(doc["title"])}</strong> '
        f'<span class="cite">{html.escape(doc["path"])} - {html.escape(_when(mtime))}</span></li>'
        for doc, mtime in recent(documents)
    )
    return html.page(request, TITLE, f"<ol>{rows}</ol>")
