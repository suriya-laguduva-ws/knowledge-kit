"""Keyword search over the indexed library using BM25."""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import TypedDict

from kit.core import library

_TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
_STOP_WORDS = frozenset(
    {
        "a",
        "about",
        "after",
        "again",
        "all",
        "also",
        "am",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "being",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "doing",
        "down",
        "during",
        "each",
        "few",
        "for",
        "from",
        "further",
        "had",
        "has",
        "have",
        "having",
        "he",
        "her",
        "here",
        "hers",
        "him",
        "his",
        "how",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "itself",
        "just",
        "me",
        "more",
        "most",
        "my",
        "no",
        "nor",
        "not",
        "of",
        "on",
        "once",
        "only",
        "or",
        "other",
        "our",
        "ours",
        "out",
        "over",
        "own",
        "same",
        "she",
        "should",
        "so",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "theirs",
        "them",
        "themselves",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "to",
        "too",
        "under",
        "until",
        "up",
        "very",
        "was",
        "we",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "whom",
        "why",
        "will",
        "with",
        "would",
        "you",
        "your",
    }
)
_K1 = 1.5
_B = 0.75
_MAX_RESULTS = 10


class SearchResult(TypedDict):
    document_id: str
    title: str
    score: float
    passage: str


def _terms(text: str) -> list[str]:
    return [term for term in _TOKEN.findall(text.casefold()) if term not in _STOP_WORDS]


def search(data_dir: str | Path, query: str, limit: int = _MAX_RESULTS) -> list[SearchResult]:
    """Return the highest-scoring passages for a query, up to 10."""
    query_terms = set(_terms(query))
    result_limit = min(limit, _MAX_RESULTS)
    if not query_terms or result_limit <= 0:
        return []

    passages = [
        (document["id"], document["title"], passage, Counter(_terms(passage)))
        for document in library.list_all(data_dir)
        for passage in document["passages"]
    ]
    if not passages:
        return []

    document_frequency = Counter(
        term for _, _, _, frequencies in passages for term in frequencies
    )
    average_length = sum(sum(frequencies.values()) for _, _, _, frequencies in passages) / len(passages)
    average_length = average_length or 1
    passage_count = len(passages)

    results: list[SearchResult] = []
    for document_id, title, passage, frequencies in passages:
        length = sum(frequencies.values())
        score = 0.0
        for term in sorted(query_terms):
            frequency = frequencies[term]
            if not frequency:
                continue
            inverse_frequency = math.log(
                1 + (passage_count - document_frequency[term] + 0.5) / (document_frequency[term] + 0.5)
            )
            denominator = frequency + _K1 * (1 - _B + _B * length / average_length)
            score += inverse_frequency * frequency * (_K1 + 1) / denominator
        if score > 0:
            results.append(
                {"document_id": document_id, "title": title, "score": score, "passage": passage}
            )

    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:result_limit]
