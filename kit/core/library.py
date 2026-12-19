"""Index local notes in data/library.json."""

import hashlib
import os
import re
from pathlib import Path
from threading import Lock
from typing import TypedDict

from kit.core import store
from kit.core.passages import OVERLAP, SIZE, split_passages


class Passage(TypedDict):
    text: str
    document_id: str
    section: str
    line: int


class Document(TypedDict):
    id: str
    title: str
    path: str
    passages: list[Passage]


_WRITE_LOCK = Lock()
_HEADING = re.compile(r" {0,3}#{1,6}(?:[ \t]+(.*)|$)")
_UNDERLINE = re.compile(r" {0,3}(?:=+|-+)[ \t]*")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


def _title(text: str, fallback: str) -> str:
    fence = ""
    previous = ""
    for line in text.splitlines():
        marker = _FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
            previous = ""
            continue
        heading = _HEADING.fullmatch(line)
        if heading:
            title = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", heading[1] or "").strip()
            if title:
                return title
        if previous and _UNDERLINE.fullmatch(line):
            return previous
        previous = line.strip() if not heading and not line.startswith(("    ", "\t")) else ""
    return fallback


def _word_lines(text: str) -> list[int]:
    line = 1
    line_start = 0
    lines = []
    for match in re.finditer(r"\S+", text):
        while line_start < match.start():
            newline = text.find("\n", line_start, match.start())
            if newline == -1:
                break
            line += 1
            line_start = newline + 1
        lines.append(line)
    return lines


def _section_for_line(text: str, line_number: int) -> str:
    section = ""
    for number, line in enumerate(text.splitlines(), start=1):
        if number > line_number:
            break
        match = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
        if match:
            section = match.group(1).strip()
    return section


def _passages(text: str, document_id: str) -> list[Passage]:
    words = text.split()
    word_lines = _word_lines(text)
    indexed = []
    for start, passage in zip(range(0, len(words), SIZE - OVERLAP), split_passages(text)):
        line = word_lines[start] if start < len(word_lines) else 1
        indexed.append(
            {
                "text": passage,
                "document_id": document_id,
                "section": _section_for_line(text, line),
                "line": line,
            }
        )
    return indexed


def _read(path: Path) -> Document:
    text = path.read_text(encoding="utf-8-sig")
    document_id = hashlib.sha256(os.path.normcase(str(path)).encode("utf-8")).hexdigest()
    return {
        "id": document_id,
        "title": _title(text, path.name),
        "path": str(path),
        "passages": _passages(text, document_id),
    }


def list_all(data_dir: str | Path) -> list[Document]:
    """Return all indexed documents."""
    return store.load(data_dir, "library", {"documents": []})["documents"]


def get(data_dir: str | Path, document_id: str) -> Document | None:
    """Look up a document by ID, or return None if absent."""
    return next((doc for doc in list_all(data_dir) if doc["id"] == document_id), None)


def _upsert(data_dir: str | Path, documents: list[Document]) -> None:
    with _WRITE_LOCK:
        by_id = {doc["id"]: doc for doc in list_all(data_dir)}
        by_id.update((doc["id"], doc) for doc in documents)
        store.save(data_dir, "library", {"documents": list(by_id.values())})


def add(data_dir: str | Path, path: str | Path) -> Document:
    """Index one note, replacing the existing entry for the same file."""
    document = _read(Path(path).resolve(strict=True))
    _upsert(data_dir, [document])
    return document


def remove(data_dir: str | Path, document_id: str) -> bool:
    """Remove an index entry without deleting the source file."""
    with _WRITE_LOCK:
        documents = list_all(data_dir)
        remaining = [doc for doc in documents if doc["id"] != document_id]
        if len(remaining) == len(documents):
            return False
        store.save(data_dir, "library", {"documents": remaining})
        return True


def _raise_scan_error(error: OSError) -> None:
    raise error


def _scan(library_dir: str | Path) -> list[Document]:
    root = Path(library_dir).resolve(strict=True)
    documents = []
    for folder, subfolders, files in os.walk(root, onerror=_raise_scan_error):
        subfolders.sort()
        for name in sorted(files):
            path = Path(folder) / name
            if path.suffix.lower() in {".md", ".txt"} and not path.is_symlink():
                source = path.resolve(strict=True)
                if source.is_relative_to(root) and source.is_file():
                    documents.append(_read(source))
    return documents


def ingest(data_dir: str | Path, library_dir: str | Path) -> None:
    """Index supported notes under the configured library folder."""
    _upsert(data_dir, _scan(library_dir))


def reingest(data_dir: str | Path, library_dir: str | Path) -> dict:
    """Replace the indexed library with the current supported files."""
    documents = _scan(library_dir)
    with _WRITE_LOCK:
        store.save(data_dir, "library", {"documents": documents})
    return {"documents": documents}


def ensure_citations(library_dir: str | Path, data_dir: str | Path) -> dict:
    """Re-ingest stored documents that predate citation metadata."""
    library_data = store.load(data_dir, "library", {"documents": []})
    documents = library_data.get("documents", [])
    needs_ingest = any(
        not isinstance(passage, dict)
        or not {"document_id", "section", "line", "text"} <= set(passage)
        for document in documents
        for passage in document.get("passages", [])
    )
    return reingest(data_dir, library_dir) if needs_ingest else library_data
