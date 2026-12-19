"""Index local notes in data/library.json."""

import hashlib
import os
import re
from pathlib import Path
from threading import Lock
from typing import TypedDict

from kit.core import store
from kit.core.passages import split_passages


class Document(TypedDict):
    id: str
    title: str
    path: str
    passages: list[str]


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


def _read(path: Path) -> Document:
    text = path.read_text(encoding="utf-8-sig")
    return {
        "id": hashlib.sha256(os.path.normcase(str(path)).encode("utf-8")).hexdigest(),
        "title": _title(text, path.name),
        "path": str(path),
        "passages": split_passages(text),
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


def ingest(data_dir: str | Path, library_dir: str | Path) -> None:
    """Index UTF-8 Markdown and text notes under the configured library folder."""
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
    _upsert(data_dir, documents)
