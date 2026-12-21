"""List the open tasks in the notes, grouped by document."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Todos"
ORDER = 45

_OPEN = re.compile(r"\s*- \[ \]")
_DONE = re.compile(r"\s*- \[[xX]\]")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def open_tasks(text):
    """Return the open task lines of a text. A done task is not open, even if it contains TODO:."""
    tasks = []
    for line in text.splitlines():
        if _DONE.match(line):
            continue
        if _OPEN.match(line) or "TODO:" in line:
            tasks.append(line.strip())
    return tasks


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    groups = []
    for document in documents:
        tasks = open_tasks(_text(document))
        if tasks:
            items = "".join(f"<li>{html.escape(task)}</li>" for task in tasks)
            groups.append(f"<h2>{html.escape(document['title'])} ({len(tasks)})</h2><ul>{items}</ul>")
    body = "".join(groups) if groups else "<p>No open tasks</p>"
    return html.page(request, TITLE, body)
