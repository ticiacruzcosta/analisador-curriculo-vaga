"""Interface Streamlit do Analisador de Currículo x Vaga — UI/UX Design System."""
import html
import os

import streamlit as st
from dotenv import load_dotenv

from src.analyzer import (
    DEFAULT_MODEL,
    AnaliseError,
    ConfigError,
    analisar,
    criar_cliente,
    faixa_nota,
    resultado_para_markdown,
)
from src.pdf_utils import PDFError, extrair_texto_pdf

load_dotenv(override=True)

st.set_page_config(
    page_title="Analisador de Currículo × Vaga | UI/UX Design System",
    page_icon="📄",
    layout="wide",
)

EXEMPLO_CV = (
    "Maria Silva — Desenvolvedora Python e UI/UX Júnior\n"
    "Resumo: 2 anos de experiência no desenvolvimento de aplicações web e APIs REST em Python, "
    "com foco em usabilidade, prototipação no Figma e modelagem de banco de dados SQL.\n\n"
    "Experiência Profissional:\n"
    "- Desenvolvedora Backend Júnior na TechSolutions (2024–Atual):\n"
    "  Criei endpoints e consultas no banco de dados PostgreSQL para o sistema interno de RH. "
    "Colaborei com o time de produto na definição de fluxos de tela e versionamento com Git.\n"
    "- Estagiária de Desenvolvimento Web na WebStudio (2023–2024):\n"
    "  Desenvolvi interfaces responsivas, protótipos no Figma e scripts de automação em Python.\n\n"
    "Formação e Competências:\n"
    "Graduação em Sistemas de Informação. Habilidades: Python, SQL, PostgreSQL, APIs REST, Git, Figma, HTML/CSS."
)

EXEMPLO_VAGA = (
    "Desenvolvedor(a) Python Júnior / Pleno\n\n"
    "Responsabilidades:\n"
    "- Desenvolver e manter APIs REST escaláveis em Python;\n"
    "- Escrever consultas SQL otimizadas e garantir a qualidade do código com testes automatizados;\n"
    "- Colaborar com designers de UI/UX na implementação de interfaces centradas no usuário.\n\n"
    "Requisitos obrigatórios:\n"
    "- Experiência prática com Python e construção de APIs REST;\n"
    "- Domínio de SQL (PostgreSQL ou MySQL) e controle de versão com Git;\n"
    "- Experiência com testes automatizados utilizando pytest.\n\n"
    "Requisitos desejáveis:\n"
    "- Conhecimento em Docker e pipelines de integração contínua (CI/CD);\n"
    "- Noções de Design Systems e prototipação no Figma."
)

