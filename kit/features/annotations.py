"""Personal notes about a document, kept apart from its text."""

from __future__ import annotations

import uuid
from datetime import datetime

from kit import html
from kit.app import Response
from kit.core import library, store

TITLE = "Annotations"
ORDER = 36
DATA_NAME = "annotations"


def _all(config):
    return store.load(config.data_dir, DATA_NAME, [])


def _redirect(document_id):
    return Response(status=303, headers={"Location": f"/annotations?id={html.escape(document_id, quote=True)}"})


def _not_found(request):
    return html.page(
        request, "Document not found", '<p class="error">This document is not in the library.</p>', status=404
    )


def _listing(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    if not documents:
        return html.page(request, TITLE, "<p>The library has no documents.</p>")
    stored = _all(request.config)
    body = ""
    for doc in documents:
        count = sum(1 for note in stored if note["document_id"] == doc["id"])
        doc_id = html.escape(doc["id"], quote=True)
        body += (
            '<article class="card">'
            f'<h2><a href="/annotations?id={doc_id}">{html.escape(doc["title"])}</a></h2>'
            f'<p class="cite">{count} annotations</p></article>'
        )
    return html.page(request, TITLE, body)


def _page(request, document, error="", edit_id="", draft=""):
    doc_id = html.escape(document["id"], quote=True)
    notes = sorted(
        (note for note in _all(request.config) if note["document_id"] == document["id"]),
        key=lambda note: note["date"],
        reverse=True,
    )
    body = '<p><a href="/annotations">Back to the documents</a></p>'
    if error:
        body += f'<p class="error">{html.escape(error)}</p>'
    new_text = "" if edit_id else draft
    body += (
        '<form method="post" action="/annotations">'
        f'<input type="hidden" name="document_id" value="{doc_id}">'
        '<label for="text">New annotation</label>'
        f'<textarea id="text" name="text" rows="3">{html.escape(new_text)}</textarea>'
        '<button type="submit" name="action" value="add">Add annotation</button></form>'
    )
    if not notes:
        body += "<p>This document has no annotations</p>"
    for note in notes:
        note_id = html.escape(note["id"], quote=True)
        body += f'<article class="card"><p class="cite">{html.escape(note["date"])}</p>'
        if note["id"] == edit_id:
            body += (
                '<form method="post" action="/annotations">'
                f'<input type="hidden" name="document_id" value="{doc_id}">'
                f'<input type="hidden" name="id" value="{note_id}">'
                f'<textarea name="text" rows="3">{html.escape(draft or note["text"])}</textarea>'
                '<button type="submit" name="action" value="edit">Save</button> '
                f'<a href="/annotations?id={doc_id}">Cancel</a></form>'
            )
        else:
            body += (
                f'<p style="white-space: pre-wrap">{html.escape(note["text"])}</p>'
                f'<p><a href="/annotations?id={doc_id}&amp;edit={note_id}">Edit</a></p>'
                '<form method="post" action="/annotations">'
                f'<input type="hidden" name="document_id" value="{doc_id}">'
                f'<input type="hidden" name="id" value="{note_id}">'
                '<button type="submit" name="action" value="delete">Delete</button></form>'
            )
        body += "</article>"
    return html.page(request, f"Annotations: {document['title']}", body)


def _post(request):
    config = request.config
    document = library.get(config.data_dir, request.form.get("document_id", ""))
    if document is None:
        return _not_found(request)
    action = request.form.get("action", "")
    note_id = request.form.get("id", "")
    text = request.form.get("text", "").strip()
    notes = _all(config)
    if action == "add":
        if not text:
            return _page(request, document, "Type an annotation")
        notes.append(
            {
                "id": uuid.uuid4().hex,
                "document_id": document["id"],
                "text": text,
                "date": datetime.now().isoformat(timespec="seconds"),
            }
        )
    elif action == "edit":
        target = next((n for n in notes if n["id"] == note_id and n["document_id"] == document["id"]), None)
        if target is None:
            return _page(request, document, "This annotation does not exist")
        if not text:
            return _page(request, document, "Type an annotation", edit_id=note_id)
        target["text"] = text
    elif action == "delete":
        notes = [n for n in notes if not (n["id"] == note_id and n["document_id"] == document["id"])]
    else:
        return _page(request, document, "Unknown action")
    store.save(config.data_dir, DATA_NAME, notes)
    return _redirect(document["id"])


def handle(request):
    if request.method == "POST":
        return _post(request)
    if "id" in request.query:
        document = library.get(request.config.data_dir, request.query["id"])
        if document is None:
            return _not_found(request)
        return _page(request, document, edit_id=request.query.get("edit", ""))
    return _listing(request)
