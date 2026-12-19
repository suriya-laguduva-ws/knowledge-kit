"""Search indexed passages and display their citations."""

from kit import html
from kit.core.search import search

TITLE = "Search"
ORDER = 20


def handle(request):
    query = request.query.get("q", "").strip()
    if not query:
        body = (
            '<form method="get" action="/search">'
            '<label for="q">Query</label><input id="q" name="q" type="text">'
            '<button type="submit">Search</button></form>'
            "<p>Type a query</p>"
        )
        return html.page(request, TITLE, body)

    results = search(request.config.data_dir, query)
    body = (
        '<form method="get" action="/search">'
        f'<label for="q">Query</label><input id="q" name="q" type="text" value="{html.escape(query)}">'
        '<button type="submit">Search</button></form>'
    )
    if not results:
        body += "<p>No results</p>"
    else:
        for result in results:
            citation = result["title"]
            if result["section"]:
                citation += f' > {result["section"]}'
            citation += f', line {result["line"]}'
            body += (
                '<article class="card">'
                f'<h2>{html.escape(result["title"])}</h2>'
                f'<p class="cite">{html.escape(citation)} | Score: {result["score"]:.3f}</p>'
                f'<p>{html.escape(result["passage"])}</p>'
                "</article>"
            )
    return html.page(request, TITLE, body)
