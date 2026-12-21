"""Show the documents that changed most recently."""

from datetime import datetime
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Recent"
ORDER = 85
LIMIT = 10


def _modified(document):
    """File modification time, or None if the file cannot be read."""
    try:
        return Path(document["path"]).stat().st_mtime
    except (OSError, ValueError):
        return None


def compute(documents):
    """Return up to LIMIT (document, mtime) pairs, newest first. Missing files go last."""
    rows = [(doc, _modified(doc)) for doc in documents]
    rows.sort(
        key=lambda item: (
            item[1] is None,
            -(item[1] or 0),
            item[0]["title"].casefold(),
            item[0]["id"],
        )
    )
    return rows[:LIMIT]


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
        f"<tr><td>{html.escape(doc['title'])}</td><td>{html.escape(doc['path'])}</td>"
        f"<td>{html.escape(_when(mtime))}</td></tr>"
        for doc, mtime in compute(documents)
    )
    body = f"<table><tr><th>Title</th><th>Path</th><th>Changed</th></tr>{rows}</table>"
    return html.page(request, TITLE, body)
