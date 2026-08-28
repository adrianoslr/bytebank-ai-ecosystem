# Arquitetura RAG

## Fluxo completo

```mermaid
flowchart LR
  subgraph Offline[Ingestão e indexação]
    S[Políticas e FAQ] --> V[Validação de schema e metadados]
    V --> P[Parsing e normalização]
    P --> C[Chunking com vínculo à origem]
    C --> E[Representação TF-IDF ou embeddings]
    E --> I[(Índice vetorial / lexical)]
    V --> K[(Catálogo, versão e ACL)]
  end
  subgraph Online[Consulta]
    U[Canal digital] --> G[API Gateway + autenticação]
    G --> Q[Guardrails de entrada]
    Q --> R[Retriever híbrido + filtros ACL]
    I --> R
    K --> R
    R --> RR[Reranker]
    RR --> B[Prompt com contexto não confiável]
    B --> L[LLM]
    L --> O[Validação, citação e política de recusa]
    O --> H{Risco ou baixa confiança?}
    H -- não --> U
    H -- sim --> HR[Fila de revisão humana]
  end
  O --> M[Logs, métricas e feedback]
  R --> M
  HR --> M
```

O protótipo implementa ingestão JSONL, validação mínima, chunking por parágrafos, TF-IDF, similaridade de cosseno, filtro por metadados, ranking, resposta extrativa e citações. Em produção, a interface do recuperador pode receber embeddings, banco vetorial e reranker sem alterar o contrato externo.

## Contrato dos dados

Cada registro em `data/policies.jsonl` contém `id`, `title`, `content` e `metadata`. Os metadados mínimos são `category`, `version`, `effective_date`, `owner` e `confidentiality`. Produção deve acrescentar `expires_at`, ACL por grupo, hash da fonte, URI de origem e status de aprovação.

A política de chunking preserva parágrafos e não mistura documentos. Isso mantém cada citação rastreável. A versão de demonstração limita o chunk por palavras; documentos regulatórios reais pedem parsing estrutural de títulos, tabelas e anexos.

## Recuperação e geração

A consulta vira vetor TF-IDF e é comparada aos chunks por cosseno. Resultados com score zero são descartados; filtros de metadados restringem a especialidade. A “geração” é extrativa para execução offline: reúne os trechos encontrados e retorna IDs de chunk. Um LLM em produção deve receber somente os trechos autorizados, declarar insuficiência de evidência e produzir citações validadas contra os resultados recuperados.

## Avaliação

- **Recall@k:** proporção de perguntas em que o documento esperado aparece nos primeiros `k` resultados.
- **MRR:** média do inverso da posição do primeiro documento relevante.
- **Cobertura de citação:** proporção de respostas que apresentam ao menos uma referência.
- **Groundedness:** afirmações sustentadas pelo contexto, a ser julgada por humano e avaliador automatizado calibrado.
- **Answer correctness:** correção da resposta frente ao gabarito e à versão vigente da política.

O arquivo `data/evaluation.json` contém oito perguntas fictícias e seus documentos esperados. O relatório gerado em `evaluation-report.json` é reproduzível. Para produção, separar conjuntos de desenvolvimento e teste, ampliar paráfrases e negativos difíceis, segmentar métricas e calcular intervalos de confiança.

## Glossário

| Termo | Definição |
|---|---|
| RAG | Geração aumentada por recuperação: busca evidências antes de responder. |
| Chunk | Trecho indexável que preserva referência ao documento de origem. |
| Embedding | Vetor denso que representa proximidade semântica. |
| TF-IDF | Peso lexical que destaca termos frequentes no trecho e raros no corpus. |
| Similaridade de cosseno | Mede o ângulo entre vetores; quanto maior, mais próximos. |
| Retriever | Componente que seleciona candidatos relevantes. |
| Reranker | Modelo que reordena os candidatos com análise mais cara e precisa. |
| Índice vetorial | Estrutura para busca aproximada por similaridade. |
| Grounding | Vínculo verificável entre resposta e evidência fornecida. |
| Alucinação | Conteúdo não sustentado pelas fontes ou fatos disponíveis. |
| ACL | Lista de controle de acesso aplicada antes de entregar conteúdo ao modelo. |
| Recall@k | Cobertura de resultados relevantes dentro das primeiras `k` posições. |
| MRR | Qualidade média da posição do primeiro resultado relevante. |
| Drift | Mudança na distribuição dos dados, consultas ou qualidade ao longo do tempo. |
