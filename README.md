# Analisador de Currículo × Vaga com IA Generativa

Aplicação web que compara um **currículo** com os **requisitos de uma vaga** sob a ótica de recrutadores técnicos e sistemas **ATS** (*Applicant Tracking Systems*). Devolve um índice de aderência (`0–100`), o mapa de palavras-chave presentes e ausentes, lacunas técnicas, reescritas comparativas (**Antes × Depois**) fiéis ao histórico do candidato e um resumo profissional pronto para uso.

---

## O Problema

Candidatos frequentemente enviam o mesmo currículo genérico para vagas diferentes e são reprovados na triagem automática sem saber quais termos técnicos ou evidências faltaram. Este projeto analisa o alinhamento entre currículo e anúncio de vaga, apontando o que ajustar sem fabricar experiências.

---

## Funcionalidades

- **Entrada em PDF ou texto:** extração de texto de PDFs selecionáveis ou colagem direta, com botão **"Testar com exemplo"** para avaliação imediata em 1 clique.
- **Índice de Aderência (0–100):** pontuação calculada sobre 4 critérios explícitos (50% requisitos obrigatórios, 20% desejáveis, 20% senioridade e 10% legibilidade ATS).
- **Mapa de Palavras-Chave:** separação visual entre competências já confirmadas no currículo e termos exigidos pela vaga que ainda faltam no texto.
- **Diferenciais e Lacunas:** diagnóstico objetivo dos pontos fortes do perfil e dos requisitos ainda não comprovados.
- **Reescritas de Alto Impacto (Antes × Depois):** até 5 sugestões práticas comparando a versão atual do currículo com uma versão otimizada, usando marcadores como `[inclua o % real]` em vez de inventar métricas.
- **Resumo Profissional Personalizado:** parágrafo de 3 a 4 linhas direcionado para o topo do currículo, pronto para copiar em 1 clique.
- **Exportação em Markdown (`.md`):** download do relatório completo para consulta offline.

---

## UI/UX Design System & Acessibilidade

A interface foi construída sobre um **Design System** próprio (configurado em [`.streamlit/config.toml`](.streamlit/config.toml) e variáveis CSS em [`app.py`](app.py)), seguindo escala de espaçamento de `8pt` e boas práticas de **UX Writing**:

| Categoria | Token | Valor | Aplicação na Interface |
|---|---|---|---|
| **Primary** | Electric Blue / Sky | `#2563EB` / `#60A5FA` | Botões principais (`Primary`), navegação ativa, círculo de pontuação e destaques de sugestão |
| **Success** | Mint Green / Sage | `#10B981` / `#34D399` | Pílulas de competências confirmadas e validação de arquivo PDF |
| **Accent** | Violet / Lavender | `#8B5CF6` / `#C4B5FD` | Pílulas de palavras-chave ausentes e indicadores de atenção |
| **Neutral** | Charcoal / Gray | `#111827` / `#E5E7EB` | Tipografia principal, bordas de `1px` dos cartões e divisores sobre superfície `#F3F4F6` |
| **Tipografia & Escala** | `Inter` + Grid `8pt` | Raios `8px / 12px / 16px` | Texto de leitura `>= 16px` (`1rem`), texto mínimo `>= 12px` (`0.75rem`) e alvos de toque `>= 44px` |

### Decisões de Experiência do Usuário (UX)
- **Onboarding instantâneo (`Testar com exemplo`):** permite experimentar o fluxo completo sem precisar carregar um arquivo próprio.
- **Estados de interface completos:** *Empty State* orientativo antes da primeira análise e *Skeleton Loader* animado durante o processamento da IA.
- **Responsividade mobile:** o comparativo *Antes × Depois* empilha automaticamente em coluna única em telas menores (`@media (max-width: 768px)`), com botões de no mínimo `44px` de altura e feedback visual `:active`.
- **UX Writing escaneável:** títulos com paralelismo verbal (*"1. Envie ou cole..."* / *"2. Cole os requisitos..."*) e foco no benefício para o candidato.

---

## Segurança, Privacidade e Conformidade (LGPD)

O projeto implementa múltiplas camadas de proteção no código:

