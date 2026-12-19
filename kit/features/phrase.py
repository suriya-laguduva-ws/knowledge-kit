"""Find each passage that contains an exact phrase."""

import re

from kit import html
from kit.core import library

TITLE = "Phrase"
ORDER = 90


def phrase_pattern(phrase):
    """Return a regex for the phrase: ignores case and extra spaces, matches whole words only."""
    words = phrase.split()
    if not words:
        return None
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(word) for word in words) + r"(?!\w)", re.IGNORECASE)


def find_phrase(data_dir, phrase):
    """Return (title, passage text) pairs for each passage that contains the phrase."""
    pattern = phrase_pattern(phrase)
    if pattern is None:
        return []
    found = []
    for document in library.list_all(data_dir):
        for passage in document.get("passages", []):
            text = passage["text"] if isinstance(passage, dict) else passage
            if pattern.search(text):
                found.append((document.get("title", ""), text))
    return found


def highlight(text, pattern):
    """Return escaped HTML with each match in bold."""
    parts, position = [], 0
    for match in pattern.finditer(text):
        parts.append(html.escape(text[position : match.start()]))
        parts.append(f"<strong>{html.escape(match.group())}</strong>")
        position = match.end()
    parts.append(html.escape(text[position:]))
    return "".join(parts)


def handle(request):
    phrase = request.query.get("q", "") or request.form.get("q", "")
    form = (
        '<form method="get" action="/phrase">'
        f'<label for="q">Phrase</label><input id="q" name="q" type="text" value="{html.escape(phrase)}">'
        '<button type="submit">Find</button></form>'
    )
    submitted = "q" in request.query or "q" in request.form
    if not submitted:
        return html.page(request, TITLE, form)
    pattern = phrase_pattern(phrase)
    if pattern is None:
        return html.page(request, TITLE, form + '<p class="error">Enter a phrase to find.</p>')
    try:
        matches = find_phrase(request.config.data_dir, phrase)
    except Exception as error:
        message = html.escape(str(error))
        return html.page(request, TITLE, form + f'<p class="error">Could not read the library: {message}</p>')
    if not matches:
        return html.page(request, TITLE, form + "<p>No passages contain this phrase</p>")
    body = form + f"<p>{len(matches)} matches</p>"
    for title, text in matches:
        body += f'<article class="card"><h2>{html.escape(title)}</h2><p>{highlight(text, pattern)}</p></article>'
    return html.page(request, TITLE, body)
