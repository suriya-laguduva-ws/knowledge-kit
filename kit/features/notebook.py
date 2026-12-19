"""A notebook of useful answers, with their citations, to read again later."""

from __future__ import annotations

import uuid
from datetime import datetime

from kit import html
from kit.app import Response
from kit.core import library, store
from kit.core.agent import AgentError
from kit.core.ask import ask

TITLE = "Notebook"
ORDER = 35
DATA_NAME = "notebook"


def _entries(config):
    entries = store.load(config.data_dir, DATA_NAME, [])
    return sorted(entries, key=lambda entry: entry["date"], reverse=True)


def _visible_citations(config, entry):
    """Citations of removed documents stay in the data file but are not shown. They return if the document returns."""
    present = {document["id"] for document in library.list_all(config.data_dir)}
    return [citation for citation in entry["citations"] if citation.get("document_id") in present]


def _citation_text(citation):
    text = citation["title"]
    if citation.get("section"):
        text += f' > {citation["section"]}'
    return f'{text}, line {citation["line"]}'


def _form(question=""):
    return (
        '<form method="post" action="/notebook">'
        f'<label for="q">Question</label><input id="q" name="q" type="text" value="{html.escape(question)}">'
        '<button type="submit" name="action" value="add">Save answer</button></form>'
    )


def _export(request):
    lines = ["# Notebook", ""]
    for entry in _entries(request.config):
        lines += [f"## {entry['question']}", "", f"*{entry['date']}*", "", entry["answer"], ""]
        citations = _visible_citations(request.config, entry)
        if citations:
            lines.append("Citations:")
            lines += [f"{number}. {_citation_text(c)}" for number, c in enumerate(citations, 1)]
            lines.append("")
    return Response(
        body="\n".join(lines),
        content_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="notebook.md"'},
    )


def _render(request, question="", error=""):
    body = _form(question)
    if error:
        body += f'<p class="error">{html.escape(error)}</p>'
    body += '<p><a href="/notebook?export=1">Export</a></p>'
    entries = _entries(request.config)
    if not entries:
        body += "<p>The notebook is empty</p>"
    for entry in entries:
        body += (
            '<article class="card">'
            f'<h2>{html.escape(entry["question"])}</h2>'
            f'<p class="cite">{html.escape(entry["date"])}</p>'
            f'<p>{html.escape(entry["answer"])}</p>'
        )
        for number, citation in enumerate(_visible_citations(request.config, entry), 1):
            body += f'<p class="cite">[{number}] {html.escape(_citation_text(citation))}</p>'
        body += (
            '<form method="post" action="/notebook">'
            f'<input type="hidden" name="id" value="{html.escape(entry["id"])}">'
            '<button type="submit" name="action" value="delete">Delete</button></form></article>'
        )
    return html.page(request, TITLE, body)


def _add(request, question):
    try:
        result = ask(request.config, question)
    except AgentError as error:
        return _render(request, question, str(error))
    if result["answer"] is None:
        return _render(request, question, "Nothing in your library matches this question")
    entry = {
        "id": uuid.uuid4().hex,
        "question": question,
        "answer": result["answer"],
        "citations": [
            {key: passage[key] for key in ("document_id", "title", "section", "line", "passage")}
            for passage in result["passages"]
        ],
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    entries = store.load(request.config.data_dir, DATA_NAME, [])
    entries.append(entry)
    store.save(request.config.data_dir, DATA_NAME, entries)
    return Response(status=303, headers={"Location": "/notebook"})


def handle(request):
    if request.method == "POST":
        if request.form.get("action") == "delete":
            entries = store.load(request.config.data_dir, DATA_NAME, [])
            entries = [entry for entry in entries if entry["id"] != request.form.get("id")]
            store.save(request.config.data_dir, DATA_NAME, entries)
            return Response(status=303, headers={"Location": "/notebook"})
        question = request.form.get("q", "").strip()
        if not question:
            return _render(request, error="Type a question")
        return _add(request, question)
    if request.query.get("export"):
        return _export(request)
    return _render(request)
