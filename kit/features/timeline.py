"""List the dates (YYYY-MM-DD) found in the library, oldest first."""

import re
from datetime import date
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Timeline"
ORDER = 75

_DATE = re.compile(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])")


def _document_text(document):
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, KeyError, UnicodeDecodeError):
        passages = document.get("passages", [])
        return "\n".join(p["text"] if isinstance(p, dict) else p for p in passages)


def find_dates(text):
    """Return [(date, line)] for each real date in the text, in order of appearance."""
    found = []
    for line in text.splitlines():
        for match in _DATE.finditer(line):
            try:
                found.append((date(int(match[1]), int(match[2]), int(match[3])), line.strip()))
            except ValueError:
                continue
    return found


def timeline(data_dir):
    """Return [(date, title, line)] for the whole library, oldest first."""
    rows = []
    for document in library.list_all(data_dir):
        for day, line in find_dates(_document_text(document)):
            rows.append((day, document["title"], line))
    rows.sort(key=lambda row: row[0])
    return rows


def handle(request):
    try:
        rows = timeline(request.config.data_dir)
    except Exception as error:
        return html.page(request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500)
    if not rows:
        return html.page(request, TITLE, "<p>No dates</p>")
    items = "".join(
        f"<tr><td>{day.isoformat()}</td><td>{html.escape(title)}</td><td>{html.escape(line)}</td></tr>"
        for day, title, line in rows
    )
    table = f"<table><tr><th>Date</th><th>Document</th><th>Line</th></tr>{items}</table>"
    return html.page(request, TITLE, table)
