from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """
    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        # TODO: split into sentences, group into chunks
        text = text.strip()
        if not text:
            return []
        sentences = re.split(r'(?<=[.!?])(?:\s+)', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        chunks: list[str] = []
        for i in range(0, len(sentences), self.max_sentences_per_chunk):
            chunk_sentences = sentences[i:i + self.max_sentences_per_chunk]
            chunks.append(" ".join(chunk_sentences).strip())

        return chunks


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        # TODO: implement recursive splitting strategy
        text = text.strip()
        if not text:
            return []
        return [part.strip() for part in self._split(text, self.separators) if part.strip()]

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        # TODO: recursive helper used by RecursiveChunker.chunk
        current_text = current_text.strip()

        if not current_text:
            return []
        
        if len(current_text) <= self.chunk_size:
            return [current_text]
        
        if not remaining_separators:
            return [current_text[i:i + self.chunk_size] for i in range(0, len(current_text), self.chunk_size)]

        separator = remaining_separators[0]
        next_separators = remaining_separators[1:]

        if separator == "":
            return [
                current_text[i:i + self.chunk_size].strip()
                for i in range(0, len(current_text), self.chunk_size)
                if current_text[i:i + self.chunk_size].strip()
            ]
        
        parts = current_text.split(separator)

        if len(parts) == 1:
            return self._split(current_text, next_separators)
        
        chunks: list[str] = []
        buffer = ""
        for part in parts:
            part = part.strip()
            if not part:
                continue

            candidate = part if not buffer else buffer + separator + part

            if len (candidate) <= self.chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.extend(self._split(buffer, next_separators))
                buffer = part

        if buffer:
            chunks.extend(self._split(buffer, next_separators))

        return chunks

def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    # TODO: implement cosine similarity formula
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        raise ValueError("Vectors must be non-empty and of the same length")
    dot = sum(a*b for a,b in zip(vec_a, vec_b))

    norm_a = math.sqrt(sum(a*a for a in vec_a))
    norm_b = math.sqrt(sum(b*b for b in vec_b))

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    
    return dot/(norm_a*norm_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        # TODO: call each chunker, compute stats, return comparison dict
        strategies = {
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size),
            "by_sentences": SentenceChunker(),
            "recursive": RecursiveChunker(chunk_size=chunk_size),
        }

        comparison = {}

        for name, chunker in strategies.items():
            chunks = chunker.chunk(text)
            chunk_lengths = [len(c) for c in chunks]
            chunk_count = len(chunks)

            comparison[name] = {
                "chunks": chunks,
                "count": chunk_count,
                "avg_chunk_length": sum(chunk_lengths) / chunk_count if chunk_count > 0 else 0,
                "max_chunk_length": max(chunk_lengths) if chunk_count > 0 else 0,
                "min_chunk_length": min(chunk_lengths) if chunk_count > 0 else 0,
            }

        return comparison