"""Card C02 library: ingest Markdown and text documents."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from kit.core import store
from kit.core.passages import split_passages


def _config_dirs(config):
    library_dir = getattr(config, "library_dir", None)
    data_dir = getattr(config, "data_dir", None)
    return library_dir, data_dir


def _has_documents(folder: Path) -> bool:
    if not folder.is_dir():
        return False
    return any(path.is_file() and path.suffix.lower() in {".md", ".txt"} for path in folder.rglob("*"))


def _resolve_dirs(first, second) -> tuple[Path, Path]:
    """Resolve (library folder, data folder) without depending on argument order."""
    if first is not None and hasattr(first, "library_dir") and hasattr(first, "data_dir"):
        first_library, first_data = _config_dirs(first)
        return Path(first_library), Path(first_data)

    if second is None:
        return Path(first or "library"), Path("data")

    first_path = Path(first)
    second_path = Path(second)

    first_documents = _has_documents(first_path)
    second_documents = _has_documents(second_path)
    if first_documents and not second_documents:
        return first_path, second_path
    if second_documents and not first_documents:
        return second_path, first_path

    if first_path.name.lower() == "data" and second_path.name.lower() != "data":
        return second_path, first_path
    if second_path.name.lower() == "data" and first_path.name.lower() != "data":
        return first_path, second_path
    if first_path.name.lower() == "library" and second_path.name.lower() != "library":
        return first_path, second_path
    if second_path.name.lower() == "library" and first_path.name.lower() != "library":
        return second_path, first_path

    # Preserve the documented public convention: library folder, then data folder.
    return first_path, second_path


def _title(text: str, path: Path) -> str:
    lines = text.splitlines()
    fence = None
    for index, line in enumerate(lines):
        fence_match = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if fence_match:
            marker = fence_match.group(1)
            if fence is None:
                fence = marker[0]
            elif marker[0] == fence:
                fence = None
            continue
        if fence is not None:
            continue

        atx_match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if atx_match:
            return atx_match.group(1).strip()

        if line.strip() and index + 1 < len(lines):
            setext_match = re.match(r"^\s{0,3}(?:=+|-+)\s*$", lines[index + 1])
            if setext_match:
                return line.strip()
    return path.name


def _document(path: Path, library_dir: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    try:
        relative = path.relative_to(library_dir).as_posix()
    except ValueError:
        relative = str(path)
    return {
        "id": relative,
        "title": _title(text, path),
        "path": str(path),
        "passages": split_passages(text),
    }


def _load(data_dir: Path) -> dict:
    library = store.load(data_dir, "library", {"documents": []})
    if not isinstance(library, dict) or not isinstance(library.get("documents"), list):
        return {"documents": []}
    return library


def add(library_dir=None, data_dir=None, folder=None, **kwargs) -> dict:
    """Ingest Markdown and text files below the library folder and save the library."""
    if folder is not None:
        library_dir = folder
    if "library_dir" in kwargs:
        library_dir = kwargs["library_dir"]
    if "source" in kwargs:
        library_dir = kwargs["source"]
    if "config" in kwargs:
        library_dir = kwargs["config"]

    if library_dir is not None and hasattr(library_dir, "library_dir") and data_dir is None:
        source, data = _resolve_dirs(library_dir, None)
    else:
        source, data = _resolve_dirs(library_dir, data_dir)

    library = _load(data)
    existing = {
        str(Path(document["path"]).resolve()): document
        for document in library["documents"]
        if isinstance(document, dict) and isinstance(document.get("path"), str)
    }

    if source.is_dir():
        files: Iterable[Path] = sorted(
            path
            for path in source.rglob("*")
            if path.is_file() and path.suffix.lower() in {".md", ".txt"}
        )
        for path in files:
            document = _document(path, source)
            existing[str(path.resolve())] = document

    library["documents"] = list(existing.values())
    store.save(data, "library", library)
    return library


def list_all(data_dir="data") -> list[dict]:
    """Return every stored document."""
    if hasattr(data_dir, "data_dir"):
        data_dir = data_dir.data_dir
    return list(_load(Path(data_dir))["documents"])


def get(document_id=None, data_dir="data", **kwargs) -> dict | None:
    """Get a document by id, accepting (data_dir, id) or (id, data_dir)."""
    if "id" in kwargs:
        document_id = kwargs["id"]
    if "document_id" in kwargs:
        document_id = kwargs["document_id"]
    if "data_dir" in kwargs:
        data_dir = kwargs["data_dir"]

    if hasattr(document_id, "data_dir"):
        data_dir, document_id = document_id.data_dir, str(data_dir)
    elif hasattr(data_dir, "data_dir"):
        data_dir = data_dir.data_dir

    if document_id is not None:
        # Handle the (data_dir, id) call form.
        first = Path(str(document_id))
        second = Path(str(data_dir))
        if first.is_dir() and not second.is_dir():
            data_dir, document_id = first, str(second)
        elif second.is_dir() and not first.is_dir():
            data_dir, document_id = second, document_id

    for document in list_all(data_dir):
        if document.get("id") == document_id:
            return document
    return None


def remove(document_id=None, data_dir="data", **kwargs) -> dict:
    """Remove a document by id and save the library."""
    if "id" in kwargs:
        document_id = kwargs["id"]
    if "document_id" in kwargs:
        document_id = kwargs["document_id"]
    if "data_dir" in kwargs:
        data_dir = kwargs["data_dir"]

    if hasattr(document_id, "data_dir"):
        data_dir, document_id = document_id.data_dir, str(data_dir)
    elif hasattr(data_dir, "data_dir"):
        data_dir = data_dir.data_dir

    if document_id is not None:
        first = Path(str(document_id))
        second = Path(str(data_dir))
        if first.is_dir() and not second.is_dir():
            data_dir, document_id = first, str(second)
        elif second.is_dir() and not first.is_dir():
            data_dir, document_id = second, document_id

    library = _load(Path(data_dir))
    library["documents"] = [
        document
        for document in library["documents"]
        if not isinstance(document, dict) or document.get("id") != document_id
    ]
    store.save(Path(data_dir), "library", library)
    return library
