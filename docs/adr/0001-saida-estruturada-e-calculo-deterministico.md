# ADR 0001 — Saída Estruturada com Pydantic e Cálculo Determinístico da Nota

- **Status:** Aceito
- **Data:** 2026-12-12

## Contexto
Modelos de linguagem podem retornar JSON malformado ou gerar uma nota geral inconsistente com os critérios parciais descritos no próprio texto. Na versão 1.0, os indicadores secundários da interface eram estimativas derivadas da nota geral.

## Decisão
1. Usar **Structured Outputs** do Google Gemini vinculados diretamente ao schema Pydantic `ResultadoAnalise` (`SCHEMA_VERSION = 3`), incluindo o subobjeto `CriteriosNota` com os 4 critérios reais (0 a 100).
2. Recalcular `nota_compatibilidade` **deterministicamente no Python** via `@model_validator` usando os pesos documentados: 50% requisitos obrigatórios, 20% desejáveis, 20% senioridade e 10% estrutura ATS.
3. Desacoplar o núcleo do SDK do Gemini por meio do contrato `ProvedorLLM` (`typing.Protocol`), permitindo injetar outros provedores ou mocks sem alterar a lógica de negócio.

## Consequências
- **Positivas:** pontuação transparente e auditável; falhas de formato são convertidas em erros amigáveis; testes unitários e de avaliação (`evals/`) ficam independentes do SDK.
- **Trade-offs:** respostas antigas salvas no SQLite sem o campo `criterios` continuam válidas via fallback compatível (`criterios: CriteriosNota | None = None`).
