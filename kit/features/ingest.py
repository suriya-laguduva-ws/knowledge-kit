"""Ingest documents from the configured library folder."""

from kit import html
from kit.core import library

TITLE = "Ingest"
ORDER = 40


def handle(request):
    message = ""
    if request.method == "POST":
        try:
            ingested = library.reingest(request.config.data_dir, request.config.library_dir)
            count = len(ingested["documents"])
            message = f'<div class="card"><p>Ingested {count} document{"s" if count != 1 else ""}.</p></div>'
        except Exception as error:
            message = f'<p class="error">{html.escape(str(error))}</p>'
    body = (
        '<form method="post">'
        '<button type="submit">Ingest library</button>'
        "</form>"
        f"{message}"
    )
    return html.page(request, "Ingest", body)
