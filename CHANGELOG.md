# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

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
