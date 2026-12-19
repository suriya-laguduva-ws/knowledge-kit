"""Search page."""

from kit import html
from kit.core import library, search as search_core
from kit.core import store

TITLE = "Search"
ORDER = 20


def handle(request):
    query = request.query.get("q", "").strip()
    if not query:
        body = '<form method="get"><label for="q">Query</label>'
        body += '<input id="q" name="q" type="text">'
        body += '<button type="submit">Search</button></form>'
        body += "<p>Type a query</p>"
        return html.page(request, "Search", body)

    ingested = store.load(request.config.data_dir, "library", {"documents": []})
    results = search_core.search(query, ingested)
    body = '<form method="get"><label for="q">Query</label>'
    body += f'<input id="q" name="q" type="text" value="{html.escape(query)}">'
    body += '<button type="submit">Search</button></form>'

    if not results:
        body += "<p>No results</p>"
        return html.page(request, "Search", body)

    cards = []
    for result in results:
        document = result["document"]
        passage = result["passage"]
        if isinstance(passage, dict):
            title = document["title"]
            section = passage.get("section", "")
            line = passage.get("line", 1)
            text = passage.get("text", "")
        else:
            title = document["title"]
            section = ""
            line = 1
            text = str(passage)
        citation = f"{title}"
        if section:
            citation += f" > {section}"
            citation += f", line {line}"
        else:
            citation += f", line {line}"
        cards.append(
            '<div class="card">'
            f'<p><strong>{html.escape(citation)}</strong></p>'
            f'<p><strong>Score:</strong> {result["score"]}</p>'
            f"<p>{html.escape(text)}</p>"
            "</div>"
        )
    body += "".join(cards)
    return html.page(request, "Search", body)
