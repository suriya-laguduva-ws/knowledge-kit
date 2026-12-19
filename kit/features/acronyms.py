"""List each acronym in the library with its count and its long form."""

import re
from collections import Counter
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Acronyms"
ORDER = 90

_ACRONYM = re.compile(r"\b[A-Z]{2,6}\b")
_DEFINED = re.compile(r"((?:[\w'-]+[ \t]+){0,9}[\w'-]+)[ \t]*\(([A-Z]{2,6})\)")
_FILLER = {"of", "the", "and", "for", "a", "an", "in", "on", "to", "or"}


def _texts(document):
    """Return the text of a document. Read the source file, because stored passages overlap."""
    try:
        return [Path(document["path"]).read_text(encoding="utf-8-sig")]
    except (OSError, KeyError, ValueError):
        passages = document.get("passages", [])
        return [p["text"] if isinstance(p, dict) else p for p in passages]


def _long_form(words, acronym):
    """Return the shortest run of words before the acronym whose initials spell it, or None."""
    for size in range(1, len(words) + 1):
        run = words[-size:]
        parts = [part for word in run for part in word.split("-") if part]
        every = "".join(part[0] for part in parts).upper()
        initials = "".join(part[0] for part in parts if part.lower() not in _FILLER).upper()
        if acronym in (every, initials) and run[0].lower() not in _FILLER:
            return " ".join(run)
    return None


def find_acronyms(texts):
    """Return a sorted list of (acronym, count, long form or None)."""
    counts = Counter()
    forms = {}
    for text in texts:
        counts.update(_ACRONYM.findall(text))
        for match in _DEFINED.finditer(text):
            words = [w for w in match[1].split() if w]
            form = _long_form(words, match[2])
            if form:
                forms.setdefault(match[2], form)
    return [(name, counts[name], forms.get(name)) for name in sorted(counts)]


def handle(request):
    texts = [text for document in library.list_all(request.config.data_dir) for text in _texts(document)]
    rows = find_acronyms(texts)
    if not rows:
        return html.page(request, TITLE, "<p>No acronyms</p>")
    items = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{count}</td><td>{html.escape(form or 'Not defined')}</td></tr>"
        for name, count, form in rows
    )
    body = f'<div class="card"><table><tr><th>Acronym</th><th>Count</th><th>Meaning</th></tr>{items}</table></div>'
    return html.page(request, TITLE, body)
