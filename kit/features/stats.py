"""Show how large the library is and what it is about."""

import re
from collections import Counter
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Stats"
ORDER = 80

_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_COMMON = frozenset(
    "a about after all also an and any are as at be been but by can could did do does for from had has have he her "
    "his how i if in into is it its just may me more most my no not of on one or our out she so some such than that "
    "the their them then there these they this to up us was we were what when which who will with would you your".split()
)


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def compute(documents):
    """Return the library statistics as a dict."""
    counts = []
    frequent = Counter()
    passages = 0
    for doc in documents:
        words = [word.casefold() for word in _WORD.findall(_text(doc))]
        counts.append((doc, len(words)))
        frequent.update(word for word in words if word not in _COMMON)
        passages += len(doc.get("passages", []))
    total = sum(count for _, count in counts)
    largest = sorted(counts, key=lambda item: (-item[1], item[0]["title"].casefold(), item[0]["id"]))[:10]
    top_words = sorted(frequent.items(), key=lambda item: (-item[1], item[0]))[:20]
    return {
        "documents": len(documents),
        "passages": passages,
        "words": total,
        "average": total / passages if passages else 0.0,
        "largest": largest,
        "top_words": top_words,
    }


def handle(request):
    try:
        documents = library.list_all(request.config.data_dir)
    except Exception as error:
        return html.page(
            request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500
        )
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty</p>")
    stats = compute(documents)
    body = (
        '<div class="card"><ul>'
        f'<li>Documents: {stats["documents"]}</li>'
        f'<li>Passages: {stats["passages"]}</li>'
        f'<li>Words: {stats["words"]}</li>'
        f'<li>Average words in a passage: {stats["average"]:.1f}</li>'
        "</ul></div>"
        "<h2>Largest documents</h2><ol>"
        + "".join(
            f'<li>{html.escape(doc["title"])} ({count} words)</li>' for doc, count in stats["largest"]
        )
        + "</ol><h2>Most frequent words</h2><ol>"
        + "".join(f"<li>{html.escape(word)} ({count})</li>" for word, count in stats["top_words"])
        + "</ol>"
    )
    return html.page(request, TITLE, body)
