"""Write a short note in the app and add it to the library."""

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "New note"
ORDER = 46


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60].strip("-") or "note"


def _free_path(folder: Path, slug: str) -> Path:
    number = 1
    path = folder / f"{slug}.md"
    while path.exists():
        number += 1
        path = folder / f"{slug}-{number}.md"
    return path


def save_note(data_dir, library_dir, title: str, text: str) -> dict:
    """Write library/notes/<title-slug>.md without overwriting, then ingest it."""
    title = " ".join(title.split())
    text = text.strip()
    if not title:
        raise ValueError("Enter a title for the note.")
    if not text:
        raise ValueError("Enter some text for the note.")
    folder = Path(library_dir) / "notes"
    folder.mkdir(parents=True, exist_ok=True)
    slug = _slug(title)
    while True:
        path = _free_path(folder, slug)
        try:
            with path.open("x", encoding="utf-8", newline="\n") as file:
                file.write(f"# {title}\n\n{text}\n")
            break
        except FileExistsError:
            continue
    return library.add(data_dir, path)


def handle(request):
    message = ""
    if request.method == "POST":
        try:
            document = save_note(
                request.config.data_dir,
                request.config.library_dir,
                request.form.get("title", ""),
                request.form.get("text", ""),
            )
            message = (
                f'<div class="card"><p>Saved <strong>{html.escape(document["title"])}</strong> '
                f"as {html.escape(Path(document['path']).name)}.</p></div>"
            )
        except Exception as error:
            message = f'<p class="error">{html.escape(str(error))}</p>'
    body = (
        '<form method="post">'
        '<input type="text" name="title" placeholder="Title" aria-label="Title">'
        '<textarea name="text" rows="8" placeholder="Write your note" aria-label="Text"></textarea>'
        '<button type="submit">Save</button>'
        "</form>"
        f"{message}"
    )
    return html.page(request, "New note", body)
