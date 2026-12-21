"""List the fenced code blocks in the library, grouped by language."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Code blocks"
ORDER = 72

_FENCE = re.compile(r"^[ \t]{0,3}```[ \t]*([^\s`]*)[^\n`]*$")
_CLOSE = re.compile(r"^[ \t]{0,3}```[ \t]*$")


def _document_text(document):
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, KeyError, UnicodeDecodeError):
        passages = document.get("passages", [])
        return "\n".join(p["text"] if isinstance(p, dict) else p for p in passages)


def find_blocks(text):
    """Return [(language, code)] for each fenced block. No language gives "text"."""
    blocks = []
    language = None
    lines = []
    for line in text.splitlines():
        if language is None:
            match = _FENCE.match(line)
            if match:
                language = match[1] or "text"
                lines = []
        elif _CLOSE.match(line):
            blocks.append((language, "\n".join(lines)))
            language = None
        else:
            lines.append(line)
    return blocks


def blocks_by_language(data_dir):
    """Return {language: [(title, code)]}, languages sorted by name."""
    groups = {}
    for document in library.list_all(data_dir):
        for language, code in find_blocks(_document_text(document)):
            groups.setdefault(language, []).append((document["title"], code))
    return dict(sorted(groups.items()))


def handle(request):
    try:
        groups = blocks_by_language(request.config.data_dir)
    except Exception as error:
        return html.page(request, TITLE, f'<p class="error">Could not read the library: {html.escape(str(error))}</p>', status=500)
    if not groups:
        return html.page(request, TITLE, "<p>No code blocks</p>")
    sections = []
    for language, blocks in groups.items():
        items = "".join(
            f"<h3>{html.escape(title)}</h3><pre><code>{html.escape(code)}</code></pre>" for title, code in blocks
        )
        sections.append(f'<section class="card"><h2>{html.escape(language)}</h2>{items}</section>')
    return html.page(request, TITLE, "".join(sections))