| Camada | Implementação | Arquivo |
|---|---|---|
| **Proteção de Dados Pessoais (LGPD)** | `mascarar_dados_sensiveis()` detecta e substitui automaticamente **CPF**, **e-mail** e **telefone brasileiro** por `[CPF OCULTADO]`, `[EMAIL OCULTADO]` e `[TELEFONE OCULTADO]` antes do envio à API externa | [`src/analyzer.py`](src/analyzer.py) |
| **Defesa contra *Prompt Injection*** | `sanitizar_entrada_prompt()` remove caracteres de controle e neutraliza tentativas de fechar ou abrir as tags delimitadoras `<curriculo>` e `<vaga>` dentro dos textos enviados | [`src/analyzer.py`](src/analyzer.py) |
| **Blindagem de Upload de PDF** | Limite rígido de **5 MB** (`MAX_PDF_BYTES`), máximo de **15 páginas** (`MAX_PDF_PAGES`) e bloqueio de PDFs criptografados com senha | [`src/pdf_utils.py`](src/pdf_utils.py) |
| **Prevenção de XSS e XSRF** | Escape HTML (`html.escape`) em 100% dos textos retornados pelo modelo antes da renderização e `enableXsrfProtection = true` no servidor | [`app.py`](app.py) / [`.streamlit/config.toml`](.streamlit/config.toml) |
| **Deduplicação de Chamadas (SHA-256)** | `gerar_hash_analise()` calcula o hash de `(curriculo, vaga, modelo)` e reutiliza o resultado em sessão caso o usuário clique repetidamente sem alterar os dados | [`src/analyzer.py`](src/analyzer.py) / [`app.py`](app.py) |
| **Sanitização de Erros da API** | `traduzir_erro_api()` converte erros HTTP/JSON brutos (`401/403`, `404`, `429`) em mensagens claras em português, sem expor *stack traces* ou estruturas internas | [`src/analyzer.py`](src/analyzer.py) |

---

## Engenharia de Prompt

| Decisão | Objetivo |
|---|---|
| **Saída estruturada (Schema Pydantic + `response_mime_type="application/json"`)** | Garante que a interface receba sempre um contrato de dados validado (`ResultadoAnalise`) |
| **Rubrica ponderada (50% / 20% / 20% / 10%)** | Torna a nota de compatibilidade transparente e consistente |
| **Regra estrita contra alucinação** | Proíbe a invenção de cargos, ferramentas ou métricas, exigindo marcadores entre colchetes quando faltarem números |
| **Isolamento de dados por tags XML (`<curriculo>`, `<vaga>`)** | Separa instruções de sistema dos dados fornecidos pelo usuário |
| **Temperatura baixa (`0.2`)** | Reduz variabilidade entre execuções para o mesmo par currículo/vaga |

---

## Estrutura do Projeto

```text
├── .streamlit/
│   └── config.toml          # Tema do Design System e configurações de segurança (upload, XSRF)
├── src/
│   ├── analyzer.py          # Sanitização, mascaramento LGPD, chamada ao Gemini e validação Pydantic
│   ├── pdf_utils.py         # Extração segura de texto de PDF (limites de 5 MB e 15 páginas)
│   └── prompts.py           # System prompt, rubrica ATS e template delimitado por tags
├── tests/
│   └── test_analyzer.py     # 18 testes unitários e de segurança (offline, com cliente falso)
├── app.py                   # Interface web Streamlit com UI/UX Design System
├── .env.example             # Modelo de variáveis de ambiente
└── requirements.txt         # Dependências do projeto
```

---

## Como Executar Localmente

1. Gere uma chave gratuita no [Google AI Studio](https://aistudio.google.com/apikey).
2. Clone o repositório, crie o ambiente virtual e instale as dependências:

```bash
git clone https://github.com/ticiacruzcosta/analisador-curriculo-vaga.git
cd analisador-curriculo-vaga

python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

3. Configure o arquivo `.env` (ou informe a chave diretamente na barra lateral da aplicação):

```bash
cp .env.example .env         # Windows: copy .env.example .env
# Edite o arquivo .env e preencha GEMINI_API_KEY=sua_chave
```

4. Inicie o servidor local:

```bash
streamlit run app.py
```

A aplicação estará disponível em **`http://localhost:8501`**.

---

## Testes Automatizados

A suíte conta com **18 testes automatizados** cobrindo validação de JSON, limites de nota, truncamento de prompt, neutralização de *prompt injection*, mascaramento LGPD, ocultação de erros brutos da API, bloqueio de PDFs acima de 5 MB e hash de deduplicação:

```bash
pytest -v
```

Os testes utilizam um cliente simulado (`ClienteFalso`), executando em menos de 1 segundo, offline e sem consumir cota da API.

---

## Tecnologias Utilizadas

- **Python 3.11+**
- **Streamlit** (Interface Web & Design System)
- **Google Gemini SDK (`google-genai`)**
- **Pydantic v2** (Validação de Schema e Saída Estruturada)
- **pypdf** (Extração de Texto de PDF)
- **pytest** (Testes Unitários e de Segurança)
