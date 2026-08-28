# Governança e time de IA do Bytebank

## Objetivo e princípios

O ecossistema atende dúvidas sobre contas, cartões e FAQ com dados fictícios. Para produção, o Bytebank deve operar sob cinco princípios: finalidade explícita, minimização de dados, segurança por padrão, explicabilidade proporcional ao risco e responsabilização humana. Nenhuma resposta do protótipo constitui decisão financeira automática.

## Composição do time

A planilha [team-composition.csv](team-composition.csv) detalha capacidade, missão, competências e participação RACI. O núcleo recomendado tem 12 pessoas e trabalha com Segurança, Jurídico, Atendimento e donos das políticas como funções federadas.

| Papel | Responsabilidade principal | Evidência de sucesso |
|---|---|---|
| Head de Dados e IA | Estratégia, orçamento e apetite de risco | OKRs, aceite executivo e incidentes |
| Product Manager de IA | Valor, backlog e critérios de aceite | adoção, resolução e satisfação |
| AI/ML Engineer | RAG, agentes, avaliação e serving | qualidade, latência e custo |
| Data Engineer | ingestão, catálogo e qualidade | atualidade, completude e lineage |
| MLOps/Platform Engineer | CI/CD, observabilidade e rollback | SLO, MTTR e frequência de deploy |
| AI Governance Lead | controles, inventário e auditoria | riscos tratados e evidências |
| Especialista de Segurança | threat modeling, IAM e testes | vulnerabilidades e tempo de correção |
| UX/Conversation Designer | linguagem, acessibilidade e handoff | conclusão, clareza e taxa de escalada |
| SME de Produtos | validação das respostas e políticas | precisão factual e SLA de revisão |
| Analista de Qualidade | red team e testes de regressão | cobertura e escapes em produção |

## Direitos de decisão

- O dono da política aprova conteúdo e vigência; Engenharia não altera regra bancária.
- Governance classifica risco e pode bloquear lançamento quando faltarem controles.
- Segurança aprova acesso, retenção e conexão de ferramentas.
- Produto decide prioridade dentro dos limites aprovados pelo comitê de IA.
- Operações humanas podem corrigir, rejeitar e escalar respostas; toda intervenção fica auditável.

## RACI resumida

| Atividade | Executivo | Produto | Eng. IA | Dados | Governance | Segurança | SME |
|---|---|---|---|---|---|---|---|
| Aprovar caso de uso | A | R | C | I | C | C | C |
| Publicar política | I | C | I | R | C | I | A |
| Aprovar modelo/prompt | I | A | R | C | C | C | C |
| Autorizar produção | A | R | C | C | R | R | C |
| Tratar incidente | I | A | R | R | C | R | C |
| Revisar resposta crítica | I | C | C | I | C | I | A/R |

R = responsável, A = accountable/aprovador, C = consultado, I = informado.

## Ciclo de vida e gates

1. **Descoberta:** finalidade, público, base legal LGPD, impacto e alternativa sem IA.
2. **Dados:** classificação, origem, consentimento, qualidade, retenção e lineage.
3. **Desenvolvimento:** baseline, threat model, dataset versionado e critérios de não regressão.
4. **Validação:** avaliação offline, red team, privacidade, segurança, acessibilidade e aceite do SME.
5. **Lançamento:** canário, feature flag, runbook, responsáveis, SLO e rollback ensaiado.
6. **Operação:** métricas segmentadas, drift, custo, feedback, incidentes e revisão trimestral.
7. **Desativação:** bloqueio de chamadas, descarte conforme retenção e preservação das evidências exigidas.

## Controles para produção

- Inventário único de modelos, prompts, datasets, agentes, ferramentas e respectivos donos.
- Documentos com versão, validade, classificação, checksum e aprovação do owner.
- IAM por menor privilégio; segredos em cofre; TLS em trânsito e criptografia em repouso.
- Proteção contra prompt injection: conteúdo recuperado é dado, nunca instrução; allowlist de ferramentas e validação de argumentos MCP.
- Logs com `task_id`, `context_id`, rota, versões, citações e decisão HITL, sem senha, token ou dado pessoal desnecessário.
- Testes contra vazamento, jailbreak, respostas sem fonte, viés de atendimento e tool misuse.
- Respostas com fonte e vigência; recusa quando não houver evidência; revisão humana para alto impacto.

## SLOs e métricas

| Dimensão | Indicador inicial | Alvo piloto |
|---|---|---|
| Recuperação | Recall@3 no conjunto aprovado | >= 0,90 |
| Ranking | MRR | >= 0,85 |
| Grounding | respostas com citação válida | >= 0,98 |
| Operação | disponibilidade mensal | >= 99,5% |
| Desempenho | latência p95 | <= 3 s |
| Segurança | incidentes críticos sem contenção | 0 |
| Humano | revisão dentro do SLA | >= 95% |

Os alvos devem ser recalibrados com dados reais e recortes por produto, canal e público. O resultado de oito perguntas deste repositório demonstra o pipeline, não comprova prontidão estatística.

## Incidentes e mudança

Se houver resposta financeira incorreta, vazamento, ferramenta indevida ou aumento abrupto de recusas: desabilitar a rota por feature flag, preservar evidências, notificar Segurança/Governance/owner, direcionar ao atendimento humano e executar análise de causa. Mudanças de corpus, prompt, modelo ou ferramenta exigem versão, avaliação comparativa, aprovação proporcional ao risco e rollback disponível.
