"""List the open tasks in the notes, grouped by document."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Todos"
ORDER = 90

_OPEN = re.compile(r"\s*-\s\[ \]\s*(.*)")
_TODO = re.compile(r"TODO:\s*(.*)")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def open_tasks(text):
    """Return the open task lines of one text. Done tasks (`- [x]`) are skipped."""
    tasks = []
    for line in text.splitlines():
        done = re.match(r"\s*-\s\[[xX]\]", line)
        opened = _OPEN.fullmatch(line)
        todo = _TODO.search(line)
        if done:
            continue
        if opened:
            tasks.append(opened[1].strip() or line.strip())
        elif todo:
            tasks.append(todo[1].strip() or line.strip())
    return tasks


def compute(documents):
    """Return (document, tasks) pairs for documents that have open tasks."""
    groups = []
    for doc in documents:
        tasks = open_tasks(_text(doc))
        if tasks:
            groups.append((doc, tasks))
    return sorted(groups, key=lambda item: (item[0]["title"].casefold(), item[0]["id"]))


def handle(request):
    try:
        groups = compute(library.list_all(request.config.data_dir))
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500
        )
    if not groups:
        return html.page(request, TITLE, "<p>No open tasks</p>")
    body = "".join(
        f'<div class="card"><h2>{html.escape(doc["title"])} ({len(tasks)} open)</h2><ul>'
        + "".join(f"<li>{html.escape(task)}</li>" for task in tasks)
        + "</ul></div>"
        for doc, tasks in groups
    )
    return html.page(request, TITLE, body)
