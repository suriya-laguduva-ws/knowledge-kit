"""Show how long each document takes to read."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Reading time"
ORDER = 85

WORDS_PER_MINUTE = 200
_WORD = re.compile(r"[^\W_]+", re.UNICODE)


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def minutes_for(words):
    """Whole minutes to read this many words, rounded up, at least 1."""
    return max(1, -(-words // WORDS_PER_MINUTE))


def compute(documents):
    """Return rows of (document, words, minutes), longest first, and the total minutes."""
    rows = []
    for doc in documents:
        words = len(_WORD.findall(_text(doc)))
        rows.append((doc, words, minutes_for(words)))
    rows.sort(key=lambda row: (-row[2], -row[1], row[0]["title"].casefold(), row[0]["id"]))
    return rows, sum(minutes for _, _, minutes in rows)


def format_total(minutes):
    return f"{minutes // 60} h {minutes % 60} min"


def handle(request):
    try:
        documents = library.list_all(request.config.data_dir)
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500
        )
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty</p>")
    rows, total = compute(documents)
    body = (
        f"<p>Total reading time: {format_total(total)}</p><ol>"
        + "".join(
            f'<li>{html.escape(doc["title"])} ({words} words, {minutes} min)</li>' for doc, words, minutes in rows
        )
        + "</ol>"
    )
    return html.page(request, TITLE, body)
