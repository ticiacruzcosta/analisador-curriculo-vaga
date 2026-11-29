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
    page_title="Analisador de Currículo × Vaga",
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

      /* Navegação da Sidebar */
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

      /* Pílulas e Tags */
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

      /* Círculo de Nota */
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
# SIDEBAR
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="padding: 4px 4px 12px 4px;">
          <div style="font-size: 1.05rem; font-weight: 800; color: #111827; letter-spacing: -0.02em;">
            Analisador ATS
          </div>
          <div style="font-size: 0.78rem; color: #6B7280;">
            Compatibilidade Currículo × Vaga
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
            <span>1. Currículo e vaga</span>
            {dot_entrada}
          </div>
          <div class="{nav_result_cls}">
            <span>2. Resultado e melhorias</span>
            {dot_result}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("**Conexão com a IA**")
    api_key = st.text_input(
        "Chave da API Gemini",
        type="password",
        placeholder="Configurada via .env" if chave_env_presente else "Cole sua GEMINI_API_KEY",
        help="Necessária apenas se você ainda não definiu GEMINI_API_KEY no arquivo .env.",
    )
    modelo = st.text_input("Modelo", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))

    api_conectada = bool(api_key or chave_env_presente)
    cor_toggle = "#2563EB" if api_conectada else "#D1D5DB"
    pos_toggle = "flex-end" if api_conectada else "flex-start"
    texto_status = "Pronto para analisar" if api_conectada else "Chave pendente"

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

    with st.expander("Especificações do Design System"):
        st.markdown(
            """
            <div style="font-size:0.76rem; color:#4B5563; line-height:1.6;">
              <div><strong style="color:#2563EB;">● Primary:</strong> Electric Blue <code>#2563EB</code></div>
              <div><strong style="color:#60A5FA;">● Secondary:</strong> Sky <code>#60A5FA</code></div>
              <div><strong style="color:#10B981;">● Success:</strong> Mint Green <code>#10B981</code></div>
              <div><strong style="color:#8B5CF6;">● Accent:</strong> Violet <code>#8B5CF6</code></div>
              <div><strong style="color:#111827;">● Neutral:</strong> Charcoal <code>#111827</code></div>
              <div style="margin-top:4px;"><strong>Tipografia:</strong> Inter · Grid 8pt · Raios 8/12/16px</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption(
        "Privacidade: evite enviar CPF, telefone ou endereço. Na camada gratuita, os textos são processados pela API do Google Gemini."
    )

# ---------------------------------------------------------------------------
# CABEÇALHO PRINCIPAL + BOTÃO "TESTAR COM EXEMPLO"
# ---------------------------------------------------------------------------
col_titulo, col_exemplo = st.columns([3.5, 1.2], vertical_alignment="center")
with col_titulo:
    st.markdown(
        """
        <div>
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
            <span class="ds-tag ds-tag-sky" style="margin:0;">Triagem ATS com IA</span>
            <span style="font-size:0.78rem; color:#6B7280; font-weight:500;">Análise objetiva e sem dados inventados</span>
          </div>
          <h1 style="font-size:1.65rem; font-weight:800; color:#111827; margin:0; letter-spacing:-0.025em;">
            Descubra se o seu currículo passa na triagem da vaga
          </h1>
          <p style="font-size:0.9rem; color:#6B7280; margin-top:4px; margin-bottom:0;">
            Identifique termos ausentes, lacunas técnicas e como reescrever suas experiências em segundos.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_exemplo:
    if st.button("Testar com exemplo", type="secondary", use_container_width=True):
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
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">1. Seu currículo</span>
              <span class="ds-tag ds-tag-sky" style="margin:0;">PDF ou texto</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        aba_pdf, aba_texto = st.tabs(["Upload de PDF", "Colar texto"])
        with aba_pdf:
            arquivo = st.file_uploader(
                "Envie seu currículo em PDF (texto selecionável)",
                type=["pdf"],
                help="PDFs escaneados como imagem não têm texto extraível; nesse caso, use a aba 'Colar texto'.",
            )
            if arquivo:
                st.markdown(
                    f'<span class="ds-tag ds-tag-mint">✓ {html.escape(arquivo.name)} pronto para análise</span>',
                    unsafe_allow_html=True,
                )
        with aba_texto:
            texto_colado = st.text_area(
                "Conteúdo do currículo",
                height=210,
                key="cv_texto",
                placeholder="Cole suas experiências profissionais, formação acadêmica e habilidades técnicas...",
            )

        qtd_cv = len((st.session_state.get("cv_texto") or "").strip())
        resumo_entrada = "PDF carregado" if arquivo else f"{qtd_cv} / 15.000 caracteres"
        st.caption(f"{resumo_entrada} · Omita dados pessoais sensíveis.")

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">2. Descrição da vaga</span>
              <span class="ds-tag ds-tag-sky" style="margin:0;">{qtd_vaga} / 15.000 caract.</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Anúncio completo da vaga",
            height=265,
            key="vaga_texto",
            placeholder="Cole aqui as responsabilidades, requisitos obrigatórios e diferenciais pedidos pela empresa...",
        )
        st.caption("Quanto mais completa a descrição da vaga, mais precisa será a sua nota.")

if st.button("Analisar currículo para esta vaga →", type="primary", use_container_width=True):
    try:
        curriculo = extrair_texto_pdf(arquivo) if arquivo else texto_colado
        cliente = criar_cliente(api_key or None)
        with st.spinner("Comparando seu currículo com os requisitos da vaga..."):
            st.session_state["resultado"] = analisar(curriculo, vaga, cliente, modelo)
    except (PDFError, ConfigError, AnaliseError) as e:
        st.session_state.pop("resultado", None)
        st.error(str(e))

