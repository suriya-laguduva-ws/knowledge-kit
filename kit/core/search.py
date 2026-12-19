"""Keyword search over ingested passages."""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from kit.core import store

COMMON_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
    "has", "he", "in", "is", "it", "its", "of", "on", "or", "our", "she",
    "that", "the", "their", "they", "this", "to", "was", "we", "were", "with",
}


def tokenize(text: str) -> list[str]:
    return [
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if word not in COMMON_WORDS
    ]


def _documents(library) -> list[dict]:
    if isinstance(library, dict):
        return library.get("documents", [])
    if isinstance(library, list):
        return library
    if isinstance(library, (str, Path)):
        loaded = store.load(library, "library", {"documents": []})
        return loaded.get("documents", [])
    return []


def search(query: str, library=None, limit: int = 10) -> list[dict]:
    """Return the highest-scoring passages, at most `limit`."""
    if isinstance(query, (dict, list)) and isinstance(library, str):
        query, library = library, query
    if limit <= 0:
        return []
    query_terms = tokenize(query)
    if not query_terms:
        return []

    documents = _documents(library or {"documents": []})
    passages = []
    frequencies = []
    for document in documents:
        for passage in document.get("passages", []):
            text = passage.get("text", "") if isinstance(passage, dict) else str(passage)
            frequencies.append(Counter(tokenize(text)))
            passages.append((document, passage, text))

    if not passages:
        return []

    document_count = len(passages)
    results = []
    for (document, passage, text), frequency in zip(passages, frequencies):
        length = sum(frequency.values())
        if not length:
            continue
        score = 0.0
        for term in set(query_terms):
            term_frequency = frequency.get(term, 0)
            if not term_frequency:
                continue
            containing = sum(1 for other in frequencies if other.get(term, 0))
            inverse_document_frequency = math.log((document_count + 1) / (containing + 1)) + 1
            score += term_frequency * inverse_document_frequency
        if score > 0:
            results.append({
                "document": document,
                "passage": passage,
                "text": text,
                "score": round(score, 6),
            })

    results.sort(key=lambda result: (-result["score"], result["text"]))
    return results[:limit]


def search_passages(query: str, library=None, limit: int = 10) -> list[dict]:
    return search(query, library, limit)
