"""List the acronyms in the library with their counts and, when the text gives it, the long form."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Acronyms"
ORDER = 80

_ACRONYM = re.compile(r"\b[A-Z]{2,6}\b")
_DEFINITION = re.compile(r"\(([A-Z]{2,6})\)")
_WORD = re.compile(r"[^\W\d_]+")


def _document_text(document):
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, KeyError, UnicodeDecodeError):
        passages = document.get("passages", [])
        return "\n".join(p["text"] if isinstance(p, dict) else p for p in passages)


def _long_form(before, acronym):
    """Return the words just before "(ACRONYM)" if their initials spell it, else None."""
    words = list(_WORD.finditer(before.rstrip()))
    if len(words) < len(acronym):
        return None
    last = words[-len(acronym):]
    if "".join(w[0][0] for w in last).upper() != acronym:
        return None
    if before.rstrip()[last[-1].end():]:
        return None
    return re.sub(r"\s+", " ", before[last[0].start():last[-1].end()])


def find_acronyms(texts):
    """Return [(acronym, count, long form or None)] sorted from A to Z."""
    counts = {}
    forms = {}
    for text in texts:
        for match in _ACRONYM.finditer(text):
            counts[match[0]] = counts.get(match[0], 0) + 1
        for match in _DEFINITION.finditer(text):
            acronym = match[1]
            if acronym in forms:
                continue
            form = _long_form(text[max(0, match.start() - 200):match.start()], acronym)
            if form:
                forms[acronym] = form
    return [(name, counts[name], forms.get(name)) for name in sorted(counts)]


def acronyms_in_library(data_dir):
    return find_acronyms(_document_text(d) for d in library.list_all(data_dir))


def handle(request):
    try:
        found = acronyms_in_library(request.config.data_dir)
    except Exception as error:
        return html.page(request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500)
    if not found:
        return html.page(request, TITLE, "<p>No acronyms</p>")
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(form) if form else 'Not defined'}</td><td>{count}</td></tr>"
        for name, count, form in found
    )
    table = f"<table><tr><th>Acronym</th><th>Meaning</th><th>Count</th></tr>{rows}</table>"
    return html.page(request, TITLE, table)