# ---------------------------------------------------------------------------
# SEÇÃO 2: RESULTADO DA ANÁLISE
# ---------------------------------------------------------------------------
r = st.session_state.get("resultado")
if r:
    st.write("")
    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; margin: 8px 0 12px 0;">
          <div>
            <h2 style="font-size:1.25rem; font-weight:800; color:#111827; margin:0;">
              Resultado da análise
            </h2>
            <p style="font-size:0.82rem; color:#6B7280; margin:2px 0 0 0;">
              Composição da nota: 50% requisitos obrigatórios · 20% desejáveis · 20% senioridade · 10% leitura por ATS
            </p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_score, col_parecer = st.columns([4.5, 7.5], gap="medium")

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
                    Pontuação geral (0 a 100)
                  </div>

                  <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-top:16px; padding-top:14px; border-top:1px solid #E5E7EB;">
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#10B981;">{qtd_ok}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Presentes</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#8B5CF6;">{qtd_falta}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Faltantes</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:#2563EB;">{qtd_melhorias}</div>
                      <div style="font-size:0.74rem; color:#6B7280;">Ajustes</div>
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.progress(r.nota_compatibilidade / 100)
            st.download_button(
                "↓ Baixar análise em Markdown (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with col_parecer:
        with st.container(border=True):
            tags_ok = "".join(
                f'<span class="ds-tag ds-tag-mint">✓ {html.escape(k)}</span>'
                for k in r.palavras_chave_encontradas
            ) or '<span style="font-size:0.82rem; color:#6B7280;">Nenhum termo correspondente encontrado.</span>'

            tags_falta = "".join(
                f'<span class="ds-tag ds-tag-violet">+ {html.escape(k)}</span>'
                for k in r.palavras_chave_ausentes
            ) or '<span style="font-size:0.82rem; color:#6B7280;">Todos os termos principais estão presentes.</span>'

            st.markdown(
                f"""
                <div>
                  <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
                    <span style="font-size:0.95rem; font-weight:700; color:#111827;">Diagnóstico geral e palavras-chave</span>
                    <span class="ds-tag ds-tag-mint" style="margin:0;">{r.nota_compatibilidade}% de aderência</span>
                  </div>
                  <p style="font-size:0.88rem; color:#374151; line-height:1.55; margin-bottom:14px;">
                    {html.escape(r.resumo)}
                  </p>

                  <div style="padding-top:12px; border-top:1px solid #E5E7EB; margin-bottom:10px;">
                    <div style="font-size:0.78rem; font-weight:700; color:#374151; margin-bottom:6px;">
                      Termos da vaga já presentes no seu currículo
                    </div>
                    <div>{tags_ok}</div>
                  </div>

                  <div style="padding-top:10px; border-top:1px solid #E5E7EB;">
                    <div style="font-size:0.78rem; font-weight:700; color:#374151; margin-bottom:6px;">
                      Termos da vaga que faltam incluir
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
                '<div style="font-size:0.92rem; font-weight:700; color:#111827; margin-bottom:8px;">O que joga a seu favor</div>',
                unsafe_allow_html=True,
            )
            for item in r.pontos_fortes:
                st.markdown(f"- {item}")

    with col_lacunas:
        with st.container(border=True):
            st.markdown(
                '<div style="font-size:0.92rem; font-weight:700; color:#111827; margin-bottom:8px;">Pontos de atenção e lacunas</div>',
                unsafe_allow_html=True,
            )
            if r.lacunas:
                for item in r.lacunas:
                    st.markdown(f"- {item}")
            else:
                st.caption("Nenhuma lacuna relevante identificada para esta vaga.")

    # Linha 3: Sugestões de Reescrita (Antes × Depois)
    st.markdown(
        """
        <div style="margin: 14px 0 8px 0;">
          <h3 style="font-size:1.05rem; font-weight:800; color:#111827; margin:0;">
            Como melhorar seu currículo para esta vaga
          </h3>
          <p style="font-size:0.8rem; color:#6B7280; margin:2px 0 0 0;">
            Sugestões fiéis ao seu histórico — substitua os campos entre colchetes pelos seus números reais.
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
                  <span style="font-size:0.88rem; font-weight:700; color:#111827;">Sugestão {n}</span>
                  <span class="ds-tag ds-tag-sky" style="margin:0;">Alto impacto na triagem</span>
                </div>
                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px;">
                  <div class="ds-box-original">
                    <div style="font-size:0.74rem; font-weight:700; color:#6B7280; text-transform:uppercase; margin-bottom:4px;">
                      Como está hoje
                    </div>
                    <div style="font-size:0.85rem; color:#374151; line-height:1.5;">
                      {html.escape(m.trecho_original)}
                    </div>
                  </div>
                  <div class="ds-box-sugestao">
                    <div style="font-size:0.74rem; font-weight:700; color:#2563EB; text-transform:uppercase; margin-bottom:4px;">
                      Como reescrever
                    </div>
                    <div style="font-size:0.85rem; color:#111827; font-weight:500; line-height:1.5;">
                      {html.escape(m.sugestao)}
                    </div>
                  </div>
                </div>
                <div style="font-size:0.79rem; color:#6B7280; margin-top:10px;">
                  <strong>Por que funciona:</strong> {html.escape(m.motivo)}
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Linha 4: Resumo Profissional Sugerido
    with st.container(border=True):
        st.markdown(
            """
            <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
              <span style="font-size:0.95rem; font-weight:700; color:#111827;">Resumo profissional pronto para usar</span>
              <span class="ds-tag ds-tag-mint" style="margin:0;">Copie em 1 clique</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.code(r.resumo_profissional_sugerido, language=None)
        st.caption(
            "Revise antes de aplicar: valide se todos os termos refletem com precisão a sua trajetória."
        )
