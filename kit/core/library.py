"""Ingest markdown and text documents into the library."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from kit.core import store
from kit.core.passages import split_passages


def _title(text: str, path: Path) -> str:
    for line in text.splitlines():
        match = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
        if match:
            return match.group(1).strip()
    return path.name


def _document_id(relative_path: str) -> str:
    return hashlib.sha256(relative_path.encode("utf-8")).hexdigest()[:16]


def _word_spans(text: str) -> list[tuple[int, int, int]]:
    """Return (start offset, end offset, 1-based line number) for words."""
    line = 1
    line_start = 0
    spans = []
    for match in re.finditer(r"\S+", text):
        while line_start < match.start():
            newline = text.find("\n", line_start, match.start())
            if newline == -1:
                break
            line += 1
            line_start = newline + 1
        spans.append((match.start(), match.end(), line))
    return spans


def _line_number(text: str, word_offset: int) -> int:
    spans = _word_spans(text)
    if word_offset >= len(spans):
        return 1
    return spans[word_offset][2]


def _section_for_line(text: str, line_number: int) -> str:
    section = ""
    for number, line in enumerate(text.splitlines(), start=1):
        if number > line_number:
            break
        match = re.match(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
        if match:
            section = match.group(1).strip()
    return section


def _add_citations(document: dict, text: str) -> None:
    words = text.split()
    cursor = 0
    for passage in document["passages"]:
        passage_words = passage.split()
        first_word = passage_words[0] if passage_words else ""
        found = cursor
        if first_word:
            while found < len(words):
                if words[found] == first_word:
                    break
                found += 1
        line_number = _line_number(text, found)
        document_id = document["id"]
        indexed_passage = {
            "text": passage,
            "document_id": document_id,
            "section": _section_for_line(text, line_number),
            "line": line_number,
        }
        document.setdefault("_citation_passages", []).append(indexed_passage)
        cursor = min(found + 1, len(words))
    document["passages"] = document.pop("_citation_passages", [])


def add(library_dir: str | Path, data_dir: str | Path) -> dict:
    """Ingest markdown and text files and replace the library contents."""
    folder = Path(library_dir)
    documents = []
    if folder.is_dir():
        for path in sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".txt"}):
            text = path.read_text(encoding="utf-8")
            relative_path = path.relative_to(folder).as_posix()
            document = {
                "id": _document_id(relative_path),
                "title": _title(text, path),
                "path": relative_path,
                "text": text,
                "passages": split_passages(text),
            }
            _add_citations(document, text)
            documents.append(document)
    library = {"documents": documents}
    store.save(data_dir, "library", library)
    return library


def list_all(data_dir: str | Path) -> list[dict]:
    library = store.load(data_dir, "library", {"documents": []})
    return library.get("documents", [])


def get(data_dir: str | Path, document_id: str) -> dict | None:
    return next((document for document in list_all(data_dir) if document.get("id") == document_id), None)


def remove(data_dir: str | Path, document_id: str) -> bool:
    library = store.load(data_dir, "library", {"documents": []})
    documents = library.get("documents", [])
    kept = [document for document in documents if document.get("id") != document_id]
    if len(kept) == len(documents):
        return False
    store.save(data_dir, "library", {"documents": kept})
    return True


def ensure_citations(library_dir: str | Path, data_dir: str | Path) -> dict:
    """Re-ingest the library when stored passages do not contain citations."""
    library = store.load(data_dir, "library", {"documents": []})
    documents = library.get("documents", [])
    needs_ingest = not documents
    if documents:
        needs_ingest = any(
            not isinstance(passage, dict)
            or not {"document_id", "section", "line"} <= set(passage)
            for document in documents
            for passage in document.get("passages", [])
        )
    return add(library_dir, data_dir) if needs_ingest else library
