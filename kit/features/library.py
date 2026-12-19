"""List the library documents, open one, and remove one from the index."""

from pathlib import Path

from kit import html
from kit.app import Response
from kit.core import library

TITLE = "Library"
ORDER = 30


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def _listing(request, message=""):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    if not documents:
        return html.page(request, TITLE, f"{message}<p>The library has no documents.</p>")
    rows = ""
    for doc in documents:
        doc_id = html.escape(doc["id"], quote=True)
        rows += (
            '<article class="card">'
            f'<h2><a href="/library?id={doc_id}">{html.escape(doc["title"])}</a></h2>'
            f'<p class="cite">{html.escape(doc["path"])} | {len(doc.get("passages", []))} passages</p>'
            f'<form method="post" action="/library"><input type="hidden" name="id" value="{doc_id}">'
            '<button type="submit" name="action" value="remove">Remove</button></form>'
            "</article>"
        )
    return html.page(request, TITLE, message + rows)


def _confirm(request, document):
    doc_id = html.escape(document["id"], quote=True)
    body = (
        f'<div class="card"><p>Remove <strong>{html.escape(document["title"])}</strong> from the library? '
        "The file on the disk does not change.</p>"
        f'<form method="post" action="/library"><input type="hidden" name="id" value="{doc_id}">'
        '<button type="submit" name="action" value="confirm-remove">Confirm remove</button> '
        '<a href="/library">Cancel</a></form></div>'
    )
    return html.page(request, "Remove document", body)


def _detail(request, document):
    body = (
        f'<p class="cite">{html.escape(document["path"])}</p>'
        f'<div class="card"><pre style="white-space: pre-wrap">{html.escape(_text(document))}</pre></div>'
        '<p><a href="/library">Back to the library</a></p>'
    )
    return html.page(request, document["title"], body)


def _not_found(request):
    return html.page(
        request, "Document not found", '<p class="error">This document is not in the library.</p>', status=404
    )


def handle(request):
    data_dir = request.config.data_dir
    if request.method == "POST":
        document = library.get(data_dir, request.form.get("id", ""))
        action = request.form.get("action", "")
        if document is None:
            return _not_found(request)
        if action == "remove":
            return _confirm(request, document)
        if action == "confirm-remove":
            library.remove(data_dir, document["id"])
            return Response(status=303, headers={"Location": "/library"})
        return _listing(request, '<p class="error">Unknown action.</p>')
    if "id" in request.query:
        document = library.get(data_dir, request.query["id"])
        return _detail(request, document) if document else _not_found(request)
    return _listing(request)
