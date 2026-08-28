"""Interface de linha de comando para as demonstrações do portfólio."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from bytebank_ai.agents import BytebankAgentGraph
from bytebank_ai.evaluation import evaluate, load_questions, save_report
from bytebank_ai.rag import BytebankRAG

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DOCUMENTS = ROOT / "data" / "policies.jsonl"
DEFAULT_QUESTIONS = ROOT / "data" / "evaluation.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Demonstrações do ecossistema de IA do Bytebank")
    subparsers = parser.add_subparsers(dest="command", required=True)
    rag_parser = subparsers.add_parser("rag", help="Consulta o pipeline RAG")
    rag_parser.add_argument("question")
    agent_parser = subparsers.add_parser("agents", help="Executa o grafo multiagente")
    agent_parser.add_argument("question")
    agent_parser.add_argument("--human-approved", action="store_true")
    evaluation_parser = subparsers.add_parser("evaluate", help="Avalia a recuperação")
    evaluation_parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    rag = BytebankRAG.from_jsonl(DEFAULT_DOCUMENTS)
    if args.command == "rag":
        print(json.dumps(asdict(rag.answer(args.question)), indent=2, ensure_ascii=False))
    elif args.command == "agents":
        result = BytebankAgentGraph(rag).run(args.question, human_approved=args.human_approved)
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    else:
        result = evaluate(rag, load_questions(DEFAULT_QUESTIONS))
        if args.output:
            save_report(result, args.output)
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