# Tokens e estilos do UI/UX Design System:
# Primary: Electric Blue #2563EB | Sky #60A5FA
# Success: Mint Green #10B981 | Sage #34D399
# Accent:  Violet #8B5CF6 | Lavender #C4B5FD
# Neutral: Charcoal #111827 | Gray #E5E7EB | Surface #F3F4F6
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

      html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #111827;
      }

      .block-container {
        padding-top: 1.75rem;
        padding-bottom: 3rem;
        max-width: 1180px;
      }

      /* Cartões do Design System (Corner Radius: 16px, Shadow SM) */
      .ds-card,
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #E5E7EB !important;
        border-radius: 16px !important;
        box-shadow: 0 1px 3px 0 rgba(17, 24, 39, 0.06), 0 1px 2px -1px rgba(17, 24, 39, 0.04) !important;
      }

      /* Botões (Corner Radius: 8px) */
      div.stButton > button[kind="primary"] {
        background-color: #2563EB !important;
        color: #FFFFFF !important;
        border: 1px solid #2563EB !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.25rem !important;
        box-shadow: 0 1px 2px rgba(37, 99, 235, 0.18) !important;
        transition: all 0.15s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: #1D4ED8 !important;
        border-color: #1D4ED8 !important;
      }

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {
        background-color: #FFFFFF !important;
        color: #2563EB !important;
        border: 1px solid #2563EB !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: all 0.15s ease !important;
      }
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {
        background-color: #EFF6FF !important;
        color: #1D4ED8 !important;
      }

      /* Inputs e Textareas (Corner Radius: 12px) */
      div[data-baseweb="input"] > div,
      div[data-baseweb="textarea"] > div {
        border-radius: 12px !important;
        border-color: #E5E7EB !important;
        background-color: #F9FAFB !important;
      }
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within {
        border-color: #2563EB !important;
        box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.25) !important;
        background-color: #FFFFFF !important;
      }

      /* Navegação da Sidebar estilo Card "Navigation" */
      .ds-nav-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 12px;
        border-radius: 8px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 6px;
      }
      .ds-nav-active {
        background-color: #EFF6FF;
        color: #2563EB;
      }
      .ds-nav-muted {
        background-color: transparent;
        color: #4B5563;
        font-weight: 500;
      }
      .ds-dot {
        width: 7px;
        height: 7px;
        border-radius: 9999px;
        background-color: #2563EB;
        display: inline-block;
      }

      /* Pílulas e Tags do Design System */
      .ds-tag {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 4px 11px;
        border-radius: 9999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin: 3px 4px 3px 0;
      }
      .ds-tag-mint {
        background-color: #ECFDF5;
        color: #10B981;
        border: 1px solid #34D399;
      }
      .ds-tag-violet {
        background-color: #F5F3FF;
        color: #8B5CF6;
        border: 1px solid #C4B5FD;
      }
      .ds-tag-sky {
        background-color: #DBEAFE;
        color: #2563EB;
      }

      /* Card de Score estilo Card de Perfil do Design System */
      .ds-score-circle {
        width: 72px;
        height: 72px;
        border-radius: 9999px;
        background-color: #EFF6FF;
        border: 3px solid #2563EB;
        color: #2563EB;
        font-size: 1.55rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 0 auto;
      }

      /* Comparativo Antes x Depois */
      .ds-box-original {
        background-color: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 14px;
        height: 100%;
      }
      .ds-box-sugestao {
        background-color: #EFF6FF;
        border: 1px solid #60A5FA;
        border-radius: 12px;
        padding: 14px;
        height: 100%;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

chave_env_presente = bool(os.getenv("GEMINI_API_KEY"))
tem_resultado = "resultado" in st.session_state

# ---------------------------------------------------------------------------
# SIDEBAR — Card "Navigation" do UI/UX Design System
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="padding: 4px 4px 12px 4px;">
          <div style="font-size: 1.05rem; font-weight: 800; color: #111827; letter-spacing: -0.02em;">
            Analisador ATS
          </div>
          <div style="font-size: 0.78rem; color: #6B7280;">
            Currículo × Vaga · UI/UX Design System
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    nav_entrada_cls = "ds-nav-item ds-nav-active" if not tem_resultado else "ds-nav-item ds-nav-muted"
    nav_result_cls = "ds-nav-item ds-nav-active" if tem_resultado else "ds-nav-item ds-nav-muted"
    dot_entrada = '<span class="ds-dot"></span>' if not tem_resultado else ""
    dot_result = '<span class="ds-dot"></span>' if tem_resultado else ""

    st.markdown(
        f"""
        <div style="margin-bottom: 14px;">
          <div class="{nav_entrada_cls}">
            <span>1. Entrada de Dados</span>
            {dot_entrada}
          </div>
          <div class="{nav_result_cls}">
            <span>2. Diagnóstico ATS</span>
            {dot_result}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("**Configuração da API**")
    api_key = st.text_input(
        "Chave da API Gemini",
        type="password",
        placeholder="Usando chave do arquivo .env" if chave_env_presente else "Cole sua GEMINI_API_KEY",
        help="Opcional se GEMINI_API_KEY estiver definida no arquivo .env.",
    )
    modelo = st.text_input("Modelo", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))

    api_conectada = bool(api_key or chave_env_presente)
    cor_toggle = "#2563EB" if api_conectada else "#D1D5DB"
    pos_toggle = "flex-end" if api_conectada else "flex-start"
    texto_status = "API Conectada" if api_conectada else "Aguardando Chave"

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; justify-content:space-between; padding: 8px 2px 12px 2px;">
          <span style="font-size:0.82rem; font-weight:500; color:#374151;">{texto_status}</span>
          <span style="width:34px; height:18px; border-radius:9999px; background:{cor_toggle}; display:inline-flex; align-items:center; justify-content:{pos_toggle}; padding:2px;">
            <span style="width:14px; height:14px; border-radius:9999px; background:#FFFFFF;"></span>
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("Tokens do Design System"):
        st.markdown(
            """
            <div style="font-size:0.76rem; color:#4B5563; line-height:1.6;">
              <div><strong style="color:#2563EB;">● Primary:</strong> Electric Blue <code>#2563EB</code></div>
              <div><strong style="color:#60A5FA;">● Secondary:</strong> Sky <code>#60A5FA</code></div>
              <div><strong style="color:#10B981;">● Success:</strong> Mint Green <code>#10B981</code></div>
              <div><strong style="color:#8B5CF6;">● Accent:</strong> Violet <code>#8B5CF6</code></div>
              <div><strong style="color:#111827;">● Neutral:</strong> Charcoal <code>#111827</code></div>
              <div style="margin-top:4px;"><strong>Tipografia:</strong> Inter · Grid 8pt · Radius 8/12/16px</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(
        "Privacidade: na camada gratuita do Gemini, o Google pode processar os textos enviados. "
        "Remova CPF, telefone e endereço antes de analisar."
    )

# ---------------------------------------------------------------------------
# CABEÇALHO PRINCIPAL + BOTÃO TERTIARY "PREENCHER EXEMPLO"
# ---------------------------------------------------------------------------
col_titulo, col_exemplo = st.columns([3.5, 1.2], vertical_alignment="center")
with col_titulo:
    st.markdown(
        """
        <div>
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
            <span class="ds-tag ds-tag-sky" style="margin:0;">UI/UX Design System</span>
            <span style="font-size:0.78rem; color:#6B7280; font-weight:500;">Simulador de Triagem ATS</span>
          </div>
          <h1 style="font-size:1.65rem; font-weight:800; color:#111827; margin:0; letter-spacing:-0.025em;">
            Comparar Currículo com Vaga
          </h1>
          <p style="font-size:0.9rem; color:#6B7280; margin-top:4px; margin-bottom:0;">
            Envie seu currículo e cole a descrição da vaga para avaliar compatibilidade, palavras-chave e sugestões de reescrita.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_exemplo:
    if st.button("Preencher exemplo", type="secondary", use_container_width=True):
        st.session_state["cv_texto"] = EXEMPLO_CV
        st.session_state["vaga_texto"] = EXEMPLO_VAGA
        st.rerun()

st.write("")

# ---------------------------------------------------------------------------
# SEÇÃO 1: FORMULÁRIO EM 2 CARTÕES (CURRÍCULO × VAGA)
# ---------------------------------------------------------------------------
col_cv, col_vaga = st.columns(2, gap="medium")

with col_cv:
    with st.container(border=True):
        st.markdown(
            """
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">1. Seu Currículo</span>
              <span class="ds-tag ds-tag-sky" style="margin:0;">PDF ou Texto</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        aba_pdf, aba_texto = st.tabs(["Enviar arquivo PDF", "Colar texto do currículo"])
        with aba_pdf:
            arquivo = st.file_uploader(
                "Selecione um PDF com texto selecionável",
                type=["pdf"],
                help="Documentos escaneados como imagem não possuem texto selecionável.",
            )
            if arquivo:
                st.markdown(
                    f'<span class="ds-tag ds-tag-mint">✓ Arquivo carregado: {html.escape(arquivo.name)}</span>',
                    unsafe_allow_html=True,
                )
        with aba_texto:
            texto_colado = st.text_area(
                "Texto completo do currículo",
                height=210,
                key="cv_texto",
                placeholder="Cole aqui suas experiências, formação, projetos e tecnologias...",
            )

        qtd_cv = len((st.session_state.get("cv_texto") or "").strip())
        status_cv = "PDF selecionado" if arquivo else f"{qtd_cv} / 15.000 caracteres no texto"
        st.caption(f"Status: {status_cv} · Remova dados sensíveis (CPF, telefone, endereço).")

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">2. Descrição da Vaga</span>
              <span class="ds-tag ds-tag-sky" style="margin:0;">{qtd_vaga} / 15.000 caract.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Cole os requisitos obrigatórios, desejáveis e responsabilidades da vaga",
            height=265,
            key="vaga_texto",
            placeholder="Cole aqui a descrição completa da vaga...",
        )
        st.caption("Inclua requisitos técnicos, senioridade esperada e diferenciais da vaga.")

if st.button("Analisar Compatibilidade →", type="primary", use_container_width=True):
    try:
        curriculo = extrair_texto_pdf(arquivo) if arquivo else texto_colado
        cliente = criar_cliente(api_key or None)
        with st.spinner("Analisando currículo e requisitos da vaga com Gemini..."):
            st.session_state["resultado"] = analisar(curriculo, vaga, cliente, modelo)
    except (PDFError, ConfigError, AnaliseError) as e:
        st.session_state.pop("resultado", None)
        st.error(str(e))

# ---------------------------------------------------------------------------
# SEÇÃO 2: DIAGNÓSTICO ATS (CARDS DO DESIGN SYSTEM)
# ---------------------------------------------------------------------------
r = st.session_state.get("resultado")
if r:
    st.write("")
    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; margin: 8px 0 12px 0;">
          <div>
            <h2 style="font-size:1.25rem; font-weight:800; color:#111827; margin:0;">
              Diagnóstico de Compatibilidade ATS
            </h2>
            <p style="font-size:0.82rem; color:#6B7280; margin:2px 0 0 0;">
              Rubrica ponderada: 50% requisitos obrigatórios · 20% desejáveis · 20% senioridade · 10% estrutura ATS
            </p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_score, col_parecer = st.columns([4.5, 7.5], gap="medium")

    # Card Esquerdo: Score + 3 Métricas alinhadas (inspirado no Profile Card do Design System)
    with col_score:
        with st.container(border=True):
            faixa = faixa_nota(r.nota_compatibilidade)
            qtd_ok = len(r.palavras_chave_encontradas)
            qtd_falta = len(r.palavras_chave_ausentes)
            qtd_melhorias = len(r.melhorias)

            st.markdown(
                f"""
                <div style="text-align:center; padding: 6px 4px 10px 4px;">
                  <div class="ds-score-circle">{r.nota_compatibilidade}</div>
                  <div style="font-size:1rem; font-weight:700; color:#111827; margin-top:10px;">
                    {html.escape(faixa)}
                  </div>
                  <div style="font-size:0.78rem; color:#6B7280; margin-top:2px;">
                    Nota de Compatibilidade (0 a 100)
                  </div>

                  <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-top:16px; padding-top:14px; border-top:1px solid #E5E7EB;">
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#10B981;">{qtd_ok}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Encontradas</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#8B5CF6;">{qtd_falta}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Ausentes</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#2563EB;">{qtd_melhorias}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Melhorias</div>
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.progress(r.nota_compatibilidade / 100)
            st.download_button(
                "↓ Baixar Relatório (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
            )

    # Card Direito: Avaliação Geral + Pílulas Mint Green (#10B981) e Violet (#8B5CF6)
    with col_parecer:
        with st.container(border=True):
            tags_ok = "".join(
                f'<span class="ds-tag ds-tag-mint">✓ {html.escape(k)}</span>'
                for k in r.palavras_chave_encontradas
            ) or '<span style="font-size:0.82rem; color:#6B7280;">Nenhuma palavra-chave identificada.</span>'

            tags_falta = "".join(
                f'<span class="ds-tag ds-tag-violet">+ {html.escape(k)}</span>'
                for k in r.palavras_chave_ausentes
            ) or '<span style="font-size:0.82rem; color:#6B7280;">Nenhuma palavra-chave ausente.</span>'

            st.markdown(
                f"""
                <div>
                  <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
                    <span style="font-size:0.95rem; font-weight:700; color:#111827;">Avaliação Geral & Palavras-Chave</span>
                    <span class="ds-tag ds-tag-mint" style="margin:0;">Match {r.nota_compatibilidade}%</span>
                  </div>
                  <p style="font-size:0.88rem; color:#374151; line-height:1.55; margin-bottom:14px;">
                    {html.escape(r.resumo)}
                  </p>

                  <div style="padding-top:12px; border-top:1px solid #E5E7EB; margin-bottom:10px;">
                    <div style="font-size:0.78rem; font-weight:700; color:#374151; margin-bottom:6px;">
                      Palavras-chave encontradas no currículo
                    </div>
                    <div>{tags_ok}</div>
                  </div>

                  <div style="padding-top:10px; border-top:1px solid #E5E7EB;">
                    <div style="font-size:0.78rem; font-weight:700; color:#374151; margin-bottom:6px;">
                      Palavras-chave da vaga ausentes no currículo
                    </div>
                    <div>{tags_falta}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Linha 2: Pontos Fortes e Lacunas
    col_fortes, col_lacunas = st.columns(2, gap="medium")
    with col_fortes:
        with st.container(border=True):
            st.markdown(
                '<div style="font-size:0.92rem; font-weight:700; color:#111827; margin-bottom:8px;">Pontos Fortes Identificados</div>',
                unsafe_allow_html=True,
            )
            for item in r.pontos_fortes:
                st.markdown(f"- {item}")

    with col_lacunas:
        with st.container(border=True):
            st.markdown(
                '<div style="font-size:0.92rem; font-weight:700; color:#111827; margin-bottom:8px;">Lacunas em Relação à Vaga</div>',
                unsafe_allow_html=True,
            )
            if r.lacunas:
                for item in r.lacunas:
                    st.markdown(f"- {item}")
            else:
                st.caption("Nenhuma lacuna crítica apontada.")

    # Linha 3: Sugestões de Reescrita (Antes × Depois)
    st.markdown(
        """
        <div style="margin: 14px 0 8px 0;">
          <h3 style="font-size:1.05rem; font-weight:800; color:#111827; margin:0;">
            Sugestões de Reescrita (Antes × Depois)
          </h3>
          <p style="font-size:0.8rem; color:#6B7280; margin:2px 0 0 0;">
            Reescritas baseadas exclusivamente nos fatos do seu currículo. Substitua marcadores entre colchetes pelos seus números reais.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for n, m in enumerate(r.melhorias, 1):
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px;">
                  <span style="font-size:0.88rem; font-weight:700; color:#111827;">Melhoria {n}</span>
                  <span class="ds-tag ds-tag-sky" style="margin:0;">Otimização ATS</span>
                </div>
                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px;">
                  <div class="ds-box-original">
                    <div style="font-size:0.74rem; font-weight:700; color:#6B7280; text-transform:uppercase; margin-bottom:4px;">
                      Trecho original
                    </div>
                    <div style="font-size:0.85rem; color:#374151; line-height:1.5;">
                      {html.escape(m.trecho_original)}
                    </div>
                  </div>
                  <div class="ds-box-sugestao">
                    <div style="font-size:0.74rem; font-weight:700; color:#2563EB; text-transform:uppercase; margin-bottom:4px;">
                      Sugestão otimizada
                    </div>
                    <div style="font-size:0.85rem; color:#111827; font-weight:500; line-height:1.5;">
                      {html.escape(m.sugestao)}
                    </div>
                  </div>
                </div>
                <div style="font-size:0.79rem; color:#6B7280; margin-top:10px;">
                  <strong>Por que melhorar:</strong> {html.escape(m.motivo)}
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Linha 4: Resumo Profissional Sugerido
    with st.container(border=True):
        st.markdown(
            """
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">Resumo Profissional Sugerido</span>
              <span class="ds-tag ds-tag-mint" style="margin:0;">Pronto para copiar</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.code(r.resumo_profissional_sugerido, language=None)
        st.caption(
            "Revise tudo antes de usar: a IA pode cometer erros e só você sabe o que é verdade no seu histórico profissional."
        )
