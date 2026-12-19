"""List the fenced code blocks of all documents, grouped by language."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Code blocks"
ORDER = 33

_FENCE = re.compile(r" {0,3}(`{3,})(.*)")


def _text(document):
    """Full text from the file on disk. If it cannot be read, use the indexed passages."""
    try:
        return Path(document["path"]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return "\n\n".join(passage["text"] for passage in document.get("passages", []))


def blocks(text):
    """Return (language, code) pairs for each fenced block. An unclosed block runs to the end."""
    found = []
    fence = ""
    language = "text"
    code = []
    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if not fence:
            if marker and "`" not in marker[2]:
                fence = marker[1]
                words = marker[2].split()
                language = words[0] if words else "text"
                code = []
        elif marker and marker[1].startswith(fence) and not marker[2].strip():
            found.append((language, "\n".join(code)))
            fence = ""
        else:
            code.append(line)
    if fence:
        found.append((language, "\n".join(code)))
    return found


def handle(request):
    groups = {}
    for document in library.list_all(request.config.data_dir):
        for language, code in blocks(_text(document)):
            groups.setdefault(language, []).append((document["title"], code))
    if not groups:
        return html.page(request, TITLE, "<p>No code blocks</p>")
    body = ""
    for language in sorted(groups, key=lambda name: (name == "text", name.casefold(), name)):
        items = "".join(
            f"<li><strong>{html.escape(title)}</strong><pre><code>{html.escape(code)}</code></pre></li>"
            for title, code in groups[language]
        )
        body += f'<section class="code-group"><h2>{html.escape(language)}</h2><ul>{items}</ul></section>'
    return html.page(request, TITLE, body)
