from pathlib import Path
import unittest

from bytebank_ai.agents import BytebankAgentGraph
from bytebank_ai.evaluation import evaluate, load_questions
from bytebank_ai.rag import BytebankRAG, load_documents

ROOT = Path(__file__).resolve().parents[1]


class RAGTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.documents = load_documents(ROOT / "data" / "policies.jsonl")
        cls.rag = BytebankRAG(cls.documents)

    def test_metadata_is_preserved(self) -> None:
        self.assertEqual(self.documents[0].metadata["owner"], "Produtos de Conta")

    def test_retrieval_finds_pix_policy(self) -> None:
        result = self.rag.search("Qual é o limite noturno do Pix?", top_k=1)
        self.assertEqual(result[0].chunk.document_id, "POL-CONTA-002")

    def test_metadata_filter_limits_specialty(self) -> None:
        results = self.rag.search("limite", metadata_filter={"category": "cartoes"})
        self.assertTrue(results)
        self.assertTrue(all(item.chunk.metadata["category"] == "cartoes" for item in results))

    def test_answers_include_citations(self) -> None:
        answer = self.rag.answer("Como recuperar minha senha?")
        self.assertTrue(answer.citations)
        self.assertIn("FAQ-APP-001", answer.citations[0])

    def test_labeled_evaluation_is_perfect(self) -> None:
        result = evaluate(self.rag, load_questions(ROOT / "data" / "evaluation.json"))
        self.assertEqual(result.recall_at_k, 1.0)
        self.assertEqual(result.mean_reciprocal_rank, 1.0)


class AgentGraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        rag = BytebankRAG.from_jsonl(ROOT / "data" / "policies.jsonl")
        cls.graph = BytebankAgentGraph(rag)

    def test_card_question_routes_to_card_agent(self) -> None:
        result = self.graph.run("Quando posso alterar o vencimento da fatura?")
        self.assertEqual(result.route, "agente-cartoes")
        self.assertFalse(result.requires_human)
        self.assertTrue(result.citations)

    def test_sensitive_question_stops_for_human_review(self) -> None:
        result = self.graph.run("Como contesto uma fraude no cartão?")
        self.assertTrue(result.requires_human)
        self.assertEqual(result.answer, "Resposta retida para revisão humana.")
        self.assertEqual(result.trace[-1]["status"].value, "input-required")


if __name__ == "__main__":
    unittest.main()
