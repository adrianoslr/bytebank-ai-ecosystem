"""Protótipo de grafo multiagente com contratos A2A, ferramenta MCP e HITL."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any
from uuid import uuid4

from bytebank_ai.rag import BytebankRAG


class TaskStatus(str, Enum):
    SUBMITTED = "submitted"
    WORKING = "working"
    INPUT_REQUIRED = "input-required"
    COMPLETED = "completed"


@dataclass(frozen=True)
class A2AMessage:
    task_id: str
    context_id: str
    sender: str
    recipient: str
    intent: str
    payload: dict[str, Any]
    status: TaskStatus


@dataclass
class AgentResult:
    answer: str
    citations: list[str]
    confidence: float
    requires_human: bool
    route: str
    trace: list[dict[str, Any]] = field(default_factory=list)


class LocalPolicyMCP:
    """Servidor MCP em processo que expõe uma ferramenta com entrada estruturada."""

    def __init__(self, rag: BytebankRAG) -> None:
        self.rag = rag

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name != "search_policies":
            raise ValueError(f"Ferramenta MCP desconhecida: {name}")
        results = self.rag.search(
            str(arguments["query"]),
            top_k=int(arguments.get("top_k", 3)),
            metadata_filter=arguments.get("metadata_filter"),
        )
        return {
            "content": [result.chunk.content for result in results],
            "citations": [result.chunk.id for result in results],
            "scores": [result.score for result in results],
        }


class SpecialistAgent:
    def __init__(self, name: str, category: str, mcp: LocalPolicyMCP) -> None:
        self.name = name
        self.category = category
        self.mcp = mcp

    def handle(self, message: A2AMessage) -> AgentResult:
        response = self.mcp.call_tool(
            "search_policies",
            {
                "query": message.payload["question"],
                "top_k": 3,
                "metadata_filter": {"category": self.category},
            },
        )
        confidence = max(response["scores"], default=0.0)
        if not response["content"]:
            answer = "Não encontrei evidência suficiente nas políticas desta especialidade."
        else:
            answer = "\n\n".join(response["content"])
        return AgentResult(
            answer=answer,
            citations=response["citations"],
            confidence=confidence,
            requires_human=False,
            route=self.name,
        )


class BytebankAgentGraph:
    """Roteia a solicitação, executa o especialista e aplica controles humanos."""

    ROUTES = {
        "cartoes": ("cartão", "cartao", "fatura", "limite", "senha"),
        "contas": ("conta", "pix", "transferência", "transferencia", "tarifa"),
        "atendimento": ("faq", "cadastro", "aplicativo", "app", "acesso"),
    }
    SENSITIVE_TERMS = ("fraude", "processo", "judicial", "falecimento", "bloqueio definitivo")

    def __init__(self, rag: BytebankRAG, confidence_threshold: float = 0.12) -> None:
        mcp = LocalPolicyMCP(rag)
        self.specialists = {
            "cartoes": SpecialistAgent("agente-cartoes", "cartoes", mcp),
            "contas": SpecialistAgent("agente-contas", "contas", mcp),
            "atendimento": SpecialistAgent("agente-atendimento", "faq", mcp),
        }
        self.confidence_threshold = confidence_threshold

    def run(self, question: str, human_approved: bool | None = None) -> AgentResult:
        task_id, context_id = str(uuid4()), str(uuid4())
        route = self._route(question)
        request = A2AMessage(
            task_id=task_id,
            context_id=context_id,
            sender="agente-roteador",
            recipient=self.specialists[route].name,
            intent="answer-policy-question",
            payload={"question": question},
            status=TaskStatus.SUBMITTED,
        )
        result = self.specialists[route].handle(request)
        result.trace.append(asdict(request))
        sensitive = any(term in question.lower() for term in self.SENSITIVE_TERMS)
        needs_human = sensitive or result.confidence < self.confidence_threshold
        if needs_human and human_approved is not True:
            review = A2AMessage(
                task_id=task_id,
                context_id=context_id,
                sender=result.route,
                recipient="fila-revisao-humana",
                intent="review-answer",
                payload={"draft": result.answer, "reason": "sensitive-or-low-confidence"},
                status=TaskStatus.INPUT_REQUIRED,
            )
            result.trace.append(asdict(review))
            result.answer = "Resposta retida para revisão humana."
            result.requires_human = True
        return result

    def _route(self, question: str) -> str:
        normalized = question.lower()
        scores = {
            route: sum(term in normalized for term in terms)
            for route, terms in self.ROUTES.items()
        }
        return max(scores, key=lambda route: (scores[route], route == "atendimento"))
