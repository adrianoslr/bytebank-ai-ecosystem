# Bytebank AI Ecosystem

Portfólio técnico de preparação para produção de atendimento bancário com governança, RAG e orquestração multiagente. O cenário, as políticas e os resultados são fictícios; o código roda offline e não executa decisões financeiras.

## O que foi construído

- Governança, composição de equipe, RACI, gates, controles, SLOs e resposta a incidentes.
- Arquitetura RAG ponta a ponta com glossário, corpus versionado e metadados.
- Pipeline funcional em Python: JSONL, chunking, TF-IDF, filtros, ranking, resposta extrativa e citações.
- Avaliação com Recall@3, MRR e cobertura de citações.
- Grafo multiagente com roteador, três especialistas, mensagens A2A, ferramenta MCP e HITL.

## Arquitetura do repositório

```text
data/                  políticas fictícias e perguntas de avaliação
docs/                  governança e diagramas Mermaid
src/bytebank_ai/       RAG, avaliação, agentes e CLI
tests/                 regressões do pipeline e do grafo
evaluation-report.json relatório reproduzível da execução local
```

## Executar

Requer Python 3.11 ou superior e não possui dependências de runtime. No PowerShell:

```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m bytebank_ai.cli rag "Qual é o limite noturno do Pix?"
.venv\Scripts\python.exe -m bytebank_ai.cli agents "Como contesto uma fraude no cartão?"
.venv\Scripts\python.exe -m bytebank_ai.cli evaluate --output evaluation-report.json
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Em outro ambiente, crie a venv com `python -m venv .venv` e troque o caminho do executável por `.venv/bin/python` em Linux/macOS.

## Resultados da demonstração

No conjunto controlado de oito perguntas, a execução atual registra Recall@3, MRR e cobertura de citação iguais a `1,0`. É um smoke test de arquitetura, não evidência de desempenho produtivo. O próximo experimento deve usar amostra maior, negativos difíceis, avaliação humana cega e intervalos de confiança.

Uma consulta comum é roteada ao especialista e respondida com IDs de chunk. Uma consulta sobre fraude gera tarefa A2A para cartões, usa a busca por meio do contrato MCP e termina em `input-required`, sem expor o rascunho antes da decisão humana.

## Decisões e trade-offs

O baseline lexical foi escolhido para reprodutibilidade, inspeção e execução sem credenciais. Ele não compreende bem sinônimos ou contexto longo. A evolução natural é recuperação híbrida (BM25 + embeddings), reranking e um gerador com saída estruturada, preservando filtros e citações.

O grafo está em processo e síncrono para tornar contratos e transições legíveis. Produção exige estado durável, autenticação entre serviços, retries idempotentes, tracing distribuído, limites de custo e isolamento das ferramentas.

## Narrativa de portfólio

**Problema:** transformar documentos internos em atendimento auditável sem delegar decisões sensíveis à automação.

**Abordagem:** começar por papéis e controles, estabelecer um baseline RAG mensurável e então adicionar especialização e intervenção humana. Essa ordem reduz o risco de construir orquestração sofisticada sobre conhecimento sem owner ou critério de qualidade.

**Evidências:** corpus com provenance, avaliação executável, citações por chunk, testes de roteamento e uma trilha A2A/HITL correlacionada.

**Aprendizados:** métricas perfeitas em dataset pequeno pedem ceticismo; segurança de agentes depende mais de limites de autoridade e observabilidade do que da qualidade isolada do prompt.

## Desenvolvimento de carreira

- Conte decisões e trade-offs, não apenas ferramentas usadas.
- Leve métricas com tamanho e origem da amostra; declare limitações sem esconder resultados.
- Demonstre parceria com Produto, Segurança, Jurídico, SMEs e Operações.
- Em entrevistas, explique uma falha do baseline e como o experimento seguinte a distinguiria.
- Evite dados reais, marcas de cliente e segredos em portfólio; use cenários sintéticos como este.

## Documentação

- [Governança e time](docs/01-governanca.md)
- [Arquitetura RAG e glossário](docs/02-arquitetura-rag.md)
- [Arquitetura multiagente](docs/03-arquitetura-multiagente.md)
- [Planilha de composição](docs/team-composition.csv)
