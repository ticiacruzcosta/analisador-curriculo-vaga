# Analisador de Currículo x Vaga

Aplicação web em Python e Streamlit que compara um currículo (PDF ou texto) com a descrição de uma vaga usando a API do Google Gemini. O objetivo é ajudar a identificar palavras-chave ausentes, requisitos não comprovados e pontos do currículo que podem ser reescritos para melhorar a triagem em sistemas ATS.

**Acesse a aplicação online:** [https://avaliador-cv-vaga.streamlit.app/](https://avaliador-cv-vaga.streamlit.app/)

![Tela principal do Analisador de Currículo x Vaga](assets/tela-principal.png)

![Resultado da análise e mapa de palavras-chave](assets/tela-resultado.png)

## Funcionalidades

- Leitura de currículo em PDF, Word (`.docx`), texto (`.txt`) ou colagem direta (até 5 MB e 15 páginas).
- 3 exemplos prontos por área (*Tecnologia/Python*, *Design/Interfaces* e *Administrativo/Atendimento*) para testar na hora.
- Nota de aderência (0 a 100) baseada em 4 critérios:
  - 50% requisitos obrigatórios
  - 20% requisitos desejáveis
  - 20% nível de senioridade
  - 10% estrutura e legibilidade ATS
- Separação entre palavras-chave encontradas no currículo e termos pedidos na vaga que não aparecem no texto, com destaque visual no anúncio.
- Sugestões de reescrita comparando o trecho atual com uma versão ajustada para a vaga, sem inventar dados ou métricas.
- Resumo profissional sugerido para o topo do currículo e mensagem curta pronta para enviar ao recrutador.
- Lista de verificação para revisar o currículo antes do envio e seção de dúvidas frequentes.
- Ocultação opcional (ativa por padrão) de CPF, e-mail e telefone antes do envio do texto (LGPD).
- Download do resultado em Markdown (`.md`).

## Estrutura do projeto

```text
├── .streamlit/
│   └── config.toml          # Tema e configurações do servidor Streamlit
├── src/
│   ├── analyzer.py          # Sanitização, mascaramento LGPD, chamada ao Gemini e validação Pydantic
│   ├── pdf_utils.py         # Extração e validação de PDF
│   └── prompts.py           # System prompt e template de entrada
├── tests/
│   └── test_analyzer.py     # Testes unitários com cliente simulado
├── app.py                   # Interface Streamlit
├── .env.example             # Exemplo de configuração de variáveis de ambiente
└── requirements.txt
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

3. Copie o arquivo `.env.example` para `.env` e adicione sua chave (ou informe diretamente na barra lateral da aplicação):

```bash
copy .env.example .env
```

4. Inicie o Streamlit:

```bash
streamlit run app.py
```

A aplicação abrirá em `http://localhost:8501`.

## Testes

Os testes rodam localmente sem consumir a API do Gemini:

```bash
pytest -v
```

## Tecnologias

- Python
- Streamlit
- Google GenAI SDK (`google-genai`)
- Pydantic
- pypdf
- pytest
