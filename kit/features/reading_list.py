"""Track which library documents the user has read: "to read", "reading" or "done"."""

from kit import html
from kit.app import Response
from kit.core import library, store

TITLE = "Reading list"
ORDER = 45
DATA_NAME = "reading-list"
STATUSES = ("to read", "reading", "done")
DEFAULT = STATUSES[0]


def _statuses(config):
    """Statuses of removed documents stay in the data file but are not shown. They return with the document."""
    try:
        data = store.load(config.data_dir, DATA_NAME, {})
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _status_of(statuses, document_id):
    status = statuses.get(document_id)
    return status if status in STATUSES else DEFAULT


def _row(document, current):
    doc_id = html.escape(document["id"], quote=True)
    options = "".join(
        f'<option value="{html.escape(status, quote=True)}"{" selected" if status == current else ""}>'
        f"{html.escape(status)}</option>"
        for status in STATUSES
    )
    return (
        '<article class="card">'
        f'<h3><a href="/library?id={doc_id}">{html.escape(document["title"])}</a></h3>'
        '<form method="post" action="/reading-list">'
        f'<input type="hidden" name="id" value="{doc_id}">'
        f'<select name="status" aria-label="Status">{options}</select> '
        '<button type="submit">Change</button></form></article>'
    )


def _render(request, message=""):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    if not documents:
        return html.page(request, TITLE, f"{message}<p>The library has no documents.</p>")
    statuses = _statuses(request.config)
    body = message
    for status in STATUSES:
        group = [d for d in documents if _status_of(statuses, d["id"]) == status]
        body += f"<section><h2>{html.escape(status.capitalize())} ({len(group)})</h2>"
        body += "".join(_row(d, status) for d in group) or "<p>No documents.</p>"
        body += "</section>"
    return html.page(request, TITLE, body)


def handle(request):
    if request.method != "POST":
        return _render(request)
    status = request.form.get("status", "")
    document = library.get(request.config.data_dir, request.form.get("id", ""))
    if document is None:
        return _render(request, '<p class="error">This document is not in the library.</p>')
    if status not in STATUSES:
        return _render(request, '<p class="error">Unknown status.</p>')
    statuses = _statuses(request.config)
    statuses[document["id"]] = status
    store.save(request.config.data_dir, DATA_NAME, statuses)
    return Response(status=303, headers={"Location": "/reading-list"})
