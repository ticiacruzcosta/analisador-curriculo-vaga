# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [2.0.0] - 2026-12-12

### Adicionado
- Subnotas reais retornadas pelo modelo (`CriteriosNota`) com cálculo determinístico da nota ponderada (`50% / 20% / 20% / 10%`).
- Contrato `ProvedorLLM` (`Protocol`) e adaptador `GeminiProvider` com coleta de metadados de tokens.
- API REST v1 (`/api/v1/analisar`, `/api/v1/analisar/arquivo` para upload de PDF/DOCX/TXT, `/api/v1/ranking`) com CORS configurável, `X-Request-ID`, logs estruturados em JSON e documentação OpenAPI de erros.
- Integração opcional Streamlit → FastAPI via variável `API_BASE_URL` (ativa no `docker-compose.yml`).
- Suíte de avaliação de prompt (`evals/`) executável com `pytest -m eval`.
- Reabertura de análises salvas e indicador de evolução (`delta`) no histórico local.
- Análise estática de segurança (`bandit`) e auditoria de dependências (`pip-audit`) na CI, além de `.pre-commit-config.yaml` e ADRs em `docs/adr/`.

### Corrigido
- Aplicado mascaramento LGPD no fluxo de ranking de vagas.
- Proteção com `threading.Lock`, TTL e limpeza periódica de memória no cache LRU e no rate limiter.
- Proteção contra ZIP bomb na leitura de `.docx` (`MAX_DOCX_XML_BYTES`), uso de `ip.is_global` na proteção anti-SSRF e validação de `Content-Type`.
- Removido truncamento silencioso do anúncio da vaga na aba "Vaga x Currículo".

### Alterado
- Ranking de vagas agora executa em paralelo com `ThreadPoolExecutor`.
- Cobertura de testes ampliada (incluindo `src/pdf_utils.py`) com limite mínimo de 85% na CI.

## [1.0.0] - 2026-12-10

### Adicionado
- API REST com FastAPI (`/health`, `/analisar`), com limite de requisições por IP.
- `Dockerfile` e `docker-compose.yml` (interface + API).
- Histórico local de análises em SQLite (opcional, `HISTORICO_LOCAL=1`) com gráfico de evolução.
- Comparação de um currículo com até 3 vagas, com ranking por nota.
- Importação do texto da vaga por link (com proteção contra SSRF).
- Exportação do resultado em PDF e aba de gráficos.
- Análise em português ou inglês.
- CI (GitHub Actions) com ruff, mypy, pytest e cobertura mínima.

### Alterado
- `app.py` dividido em módulos (`src/ui`, `src/exemplos.py`, `src/destaque.py`).
- Chamada ao Gemini com retry e backoff exponencial, cache de resultados e logs.
- Dependências separadas em `requirements.txt`, `requirements-api.txt` e `requirements-dev.txt`.
- Prompt do sistema reforçado contra injeção de instruções no currículo ou na vaga.
