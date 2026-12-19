"""Group documents with tags. Tags are kept in data/tags.json, by document id."""

import re
from urllib.parse import quote

from kit import html
from kit.app import Response
from kit.core import library, store

TITLE = "Tags"
ORDER = 40


def normalize(tag):
    """Lower case, with each run of spaces changed to one hyphen."""
    return re.sub(r"\s+", "-", str(tag).strip().lower())


def _load(data_dir):
    data = store.load(data_dir, "tags", {"tags": {}})
    tags = data.get("tags", {}) if isinstance(data, dict) else {}
    return tags if isinstance(tags, dict) else {}


def _visible(data_dir):
    """Map each tag to its documents. Documents that are not in the library are left out."""
    documents = {doc["id"]: doc for doc in library.list_all(data_dir)}
    by_tag = {}
    for doc_id, tags in _load(data_dir).items():
        if doc_id in documents and isinstance(tags, list):
            for tag in tags:
                by_tag.setdefault(tag, []).append(documents[doc_id])
    return documents, by_tag


def add_tag(data_dir, doc_id, tag):
    tags = _load(data_dir)
    current = tags.setdefault(doc_id, [])
    if tag not in current:
        current.append(tag)
    store.save(data_dir, "tags", {"tags": tags})


def remove_tag(data_dir, doc_id, tag):
    tags = _load(data_dir)
    current = tags.get(doc_id, [])
    if tag in current:
        current.remove(tag)
        if not current:
            del tags[doc_id]
        store.save(data_dir, "tags", {"tags": tags})


def _error(message):
    return f'<p class="error">{html.escape(message)}</p>'


def _tag_link(tag):
    return f'<a href="/tags?tag={html.escape(quote(tag), quote=True)}">{html.escape(tag)}</a>'


def _document_card(doc, tags, with_tags):
    doc_id = html.escape(doc["id"], quote=True)
    card = f'<article class="card"><h2><a href="/library?id={doc_id}">{html.escape(doc["title"])}</a></h2>'
    card += f'<p class="cite">{html.escape(doc["path"])}</p>'
    if with_tags:
        for tag in tags:
            tag_value = html.escape(tag, quote=True)
            card += (
                f'<form method="post" action="/tags" style="display:inline">{_tag_link(tag)} '
                f'<input type="hidden" name="id" value="{doc_id}">'
                f'<input type="hidden" name="tag" value="{tag_value}">'
                '<button type="submit" name="action" value="remove">Remove</button></form> '
            )
        card += (
            '<form method="post" action="/tags">'
            f'<input type="hidden" name="id" value="{doc_id}">'
            '<input type="text" name="tag" placeholder="New tag" aria-label="New tag" required> '
            '<button type="submit" name="action" value="add">Add tag</button></form>'
        )
    return card + "</article>"


def _listing(request, message=""):
    data_dir = request.config.data_dir
    documents, by_tag = _visible(data_dir)
    tags_of = {}
    for tag, docs in by_tag.items():
        for doc in docs:
            tags_of.setdefault(doc["id"], []).append(tag)
    summary = "".join(
        f"<li>{_tag_link(tag)} ({len(docs)})</li>" for tag, docs in sorted(by_tag.items())
    )
    body = message + (f"<h2>Tags</h2><ul>{summary}</ul>" if summary else "<p>No tags yet.</p>")
    if not documents:
        return html.page(request, TITLE, body + "<p>The library has no documents.</p>")
    ordered = sorted(documents.values(), key=lambda d: (d["title"].casefold(), d["id"]))
    body += "<h2>Documents</h2>" + "".join(
        _document_card(doc, sorted(tags_of.get(doc["id"], [])), True) for doc in ordered
    )
    return html.page(request, TITLE, body)


def _tag_page(request, tag):
    _, by_tag = _visible(request.config.data_dir)
    docs = sorted(by_tag.get(tag, []), key=lambda d: (d["title"].casefold(), d["id"]))
    if docs:
        body = "".join(_document_card(doc, [], False) for doc in docs)
    else:
        body = "<p>No documents have this tag.</p>"
    body += '<p><a href="/tags">Back to the tags</a></p>'
    return html.page(request, f"Tag: {tag}", body)


def handle(request):
    data_dir = request.config.data_dir
    try:
        if request.method == "POST":
            doc_id = request.form.get("id", "")
            action = request.form.get("action", "")
            tag = normalize(request.form.get("tag", ""))
            if library.get(data_dir, doc_id) is None:
                return _listing(request, _error("This document is not in the library."))
            if not tag:
                return _listing(request, _error("Enter a tag."))
            if action == "add":
                add_tag(data_dir, doc_id, tag)
            elif action == "remove":
                remove_tag(data_dir, doc_id, tag)
            else:
                return _listing(request, _error("Unknown action."))
            return Response(status=303, headers={"Location": "/tags"})
        if "tag" in request.query:
            return _tag_page(request, normalize(request.query["tag"]))
        return _listing(request)
    except (OSError, ValueError) as error:
        return html.page(request, TITLE, _error(f"Could not use the tags: {error}"), status=500)
