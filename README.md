# Analisador de Currículo x Vaga

Aplicação web em Python e Streamlit que compara um currículo (PDF, Word `.docx` ou texto) com a descrição de uma vaga. O objetivo é ajudar a identificar palavras-chave ausentes, requisitos não comprovados e pontos do currículo que podem ser reescritos para melhorar a compatibilidade em processos seletivos e sistemas de triagem (ATS).

**Acesse a aplicação online:** [https://avaliador-cv-vaga.streamlit.app/](https://avaliador-cv-vaga.streamlit.app/)

![Tela principal do Analisador de Currículo x Vaga](assets/tela-principal.png)

![Resultado da análise e mapa de palavras-chave](assets/tela-resultado.png)

## Funcionalidades

- Leitura de currículo em **PDF**, **Word (`.docx`)**, **texto (`.txt`)** ou colagem direta (até 5 MB e 15 páginas).
- **3 exemplos prontos por área** (*Tecnologia/Python*, *Design/Interfaces* e *Administrativo/Atendimento*) para testar rapidamente.
- Nota de compatibilidade (0 a 100) calculada localmente em Python com base na proporção de termos técnicos atendidos, estrutura em tópicos e presença de resultados quantificados.
- Separação entre palavras-chave confirmadas no currículo e termos exigidos pela vaga que não aparecem no texto, com grifo direto no anúncio da vaga.
- Sugestões de escrita comparando o trecho atual com uma versão ajustada para a vaga.
- Geração de **resumo profissional** para o topo do currículo e **mensagem curta pronta para enviar ao recrutador** (LinkedIn / Candidatura).
- **Lista de verificação (checklist) interativa** para acompanhar a revisão antes de enviar o currículo e seção de **Perguntas Frequentes (FAQ)**.
- Exportação da análise em Markdown (`.md`).

## Estrutura do projeto

```text
├── .streamlit/
│   └── config.toml          # Tema e configurações do servidor Streamlit
├── src/
│   ├── analyzer.py          # Comparação de palavras-chave, pontuação e validação Pydantic
│   ├── pdf_utils.py         # Extração e validação de arquivos PDF, DOCX e TXT
│   └── prompts.py           # Templates de texto e regras de avaliação
├── tests/
│   └── test_analyzer.py     # Testes unitários automatizados
├── app.py                   # Interface Streamlit
└── requirements.txt
```

## Como rodar localmente

1. Clone o repositório e instale as dependências em um ambiente virtual:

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

2. Inicie o Streamlit:

```bash
streamlit run app.py
```

A aplicação abrirá em `http://localhost:8501`.

## Testes

Para executar a suíte de testes unitários:

```bash
pytest -v
```

## Tecnologias

- Python
- Streamlit
- Pydantic
- pypdf
- pytest
