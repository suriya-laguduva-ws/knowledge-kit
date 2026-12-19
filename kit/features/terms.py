"""Show the most frequent words in the library. Each word links to a search."""

from collections import Counter
from urllib.parse import quote

from kit import html
from kit.core import library, search

TITLE = "Terms"
ORDER = 80
LIMIT = 50
SIZES = ("0.9em", "1.1em", "1.4em", "1.8em", "2.3em")


def top_terms(data_dir, limit=LIMIT):
    """Return (word, count) pairs, most frequent first. Ties sort by word."""
    counts = Counter()
    for document in library.list_all(data_dir):
        for passage in document.get("passages", []):
            text = passage["text"] if isinstance(passage, dict) else passage
            counts.update(term for term in search._terms(text) if not term.isdigit())
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


def size_level(count, lowest, highest):
    """Map a count to a size from 0 to 4."""
    if highest <= lowest:
        return len(SIZES) - 1
    return min(len(SIZES) - 1, (count - lowest) * len(SIZES) // (highest - lowest + 1))


def handle(request):
    terms = top_terms(request.config.data_dir)
    if not terms:
        return html.page(request, TITLE, "<p>The library has no words yet.</p>")
    lowest, highest = terms[-1][1], terms[0][1]
    links = []
    for word, count in sorted(terms, key=lambda item: item[0]):
        size = SIZES[size_level(count, lowest, highest)]
        links.append(
            f'<a href="/search?q={quote(word)}" style="font-size: {size}" title="{count}">{html.escape(word)}</a>'
        )
    return html.page(request, TITLE, '<div class="card" style="line-height: 2">' + " ".join(links) + "</div>")
