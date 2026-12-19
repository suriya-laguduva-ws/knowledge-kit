"""Show one passage from the library each day."""

import datetime
import random

from kit import html
from kit.core import library

TITLE = "Today"
ORDER = 60


def today() -> datetime.date:
    return datetime.date.today()


def pick(data_dir, day: datetime.date) -> dict | None:
    """Choose the passage for a date. The same date gives the same passage."""
    candidates = [
        (document["title"], passage)
        for document in library.list_all(data_dir)
        for passage in document.get("passages", [])
        if isinstance(passage, dict) and str(passage.get("text", "")).strip()
    ]
    if not candidates:
        return None
    title, passage = random.Random(day.isoformat()).choice(candidates)
    return {"title": title, "text": passage["text"]}


def handle(request):
    chosen = pick(request.config.data_dir, today())
    if chosen is None:
        body = "<p>The library is empty</p>"
    else:
        body = (
            '<article class="card">'
            f'<h2>{html.escape(chosen["title"])}</h2>'
            f'<p>{html.escape(chosen["text"])}</p>'
            "</article>"
        )
    return html.page(request, TITLE, body)
