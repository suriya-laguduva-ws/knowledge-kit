"""List the YYYY-MM-DD dates in the library, oldest first."""

import re
from datetime import date
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Timeline"
ORDER = 90
_DATE = re.compile(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])")


def _lines(document):
    """Return the document's lines from the source file, or from the stored passages if it is unreadable."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError, KeyError):
        pass
    seen = []
    for passage in document.get("passages", []):
        text = passage["text"] if isinstance(passage, dict) else passage
        if text not in seen:
            seen.append(text)
    return seen


def find_dates(text):
    """Return the real calendar dates (as date objects) in one line of text."""
    found = []
    for match in _DATE.finditer(text):
        try:
            found.append(date(*(int(part) for part in match.groups())))
        except ValueError:
            continue
    return found


def timeline(data_dir):
    """Return (date, title, line) rows, oldest first."""
    rows = []
    for document in library.list_all(data_dir):
        for line in _lines(document):
            for day in find_dates(line):
                rows.append((day, document.get("title", ""), line.strip()))
    return sorted(rows, key=lambda row: (row[0], row[1], row[2]))


def handle(request):
    rows = timeline(request.config.data_dir)
    if not rows:
        return html.page(request, TITLE, "<p>No dates</p>")
    body = "".join(
        f"<tr><td>{day.isoformat()}</td><td>{html.escape(title)}</td><td>{html.escape(line)}</td></tr>"
        for day, title, line in rows
    )
    table = f"<table><tr><th>Date</th><th>Document</th><th>Line</th></tr>{body}</table>"
    return html.page(request, TITLE, f'<div class="card">{table}</div>')
