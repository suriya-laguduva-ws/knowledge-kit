"""Queries that the user keeps to run again later."""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.app import Response
from kit.core import store

TITLE = "Saved searches"
ORDER = 36
DATA_NAME = "saved-searches"


def _load(config):
    return store.load(config.data_dir, DATA_NAME, [])


def _render(request, message="", error=""):
    body = (
        '<form method="post" action="/saved-searches">'
        '<label for="name">Name</label><input id="name" name="name" type="text">'
        '<label for="q">Query</label><input id="q" name="q" type="text">'
        '<button type="submit" name="action" value="save">Save search</button></form>'
    )
    if message:
        body += f'<p class="notice">{html.escape(message)}</p>'
    if error:
        body += f'<p class="error">{html.escape(error)}</p>'
    searches = _load(request.config)
    if not searches:
        body += "<p>No saved searches</p>"
    for search in searches:
        body += (
            '<article class="card">'
            f'<h2><a href="/search?q={quote(search["query"], safe="")}">{html.escape(search["name"])}</a></h2>'
            f'<p class="cite">{html.escape(search["query"])}</p>'
            '<form method="post" action="/saved-searches">'
            f'<input type="hidden" name="name" value="{html.escape(search["name"])}">'
            '<button type="submit" name="action" value="delete">Delete</button></form></article>'
        )
    return html.page(request, TITLE, body)


def handle(request):
    if request.method != "POST":
        return _render(request)
    name = request.form.get("name", "").strip()
    searches = _load(request.config)
    if request.form.get("action") == "delete":
        searches = [search for search in searches if search["name"] != name]
        store.save(request.config.data_dir, DATA_NAME, searches)
        return _render(request, f'Deleted "{name}"')
    query = request.form.get("q", "").strip()
    if not name or not query:
        return _render(request, error="Type a name and a query")
    replaced = any(search["name"] == name for search in searches)
    searches = [search for search in searches if search["name"] != name]
    searches.append({"name": name, "query": query})
    store.save(request.config.data_dir, DATA_NAME, searches)
    if replaced:
        return _render(request, f'Replaced the saved search "{name}"')
    return _render(request, f'Saved "{name}"')
