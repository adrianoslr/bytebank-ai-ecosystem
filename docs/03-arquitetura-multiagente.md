# Arquitetura multiagente

## Visão de execução

```mermaid
flowchart TB
  C[Canal autenticado] --> GW[Gateway / sessão]
  GW --> IN[Guardrail de entrada]
  IN --> RT[Agente roteador]
  RT --> AC[Agente de contas]
  RT --> CC[Agente de cartões]
  RT --> AT[Agente de atendimento]

  AC <-->|A2A: task + message + artifact| RT
  CC <-->|A2A: task + message + artifact| RT
  AT <-->|A2A: task + message + artifact| RT

  AC --> MC[MCP Client]
  CC --> MC
  AT --> MC
  MC -->|tools/call com schema| MS[MCP Server de políticas]
  MS --> RAG[(Retriever + políticas autorizadas)]

  AC --> RISK{Sensível, baixa confiança ou conflito?}
  CC --> RISK
  AT --> RISK
  RISK -- não --> OUT[Guardrail de saída + citações]
  RISK -- sim --> HITL[Fila Human-in-the-Loop]
  HITL -->|aprovar, editar, rejeitar ou escalar| OUT
  OUT --> C

  RT --> OBS[Tracing e auditoria]
  MC --> OBS
  HITL --> OBS
  OUT --> OBS
```

## Responsabilidades

- **Roteador:** classifica a intenção, escolhe uma especialidade e cria a tarefa; não responde regras bancárias.
- **Especialistas:** consultam somente a categoria permitida e elaboram o rascunho com evidências.
- **MCP Server:** oferece `search_policies` com entrada estruturada e aplica filtros; não recebe autoridade irrestrita.
- **Revisor humano:** decide casos de fraude, disputa jurídica, falecimento, bloqueio definitivo, baixa confiança ou conflito de fontes.
- **Observabilidade:** correlaciona cada etapa por `task_id` e `context_id`, mede qualidade, custo, latência e intervenções.

## A2A e MCP

A2A é o protocolo entre agentes. O protótipo representa mensagens com remetente, destinatário, intenção, payload, status, `task_id` e `context_id`. Em produção, o Agent Card anuncia capacidades e autenticação; tarefas passam por estados como `submitted`, `working`, `input-required`, `completed`, `failed` e `canceled`; artefatos carregam a resposta ou evidências. Idempotency key, timeout, retry com backoff e assinatura evitam duplicação e adulteração.

MCP conecta agentes a ferramentas e contexto. O cliente chama `search_policies`; o servidor valida nome e argumentos, aplica ACL, consulta o RAG e devolve conteúdo, score e citações. Transporte, autenticação e autorização são decisões de implantação. A2A delega trabalho entre agentes; MCP não delega agência, apenas oferece recursos controlados.

## Human-in-the-Loop

O grafo pausa antes da resposta quando encontra termo sensível ou score abaixo do limiar. O revisor vê pergunta, rascunho, fontes, versões, score, rota e motivo. Pode aprovar, editar, rejeitar ou escalar. A edição humana não deve atualizar automaticamente modelo ou política; vira feedback rotulado sujeito a curadoria.

SLA e prioridade dependem do risco: fraude ativa e bloqueio têm prioridade alta; baixa confiança informativa pode receber tratamento normal. Se a fila estiver indisponível, o sistema recusa com orientação de canal oficial, sem liberar o rascunho.

## Segurança e falhas

| Risco | Controle |
|---|---|
| Prompt injection em documento | tratar fonte como dado, delimitar contexto e ignorar instruções recuperadas |
| Agente chama ferramenta indevida | allowlist por identidade, schema estrito e menor privilégio |
| Loop ou fan-out excessivo | limite de passos, orçamento, timeout e circuit breaker |
| Confused deputy | autorização pelo usuário e recurso, não pela alegação do agente |
| Duplicação A2A | idempotência por tarefa e operação |
| Fonte desatualizada | validade, owner, versão e bloqueio de documento expirado |
| PII em tracing | redaction antes do log e retenção mínima |
| Revisor sobrecarregado | triagem por risco, capacidade, SLA e fallback de recusa |

## Evolução para produção

Substituir o roteamento por classificador avaliado, hospedar o MCP Server em domínio isolado, persistir estado de tarefas, aplicar OIDC/mTLS, adotar filas duráveis e OpenTelemetry. A liberação deve começar em shadow mode, avançar para canário com categorias de baixo risco e manter feature flags por rota e ferramenta.
