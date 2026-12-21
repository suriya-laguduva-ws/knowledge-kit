"""List the questions in the notes, grouped by document."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Questions"
ORDER = 47

_FENCE = re.compile(r"\s*(```|~~~)")
_QUESTION = re.compile(r"[^.!?]*\?")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def find_questions(text):
    """Return the distinct sentences that end with "?", in order. Code block lines are skipped."""
    questions = []
    in_code = False
    for line in text.splitlines():
        if _FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        for match in _QUESTION.findall(line):
            question = match.strip()
            if len(question) > 1 and question not in questions:
                questions.append(question)
    return questions


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: (d["title"].casefold(), d["id"]))
    groups = []
    for document in documents:
        questions = find_questions(_text(document))
        if questions:
            items = "".join(f"<li>{html.escape(question)}</li>" for question in questions)
            groups.append(f"<h2>{html.escape(document['title'])}</h2><ul>{items}</ul>")
    body = "".join(groups) if groups else "<p>No questions</p>"
    return html.page(request, TITLE, body)
