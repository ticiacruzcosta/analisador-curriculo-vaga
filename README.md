# Analisador de Currículo x Vaga

[![CI](https://github.com/ticiacruzcosta/analisador-curriculo-vaga/actions/workflows/ci.yml/badge.svg)](https://github.com/ticiacruzcosta/analisador-curriculo-vaga/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Aplicação web em Python e Streamlit (com API REST em FastAPI) que compara um currículo (PDF, Word ou texto) com a descrição de uma vaga usando a API do Google Gemini. O objetivo é ajudar a identificar palavras-chave ausentes, requisitos não comprovados e pontos do currículo que podem ser reescritos para melhorar a triagem em sistemas ATS.

**Acesse a aplicação online:** [https://avaliador-cv-vaga.streamlit.app/](https://avaliador-cv-vaga.streamlit.app/)

![Tela principal do Analisador de Currículo x Vaga](assets/tela-principal.png)

![Resultado da análise e mapa de palavras-chave](assets/tela-resultado.png)

## Funcionalidades

- Leitura de currículo em PDF, Word (`.docx`), texto (`.txt`) ou colagem direta (até 5 MB e 15 páginas).
- 3 exemplos prontos por área (*Tecnologia/Python*, *Design/Interfaces* e *Administrativo/Atendimento*) para testar sem chave de API.
- Nota de aderência (0 a 100) baseada em 4 critérios: 50% requisitos obrigatórios, 20% desejáveis, 20% senioridade e 10% estrutura/legibilidade ATS.
- Separação entre palavras-chave encontradas e ausentes, com destaque visual no anúncio.
- Sugestões de reescrita sem inventar dados, resumo profissional e mensagem pronta para o recrutador.
- **Análise em português ou inglês.**
- **Importação do texto da vaga por link**, com bloqueio de endereços internos (proteção contra SSRF).
- **Comparação com até 3 vagas**, com ranking por nota.
- **Gráficos** de palavras-chave e indicadores.
- **Exportação em PDF** e em Markdown.
- **Histórico local de análises** (SQLite) com evolução da nota; é opcional (`HISTORICO_LOCAL=1`) porque em servidor compartilhado seria visível a todos.
- Ocultação opcional (ativa por padrão) de CPF, e-mail e telefone antes do envio do texto (LGPD).
- **API REST** (`POST /analisar`, `GET /health`) com limite de requisições por IP.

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

- **Saída estruturada com Pydantic**: o Gemini responde em JSON conforme um schema; a resposta é validada e a nota é limitada a 0–100. Respostas fora do formato viram erro amigável, não exceção.
- **Defesa contra *prompt injection***: currículo e vaga ficam entre tags delimitadoras que são neutralizadas se aparecerem no texto, e o prompt do sistema manda ignorar instruções contidas nos dados.
- **Privacidade primeiro**: CPF, e-mail e telefone são ocultados antes do envio; o arquivo não é salvo; o histórico guarda só o resultado (nunca o texto do currículo) e é opt-in.
- **Resiliência**: retry com backoff exponencial apenas para erros transitórios (429, 503, timeout); erros permanentes (chave inválida) falham imediatamente. Resultados idênticos vêm de um cache LRU em memória.
- **Núcleo independente de interface**: Streamlit e FastAPI usam o mesmo `src/`, o que facilita testar sem a UI.

### Limitações conhecidas

- Os indicadores "Abrangência", "Estrutura" e "Clareza" são estimativas derivadas da nota geral e da proporção de palavras-chave, não medições independentes do modelo.
- A importação por link não funciona em páginas que exigem login ou renderizam via JavaScript (ex.: LinkedIn); nesses casos, cole o texto.
- PDFs escaneados (imagem) não têm texto extraível; não há OCR.
- A nota vem de um modelo de linguagem e pode variar um pouco entre execuções.

## Estrutura do projeto

```text
├── api/main.py              # API REST (FastAPI)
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
curl -X POST http://localhost:8000/analisar \
  -H "Content-Type: application/json" -H "X-Gemini-Key: SUA_CHAVE" \
  -d '{"curriculo": "<texto com 50+ caracteres>", "vaga": "<texto da vaga>", "idioma": "pt"}'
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
ruff check . && ruff format --check .
mypy src api
```

A CI roda essas verificações em Python 3.11, 3.12 e 3.13 a cada push.

## Tecnologias

Python · Streamlit · FastAPI · Google GenAI SDK · Pydantic · SQLite · fpdf2 · pypdf · pytest · ruff · mypy · Docker · GitHub Actions

## Roadmap

- OCR para PDFs escaneados.
- Subnotas reais retornadas pelo modelo (no lugar das estimativas).
- Fazer a interface consumir a API em vez do núcleo diretamente.

Contribuições são bem-vindas: veja [CONTRIBUTING.md](CONTRIBUTING.md). Histórico de versões em [CHANGELOG.md](CHANGELOG.md). Licença [MIT](LICENSE).
