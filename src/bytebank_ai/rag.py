"""Pipeline RAG local, determinístico e sem dependências externas."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import re
from typing import Iterable

_TOKEN_PATTERN = re.compile(r"[a-záàâãéêíóôõúç0-9]+", re.IGNORECASE)


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    content: str
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    title: str
    content: str
    metadata: dict[str, str]


@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    score: float


@dataclass(frozen=True)
class Answer:
    text: str
    citations: tuple[str, ...]
    confidence: float


def load_documents(path: str | Path) -> list[Document]:
    """Carrega documentos JSONL e preserva metadados para filtros e auditoria."""
    documents: list[Document] = []
    with Path(path).open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            raw = json.loads(line)
            try:
                documents.append(
                    Document(
                        id=raw["id"],
                        title=raw["title"],
                        content=raw["content"],
                        metadata=raw.get("metadata", {}),
                    )
                )
            except KeyError as error:
                raise ValueError(f"Campo obrigatório ausente na linha {line_number}: {error}") from error
    return documents


def chunk_documents(documents: Iterable[Document], max_words: int = 90) -> list[Chunk]:
    """Divide por parágrafos, mantendo cada trecho ligado ao documento de origem."""
    chunks: list[Chunk] = []
    for document in documents:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", document.content) if part.strip()]
        current: list[str] = []
        current_size = 0
        sequence = 1
        for paragraph in paragraphs:
            words = paragraph.split()
            if current and current_size + len(words) > max_words:
                chunks.append(_make_chunk(document, sequence, current))
                sequence += 1
                current, current_size = [], 0
            current.append(paragraph)
            current_size += len(words)
        if current:
            chunks.append(_make_chunk(document, sequence, current))
    return chunks


def _make_chunk(document: Document, sequence: int, paragraphs: list[str]) -> Chunk:
    return Chunk(
        id=f"{document.id}#chunk-{sequence}",
        document_id=document.id,
        title=document.title,
        content="\n\n".join(paragraphs),
        metadata=document.metadata,
    )


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in _TOKEN_PATTERN.findall(text) if len(token) > 1]


class BytebankRAG:
    """Recuperador TF-IDF com geração extrativa e referências verificáveis."""

    def __init__(self, documents: Iterable[Document], max_words: int = 90) -> None:
        self.chunks = chunk_documents(documents, max_words=max_words)
        if not self.chunks:
            raise ValueError("O índice requer pelo menos um documento com conteúdo.")
        self._term_counts = [Counter(_tokens(f"{chunk.title} {chunk.content}")) for chunk in self.chunks]
        document_frequency = Counter(term for counts in self._term_counts for term in counts)
        total = len(self.chunks)
        self._idf = {term: math.log((total + 1) / (frequency + 1)) + 1 for term, frequency in document_frequency.items()}
        self._vectors = [self._vector(counts) for counts in self._term_counts]

    @classmethod
    def from_jsonl(cls, path: str | Path, max_words: int = 90) -> BytebankRAG:
        return cls(load_documents(path), max_words=max_words)

    def _vector(self, counts: Counter[str]) -> dict[str, float]:
        return {term: (1 + math.log(count)) * self._idf[term] for term, count in counts.items()}

    def search(
        self,
        query: str,
        top_k: int = 3,
        metadata_filter: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        query_counts = Counter(_tokens(query))
        query_vector = {
            term: (1 + math.log(count)) * self._idf.get(term, 0.0)
            for term, count in query_counts.items()
            if term in self._idf
        }
        results: list[SearchResult] = []
        for chunk, vector in zip(self.chunks, self._vectors):
            if metadata_filter and any(chunk.metadata.get(key) != value for key, value in metadata_filter.items()):
                continue
            score = _cosine(query_vector, vector)
            if score > 0:
                results.append(SearchResult(chunk=chunk, score=score))
        return sorted(results, key=lambda result: (-result.score, result.chunk.id))[:top_k]

    def answer(self, query: str, top_k: int = 3) -> Answer:
        results = self.search(query, top_k=top_k)
        if not results:
            return Answer(
                text="Não encontrei uma política interna que sustente uma resposta.",
                citations=(),
                confidence=0.0,
            )
        excerpts = [f"{result.chunk.title}: {result.chunk.content}" for result in results]
        return Answer(
            text="\n\n".join(excerpts),
            citations=tuple(result.chunk.id for result in results),
            confidence=results[0].score,
        )


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot_product = sum(value * right.get(term, 0.0) for term, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    return dot_product / (left_norm * right_norm) if left_norm and right_norm else 0.0
