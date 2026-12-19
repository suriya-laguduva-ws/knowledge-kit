"""List the questions that the notes ask, grouped by document."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Questions"
ORDER = 85

_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_SENTENCE = re.compile(r"[^.!?]*[.!?]?")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def questions(text):
    """Return the distinct sentences that end with "?", outside code fences, in order."""
    found = []
    fence = ""
    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            continue
        for match in _SENTENCE.finditer(line):
            sentence = " ".join(match[0].split())
            if sentence.endswith("?") and sentence != "?" and sentence not in found:
                found.append(sentence)
    return found


def handle(request):
    try:
        documents = library.list_all(request.config.data_dir)
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500
        )
    sections = []
    for doc in sorted(documents, key=lambda d: (d["title"].casefold(), d["id"])):
        found = questions(_text(doc))
        if found:
            items = "".join(f"<li>{html.escape(question)}</li>" for question in found)
            sections.append(f"<h2>{html.escape(doc['title'])}</h2><ul>{items}</ul>")
    if not sections:
        return html.page(request, TITLE, "<p>No questions</p>")
    return html.page(request, TITLE, "".join(sections))
