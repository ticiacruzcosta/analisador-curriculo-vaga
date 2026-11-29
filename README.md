# 📄 Analisador de Currículo × Vaga com IA Generativa

Aplicação web que compara o **seu currículo** com a **descrição de uma vaga** e devolve uma nota de compatibilidade, palavras-chave ausentes, lacunas e sugestões concretas de melhoria. Usa o **Google Gemini** e uma interface em **Streamlit**.

> 📸 **Adicione aqui um GIF ou prints da aplicação funcionando** (salve em `docs/` e referencie: `![Demo](docs/demo.gif)`).

## 🎯 Problema

Muita gente envia o mesmo currículo para todas as vagas e é barrada na triagem (por recrutadores ou sistemas ATS) sem saber o porquê. Este projeto mostra, para cada vaga, o que está alinhado, o que falta e como reescrever trechos do currículo.

## ✨ Funcionalidades

- Upload do currículo em **PDF** ou colagem de texto
- **Nota de compatibilidade (0–100)** com critérios explícitos e pesos definidos
- Palavras-chave **encontradas** e **ausentes**
- **Lacunas** reais do candidato em relação à vaga
- Até 5 **melhorias** com trecho original, reescrita e motivo
- **Resumo profissional** sugerido para a vaga
- Download da análise em Markdown

## 🎨 UI/UX Design System

A interface foi projetada com um **Design System** consistente, priorizando escaneabilidade, hierarquia visual clara e feedback imediato de estado:

| Categoria | Token | Valor | Aplicação na Interface |
|---|---|---|---|
| **Primary** | Electric Blue / Sky | `#2563EB` / `#60A5FA` | Botões principais (`Primary`), navegação ativa, círculos de pontuação e bordas de sugestão |
| **Success** | Mint Green / Sage | `#10B981` / `#34D399` | Pílulas de palavras-chave encontradas e confirmação de upload de PDF |
| **Accent** | Violet / Lavender | `#8B5CF6` / `#C4B5FD` | Pílulas de palavras-chave ausentes e métricas de atenção |
| **Neutral** | Charcoal / Gray | `#111827` / `#E5E7EB` | Tipografia principal, bordas de `1px` dos cartões e divisores sobre fundo `#F3F4F6` |
| **Typography & Grid** | `Inter` + Grid `8pt` | Raios `8px / 12px / 16px` | `8px` em botões, `12px` em campos/blocos comparativos e `16px` nos cartões com `Shadow SM` |

### Decisões de Experiência do Usuário (UX)
- **Onboarding com 1 clique (`Preencher exemplo`):** permite testar imediatamente a ferramenta sem precisar ter um PDF ou anúncio de vaga aberto.
- **Prevenção de ambiguidade na entrada:** abas separadas para **Enviar arquivo PDF** e **Colar texto do currículo**, com contador de caracteres em tempo real.
- **Leitura rápida por contraste semântico:** palavras-chave encontradas (`#10B981`) e ausentes (`#8B5CF6`) em pílulas visuais + comparativo **Antes × Depois** lado a lado para cada sugestão de reescrita.

## 🧠 Decisões de engenharia de prompt

| Decisão | Por quê |
|---|---|
| **Saída estruturada** (schema Pydantic + `response_mime_type=json`) | A interface recebe dados validados, sem depender de "adivinhar" texto livre |
| **Rubrica de nota com pesos** (50% obrigatórios, 20% desejáveis, 20% senioridade, 10% clareza) | Deixa a nota explicável e mais consistente |
| **Regra "nunca invente fatos"** + marcadores como `[inclua o número real]` | Evita que a IA fabrique experiências no currículo do usuário |
| **Dados delimitados por tags** (`<curriculo>`, `<vaga>`) e instrução de tratá-los como dados | Mitiga *prompt injection* vindo de textos colados |
| **Temperatura baixa (0.2)** | Análises mais estáveis entre execuções |
| **Limite de tamanho** dos textos | Controla custo e tamanho do prompt |

Os prompts ficam em [`src/prompts.py`](src/prompts.py), separados da lógica, para facilitar testes e iterações.

## 🏗️ Estrutura

```
├── app.py               # interface Streamlit
├── src/
│   ├── analyzer.py      # chamada ao Gemini, validação e formatação
│   ├── prompts.py       # system prompt e template
│   └── pdf_utils.py     # extração de texto do PDF
├── tests/               # testes com cliente falso (sem gastar API)
├── .env.example         # modelo de configuração
└── requirements.txt
```

## 🚀 Como rodar

1. Gere uma chave gratuita em [Google AI Studio](https://aistudio.google.com/apikey).
2. Instale e configure:

```bash
git clone https://github.com/ticiacruzcosta/analisador-curriculo-vaga.git
cd analisador-curriculo-vaga

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # Windows: copy .env.example .env
# edite o .env e cole sua GEMINI_API_KEY
```

3. Inicie:

```bash
streamlit run app.py
```

> Se aparecer erro de modelo inexistente, confira os nomes atuais na [documentação do Gemini](https://ai.google.dev/gemini-api/docs/models) e ajuste `GEMINI_MODEL` no `.env`.

## 🧪 Testes

```bash
pytest
```

Os testes usam um **cliente falso**, então rodam rápido, offline e sem consumir cota da API.

## 🔒 Privacidade e segurança

- A chave fica no `.env`, que está no `.gitignore`. **Nunca a suba para o GitHub.**
- Na camada gratuita do Gemini, o Google pode usar os dados enviados para melhorar seus produtos. **Remova CPF, telefone e endereço** antes de analisar.
- A IA pode errar: sempre revise as sugestões antes de usá-las.

## ⚠️ Limitações

- PDFs escaneados (imagem) não têm texto extraível; nesse caso, cole o texto.
- A nota é uma estimativa orientativa, não substitui a análise de um recrutador.
- Qualidade depende da clareza da descrição da vaga.

## 🔭 Próximos passos

- [ ] Gerar carta de apresentação personalizada para a vaga
- [ ] Comparar o currículo com várias vagas e ranquear
- [ ] Suporte a `.docx`
- [ ] Deploy no Streamlit Community Cloud
- [ ] Avaliar a consistência da nota com um conjunto de exemplos

## 🛠️ Tecnologias

Python · Streamlit · Google Gemini (`google-genai`) · Pydantic · pypdf · pytest
