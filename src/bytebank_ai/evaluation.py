"""Métricas simples e reproduzíveis para avaliar a recuperação."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from bytebank_ai.rag import BytebankRAG


@dataclass(frozen=True)
class EvaluationResult:
    query_count: int
    recall_at_k: float
    mean_reciprocal_rank: float
    citation_coverage: float


def load_questions(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(encoding="utf-8") as source:
        return json.load(source)


def evaluate(rag: BytebankRAG, questions: list[dict[str, str]], top_k: int = 3) -> EvaluationResult:
    if not questions:
        raise ValueError("A avaliação requer ao menos uma pergunta.")
    hits = 0
    reciprocal_rank = 0.0
    cited = 0
    for item in questions:
        results = rag.search(item["question"], top_k=top_k)
        ranked_ids = [result.chunk.document_id for result in results]
        expected = item["expected_document_id"]
        if expected in ranked_ids:
            hits += 1
            reciprocal_rank += 1 / (ranked_ids.index(expected) + 1)
        if rag.answer(item["question"], top_k=top_k).citations:
            cited += 1
    total = len(questions)
    return EvaluationResult(
        query_count=total,
        recall_at_k=hits / total,
        mean_reciprocal_rank=reciprocal_rank / total,
        citation_coverage=cited / total,
    )


def save_report(result: EvaluationResult, path: str | Path) -> None:
    Path(path).write_text(json.dumps(asdict(result), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
