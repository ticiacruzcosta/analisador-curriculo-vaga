# Analisador de Currículo x Vaga

[![CI](https://github.com/ticiacruzcosta/analisador-curriculo-vaga/actions/workflows/ci.yml/badge.svg)](https://github.com/ticiacruzcosta/analisador-curriculo-vaga/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Aplicação web full-stack em Python (**FastAPI** + interface web HTML/CSS/JS servida no mesmo domínio, com alternativa opcional em Streamlit) que compara um currículo (PDF, Word ou texto) com a descrição de uma vaga usando a API do Google Gemini. O objetivo é ajudar a identificar palavras-chave ausentes, requisitos não comprovados e pontos do currículo que podem ser reescritos para melhorar a triagem em sistemas ATS.

**Acesse o site completo no Render (App + API):** [https://analisador-curriculo-vaga-api.onrender.com/](https://analisador-curriculo-vaga-api.onrender.com/) *(plano gratuito pode levar ~30s para acordar no primeiro acesso)*  
**Documentação interativa da API (Swagger):** [https://analisador-curriculo-vaga-api.onrender.com/docs](https://analisador-curriculo-vaga-api.onrender.com/docs)

![Tela principal do Analisador de Currículo x Vaga](assets/tela-principal.png)

![Resultado da análise e mapa de palavras-chave](assets/tela-resultado.png)

## Funcionalidades

- Leitura de currículo em PDF, Word (`.docx`), texto (`.txt`) ou colagem direta (até 5 MB e 15 páginas).
- 3 exemplos prontos por área (*Tecnologia/Python*, *Design/Interfaces* e *Administrativo/Atendimento*) para testar sem chave de API.
- Nota de aderência (0 a 100) calculada deterministicamente a partir de **4 critérios reais** retornados pelo modelo: 50% requisitos obrigatórios, 20% desejáveis, 20% senioridade e 10% estrutura/legibilidade ATS.
- Separação entre palavras-chave encontradas e ausentes, com destaque visual no anúncio completo (com rolagem).
- Sugestões de reescrita sem inventar dados, resumo profissional e mensagem pronta para o recrutador.
- **Análise em português ou inglês.**
- **Importação do texto da vaga por link**, com bloqueio de endereços não globais (proteção contra SSRF) e validação de `Content-Type`.
- **Comparação concorrente com até 3 vagas** (`ThreadPoolExecutor`), com ranking por nota e mascaramento LGPD.
- **Gráficos** de palavras-chave e dos 4 critérios reais da pontuação.
- **Exportação em PDF** e em Markdown.
- **Histórico local interativo** (SQLite opt-in via `HISTORICO_LOCAL=1`) com evolução da nota, delta vs. análise anterior e reabertura de análises salvas.
- Ocultação opcional (ativa por padrão) de CPF, e-mail e telefone antes do envio do texto (LGPD) em todos os fluxos.
- **API REST v1** (`POST /api/v1/analisar`, `POST /api/v1/analisar/arquivo`, `POST /api/v1/ranking`, `GET /health`) com rate limit thread-safe, CORS configurável, `X-Request-ID` e logs estruturados em JSON.
- **Integração opcional Streamlit → FastAPI** via `API_BASE_URL` (ativada automaticamente no `docker-compose.yml`).

## Arquitetura

```mermaid
flowchart LR
    U[Usuário] --> UI[Streamlit<br/>app.py + src/ui]
    C[Cliente HTTP] --> API[FastAPI<br/>api/main.py]
    UI --> CORE
    API --> CORE
    subgraph CORE [Núcleo - src/]
        PDF[pdf_utils<br/>leitura de arquivos]
        LGPD[analyzer<br/>mascaramento + sanitização]
        RT[analyzer<br/>retry + cache]
        VAL[Pydantic<br/>validação do JSON]
    end
    PDF --> LGPD --> RT --> G[(Gemini API)]
    G --> VAL
    UI --> H[(SQLite<br/>histórico opcional)]
```

### Decisões técnicas

Veja os registros completos em [`docs/adr/`](docs/adr/):

- **Saída estruturada + cálculo determinístico ([ADR 0001](docs/adr/0001-saida-estruturada-e-calculo-deterministico.md))**: o Gemini retorna 4 critérios reais (`CriteriosNota`) via Pydantic e a nota final ponderada é calculada no Python. O núcleo usa um contrato `ProvedorLLM` (`Protocol`), desacoplando a regra de negócio do SDK do Google.
- **Privacidade primeiro ([ADR 0002](docs/adr/0002-privacidade-lgpd-e-historico-opt-in.md))**: CPF, e-mail e telefone são ocultados antes do envio em todos os fluxos; o arquivo não é salvo; o histórico guarda só o resultado e é opt-in.
- **Defesa contra *prompt injection*, SSRF e ZIP bombs ([ADR 0003](docs/adr/0003-defesa-ssrf-e-limites-de-parsing.md))**: tags delimitadoras neutralizadas, bloqueio de IPs não globais (`ip.is_global`), validação de `Content-Type` e checagem do tamanho descomprimido em `.docx`.
- **Resiliência e concorrência**: retry com backoff exponencial para erros transitórios, cache LRU thread-safe com TTL, rate limiter thread-safe com limpeza de memória e ranking paralelo de vagas.
- **Observabilidade e qualidade de IA**: logs estruturados em JSON com `X-Request-ID`, métricas de cache em `/health` e suíte de avaliação de prompt (`evals/`) executável sob demanda (`pytest -m eval`).

### Limitações conhecidas

- A importação por link não funciona em páginas que exigem login ou renderizam via JavaScript (ex.: LinkedIn); nesses casos, cole o texto.
- PDFs escaneados (imagem) não têm texto extraível; não há OCR.
- As subnotas vêm de um modelo de linguagem e podem variar levemente entre execuções (a temperatura baixa `0.2` reduz a variância).

## Estrutura do projeto

```text
├── api/main.py              # API REST v1 (FastAPI) + servidor da interface web
├── web/                     # Interface web (HTML/CSS/JS) consumindo /api/v1/*
├── src/
│   ├── analyzer.py          # Mascaramento LGPD, chamada ao Gemini (retry/cache) e validação Pydantic
│   ├── pdf_utils.py         # Extração e validação de PDF/DOCX/TXT
│   ├── prompts.py           # Prompt do sistema (multi-idioma) e template de entrada
│   ├── historico.py         # Histórico em SQLite
│   ├── ranking.py           # Comparação de um currículo com várias vagas
│   ├── relatorio_pdf.py     # Exportação em PDF
│   ├── vaga_url.py          # Importação da vaga por link (anti-SSRF)
│   ├── destaque.py          # Grifo de termos e subnotas
│   ├── exemplos.py          # Exemplos prontos
│   └── ui/                  # Estilos, resultado e seções extras da interface
├── tests/                   # Testes unitários, de API e de fumaça da interface
├── .github/workflows/ci.yml # Lint, tipos, testes e build do Docker
├── app.py                   # Interface Streamlit
├── Dockerfile / docker-compose.yml
├── pyproject.toml           # ruff, mypy, pytest, cobertura
└── requirements*.txt        # produção, API e desenvolvimento
```

## Como rodar localmente

1. Crie uma chave de API no [Google AI Studio](https://aistudio.google.com/apikey).
2. Clone o repositório e instale as dependências em um ambiente virtual:

```bash
git clone https://github.com/ticiacruzcosta/analisador-curriculo-vaga.git
cd analisador-curriculo-vaga

python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

3. Copie `.env.example` para `.env` e adicione sua chave (ou informe-a na própria aplicação):

```bash
copy .env.example .env
```

4. Inicie a interface:

```bash
streamlit run app.py
```

Ela abrirá em `http://localhost:8501`.

### API REST

```bash
pip install -r requirements-api.txt
uvicorn api.main:app --reload
```

Documentação interativa em `http://localhost:8000/docs`. Exemplo:

```bash
curl -X POST http://localhost:8000/api/v1/analisar \
  -H "Content-Type: application/json" -H "X-Gemini-Key: SUA_CHAVE" \
  -d '{"curriculo": "<texto com 50+ caracteres>", "vaga": "<texto da vaga>", "idioma": "pt"}'

# Upload direto de PDF/DOCX/TXT:
curl -X POST http://localhost:8000/api/v1/analisar/arquivo \
  -H "X-Gemini-Key: SUA_CHAVE" \
  -F "arquivo=@curriculo.pdf" -F "vaga=<texto da vaga>"
```

### Com Docker

```bash
docker compose up --build
# interface: http://localhost:8501   |   API: http://localhost:8000/docs
```

## Testes e qualidade

```bash
pip install -r requirements-dev.txt
pytest                      # testes + cobertura (sem consumir a API do Gemini)
GEMINI_API_KEY=... pytest -m eval   # avaliação de qualidade do prompt (golden dataset)
ruff check . && ruff format --check .
mypy src api evals
```

A CI roda lint, tipos, testes (com cobertura mínima de 85%), análise estática de segurança (`bandit`), auditoria de dependências (`pip-audit`) e build Docker em Python 3.11, 3.12 e 3.13 a cada push.

## Tecnologias

Python · Streamlit · FastAPI · Google GenAI SDK · Pydantic · SQLite · fpdf2 · pypdf · pytest · ruff · mypy · Docker · GitHub Actions

## Roadmap

- OCR para PDFs escaneados.
- Autenticação opcional para histórico multiusuário em nuvem.
- Suporte a provedores alternativos (OpenAI / Ollama local) aproveitando o contrato `ProvedorLLM`.

Contribuições são bem-vindas: veja [CONTRIBUTING.md](CONTRIBUTING.md). Histórico de versões em [CHANGELOG.md](CHANGELOG.md). Licença [MIT](LICENSE).
