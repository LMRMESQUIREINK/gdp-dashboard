"""
A faithful, independent reimplementation of the real chunking algorithm in
FareedKhan-dev/KG-Pipeline's code.ipynb (cell 24) -- a word-based sliding
window with overlap, stepping back `overlap` words at the start of each new
chunk so a fact split across the boundary still appears whole in one chunk.

Not a copy: read from the real notebook's output and rebuilt from scratch,
same convention this project applies to every reimplementation.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Chunk:
    text: str
    chunk_number: int
    word_count: int


def chunk_text(text: str, chunk_size: int, overlap: int) -> List[Chunk]:
    """Split `text` into word-count-bounded chunks with a word overlap
    between consecutive chunks. Mirrors the real notebook's own loop,
    including its safety-valve against a step that makes no progress."""
    if overlap >= chunk_size and chunk_size > 0:
        raise ValueError(
            f"overlap ({overlap}) must be smaller than chunk_size ({chunk_size})"
        )

    words = text.split()
    total_words = len(words)
    if total_words == 0:
        return []

    chunks: List[Chunk] = []
    start_index = 0
    chunk_number = 1

    while start_index < total_words:
        end_index = min(start_index + chunk_size, total_words)
        chunk_words = words[start_index:end_index]
        chunks.append(
            Chunk(
                text=" ".join(chunk_words),
                chunk_number=chunk_number,
                word_count=len(chunk_words),
            )
        )

        next_start_index = start_index + chunk_size - overlap
        if next_start_index <= start_index:
            if end_index == total_words:
                break
            next_start_index = start_index + 1

        start_index = next_start_index
        chunk_number += 1

        if chunk_number > total_words:
            break

    return chunks
