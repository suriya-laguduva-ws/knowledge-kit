"""Card C01 passages: split a document into passages. See BACKLOG.md."""

SIZE = 80
OVERLAP = 20


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    Raises ValueError unless 0 <= overlap < size.
    """
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be non-negative and less than size")

    words = text.split()
    passages = []
    for start in range(0, len(words), size - overlap):
        end = start + size
        passages.append(" ".join(words[start:end]))
        if end >= len(words):
            break
    return passages
