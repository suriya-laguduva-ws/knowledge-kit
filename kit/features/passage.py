"""Open one passage in its context. A passage id is `<document id>:<passage number>`, counted from 0."""

from kit import html
from kit.core import library

TITLE = "Passage"
MENU = False


def passage_id(document_id, number):
    return f"{document_id}:{number}"


def _find(data_dir, value):
    document_id, _, number = value.rpartition(":")
    if not number.isdigit():
        return None
    document = library.get(data_dir, document_id)
    if document is None:
        return None
    passages = document.get("passages", [])
    index = int(number)
    return (document, passages, index) if index < len(passages) else None


def _text(passage):
    return passage["text"] if isinstance(passage, dict) else passage


def _citation(document, passage):
    section = passage.get("section", "") if isinstance(passage, dict) else ""
    line = passage.get("line", 1) if isinstance(passage, dict) else 1
    citation = document["title"]
    if section:
        citation += f" > {section}"
    return f"{citation}, line {line}"


def _neighbour(label, document, passages, index):
    if not 0 <= index < len(passages):
        return f'<div class="card"><p class="cite">{label}</p><p>None</p></div>'
    link = html.escape(passage_id(document["id"], index), quote=True)
    return (
        f'<div class="card"><p class="cite">{label} (<a href="/passage?id={link}">open</a>)</p>'
        f"<p>{html.escape(_text(passages[index]))}</p></div>"
    )


def handle(request):
    found = _find(request.config.data_dir, request.query.get("id", ""))
    if found is None:
        return html.page(request, "Passage not found", '<p class="error">Passage not found</p>', status=404)
    document, passages, index = found
    doc_id = html.escape(document["id"], quote=True)
    body = (
        _neighbour("Before", document, passages, index - 1)
        + '<article class="card">'
        f'<p class="cite">{html.escape(_citation(document, passages[index]))}</p>'
        f"<p>{html.escape(_text(passages[index]))}</p></article>"
        + _neighbour("After", document, passages, index + 1)
        + f'<p><a href="/library?id={doc_id}">Open the full document</a></p>'
    )
    return html.page(request, "Passage", body)
