"""Find each passage that contains an exact phrase."""

import re

from kit import html
from kit.core import library

TITLE = "Phrase"
ORDER = 55


def _pattern(phrase):
    """Match the words of the phrase in order, ignoring case and extra spaces, on whole words only."""
    words = [re.escape(word) for word in phrase.split()]
    return re.compile(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)", re.IGNORECASE)


def find_phrase(data_dir, phrase):
    """Return (document title, passage text) pairs for each passage that contains the phrase."""
    if not phrase.split():
        raise ValueError("Enter a phrase to find.")
    pattern = _pattern(phrase)
    matches = []
    for document in library.list_all(data_dir):
        for passage in document.get("passages", []):
            text = passage["text"] if isinstance(passage, dict) else passage
            if pattern.search(text):
                matches.append((document["title"], text))
    return matches


def _highlight(text, pattern):
    parts = []
    position = 0
    for match in pattern.finditer(text):
        parts.append(html.escape(text[position : match.start()]))
        parts.append(f"<strong>{html.escape(match.group())}</strong>")
        position = match.end()
    parts.append(html.escape(text[position:]))
    return "".join(parts)


def handle(request):
    phrase = request.query.get("q", "")
    form = (
        '<form method="get" action="/phrase">'
        f'<label for="q">Phrase</label><input id="q" name="q" type="text" value="{html.escape(phrase)}">'
        '<button type="submit">Find</button></form>'
    )
    if "q" not in request.query:
        return html.page(request, TITLE, form)
    try:
        matches = find_phrase(request.config.data_dir, phrase)
    except ValueError as error:
        return html.page(request, TITLE, form + f'<p class="error">{html.escape(str(error))}</p>')
    except Exception as error:
        return html.page(request, TITLE, form + f'<p class="error">{html.escape(str(error))}</p>', status=500)
    if not matches:
        return html.page(request, TITLE, form + "<p>No passages contain this phrase</p>")
    pattern = _pattern(phrase)
    body = form + f"<p>{len(matches)} matches</p>"
    for title, text in matches:
        body += f'<article class="card"><h2>{html.escape(title)}</h2><p>{_highlight(text, pattern)}</p></article>'
    return html.page(request, TITLE, body)
