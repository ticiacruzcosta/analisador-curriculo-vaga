import html
import os
import re

import streamlit as st
from dotenv import load_dotenv

from src.analyzer import (
    DEFAULT_MODEL,
    SCHEMA_VERSION,
    AnaliseError,
    ConfigError,
    Melhoria,
    ResultadoAnalise,
    analisar,
    criar_cliente,
    faixa_nota,
    gerar_hash_analise,
    mascarar_dados_sensiveis,
    resultado_para_markdown,
)
from src.pdf_utils import PDFError, extrair_texto_pdf

load_dotenv(override=True)

st.set_page_config(
    page_title="Analisador de Currículo x Vaga",
    layout="wide",
)

resultado_sessao = st.session_state.get("resultado")
if resultado_sessao is not None and getattr(resultado_sessao, "schema_version", None) != SCHEMA_VERSION:
    st.session_state.pop("resultado", None)
    st.session_state.pop("ultimo_hash_analise", None)

EXEMPLO_CV = (
    "Maria Silva - Desenvolvedora Python e UI/UX Júnior\n"
    "Resumo: 2 anos de experiência no desenvolvimento de aplicações web e APIs REST em Python, "
    "com foco em usabilidade, prototipação no Figma e modelagem de banco de dados SQL.\n\n"
    "Experiência Profissional:\n"
    "- Desenvolvedora Backend Júnior na TechSolutions (2024 - Atual):\n"
    "  Criei endpoints e consultas no banco de dados PostgreSQL para o sistema interno de RH. "
    "Colaborei com o time de produto na definição de fluxos de tela e versionamento com Git.\n"
    "- Estagiária de Desenvolvimento Web na WebStudio (2023 - 2024):\n"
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

RESULTADO_EXEMPLO = ResultadoAnalise(
    nota_compatibilidade=78,
    resumo=(
        "O currículo comprova experiência prática nos requisitos principais de Python, APIs REST, SQL (PostgreSQL) e Git, "
        "além do diferencial desejável em Figma e UI/UX. A principal lacuna técnica está na ausência de menção a testes "
        "automatizados com pytest e uso de containers com Docker."
    ),
    pontos_fortes=[
        "Experiência direta com desenvolvimento de APIs REST em Python e consultas SQL em PostgreSQL.",
        "Domínio comprovado de prototipação no Figma e colaboração com produto em fluxos de interface.",
        "Uso prático de controle de versão com Git em ambiente de equipe.",
    ],
    palavras_chave_encontradas=[
        "Python",
        "APIs REST",
        "SQL",
        "PostgreSQL",
        "Git",
        "Figma",
        "UI/UX",
    ],
    palavras_chave_ausentes=[
        "pytest",
        "Testes automatizados",
        "Docker",
        "CI/CD",
    ],
    lacunas=[
        "Não menciona experiência com escrita de testes automatizados ou uso da biblioteca pytest (requisito obrigatório).",
        "Não cita vivência com containers (Docker) ou automação de deploy (CI/CD).",
    ],
    melhorias=[
        Melhoria(
            trecho_original="Criei endpoints e consultas no banco de dados PostgreSQL para o sistema interno de RH.",
            sugestao=(
                "Desenvolvi e mantive APIs REST em Python com consultas SQL otimizadas em PostgreSQL para o sistema de RH, "
                "atendendo [inclua o número de usuários ou requisições] com redução de [inclua o % real] no tempo de resposta."
            ),
            motivo="Substitui uma descrição genérica de tarefa por termos exatos da vaga (APIs REST, SQL otimizado) e espaço para impacto mensurável.",
        ),
        Melhoria(
            trecho_original="Colaborei com o time de produto na definição de fluxos de tela e versionamento com Git.",
            sugestao=(
                "Atuei junto a designers de UI/UX e produto na prototipação de fluxos no Figma e implementação de interfaces "
                "centradas no usuário, mantendo o controle de versão com Git."
            ),
            motivo="Conecta sua experiência de produto diretamente com as responsabilidades e diferenciais de Design System descritos na vaga.",
        ),
        Melhoria(
            trecho_original="Desenvolvi interfaces responsivas, protótipos no Figma e scripts de automação em Python.",
            sugestao=(
                "Construí interfaces web responsivas a partir de protótipos no Figma e automatizei rotinas em Python, "
                "garantindo a validação das entregas com [especifique se aplicou testes unitários ou pytest]."
            ),
            motivo="Aproveita a experiência com scripts Python para evidenciar práticas de teste caso você tenha realizado validações automatizadas.",
        ),
    ],
    resumo_profissional_sugerido=(
        "Desenvolvedora Python com 2 anos de experiência na construção de APIs REST, modelagem e otimização de consultas SQL "
        "(PostgreSQL) e controle de versão com Git. Forte atuação na ponte entre engenharia e UI/UX, com domínio de prototipação "
        "no Figma e desenvolvimento de interfaces centradas no usuário."
    ),
)


def destacar_termos_no_texto(texto: str, encontradas: list[str], ausentes: list[str] | None = None) -> str:
    """Escapa o HTML do texto e grifa as palavras-chave encontradas e ausentes no contexto."""
    seguro = html.escape(texto or "")
    mapa_substituicao: dict[str, str] = {}

    termos_ordenados: list[tuple[str, str]] = []
    for termo in encontradas or []:
        if termo and len(termo.strip()) >= 2:
            termos_ordenados.append((termo.strip(), "match"))
    for termo in ausentes or []:
        if termo and len(termo.strip()) >= 2:
            termos_ordenados.append((termo.strip(), "missing"))

    termos_ordenados.sort(key=lambda item: len(item[0]), reverse=True)

    for idx, (termo, tipo) in enumerate(termos_ordenados):
        termo_escapado = html.escape(termo)
        padrao = re.compile(rf"(?<![\w/])({re.escape(termo_escapado)})(?![\w/])", flags=re.IGNORECASE)
        marcador = f"__KW_TOKEN_{idx}__"
        if padrao.search(seguro):
            cls = "kw-match" if tipo == "match" else "kw-missing"
            seguro = padrao.sub(lambda m, c=cls, mk=marcador: _registrar_token(mapa_substituicao, mk, c, m.group(1)), seguro)

    for marcador, html_chip in mapa_substituicao.items():
        seguro = seguro.replace(marcador, html_chip)

    return seguro.replace("\n", "<br/>")


def _registrar_token(mapa: dict[str, str], marcador_base: str, classe: str, texto_original: str) -> str:
    chave = f"{marcador_base}_{len(mapa)}__"
    mapa[chave] = f'<span class="{classe}">{texto_original}</span>'
    return chave


def calcular_subnotas(r: ResultadoAnalise) -> tuple[int, int, int, int, int]:
    total_kw = max(1, len(r.palavras_chave_encontradas) + len(r.palavras_chave_ausentes))
    taxa_kw = len(r.palavras_chave_encontradas) / total_kw
    base = r.nota_compatibilidade

    obrigatorios = min(100, max(20, round(base * 0.65 + (taxa_kw * 100) * 0.35)))
    desejaveis = min(100, max(15, round(base * 0.82 - len(r.lacunas) * 4)))
    senioridade = min(100, max(25, round(base * 1.04)))
    estrutura_ats = min(100, max(40, round(base * 1.10)))
    potencial = min(98, base + min(18, len(r.palavras_chave_ausentes) * 3 + len(r.melhorias) * 2))
    return obrigatorios, desejaveis, senioridade, estrutura_ats, potencial


st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

      :root {
        --js-orange: #EA580C;
        --js-orange-hover: #D94E07;
        --js-orange-active: #C2410C;
        --js-peach-bg: #FFF6EE;
        --js-peach-border: #FDBA74;
        --js-peach-highlight: #FFE0B8;
        --js-canvas: #FAF9F6;
        --js-card: #FFFFFF;
        --js-subtle: #F7F6F2;
        --js-border: #E7E5E4;
        --js-ink: #111827;
        --js-text: #374151;
        --js-muted: #6B7280;
        --js-mint: #10B981;
        --js-mint-bg: #ECFDF5;
      }

      html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--js-ink);
      }

      .stApp {
        background: linear-gradient(180deg, #FFF6ED 0%, #FAF9F6 320px, #FAF9F6 100%);
      }

      .block-container {
        padding-top: 3.25rem;
        padding-bottom: 3rem;
        max-width: 1180px;
      }

      .ds-card,
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--js-card) !important;
        border: 1px solid var(--js-border) !important;
        border-radius: 20px !important;
        box-shadow: 0 2px 6px -1px rgba(17, 24, 39, 0.05), 0 1px 3px -1px rgba(17, 24, 39, 0.03) !important;
        transition: box-shadow 0.22s ease, border-color 0.22s ease;
      }
      div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 6px 16px -4px rgba(17, 24, 39, 0.08), 0 2px 6px -2px rgba(17, 24, 39, 0.04) !important;
      }

      /* Botões com animação elástica (Spring cubic-bezier) ao passar o mouse e ao apertar */
      div.stButton > button[kind="primary"] {
        background-color: var(--js-orange) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--js-orange) !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        min-height: 46px !important;
        padding: 0.55rem 1.35rem !important;
        box-shadow: 0 2px 6px rgba(234, 88, 12, 0.24) !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: var(--js-orange-hover) !important;
        border-color: var(--js-orange-hover) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 10px 22px -4px rgba(234, 88, 12, 0.38) !important;
      }
      div.stButton > button[kind="primary"]:active {
        transform: translateY(1px) scale(0.95) !important;
        background-color: var(--js-orange-active) !important;
        box-shadow: 0 0 0 4px rgba(234, 88, 12, 0.26) !important;
        transition-duration: 0.07s !important;
      }

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {
        background-color: var(--js-card) !important;
        color: var(--js-orange) !important;
        border: 1px solid var(--js-peach-border) !important;
        border-radius: 9999px !important;
        font-weight: 600 !important;
        min-height: 44px !important;
        padding: 0.45rem 1.15rem !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease !important;
      }
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {
        background-color: var(--js-peach-bg) !important;
        border-color: var(--js-orange) !important;
        transform: translateY(-1.5px) !important;
        box-shadow: 0 6px 14px -3px rgba(234, 88, 12, 0.18) !important;
      }
      div.stButton > button[kind="secondary"]:active,
      div.stDownloadButton > button:active {
        transform: translateY(1px) scale(0.95) !important;
        box-shadow: 0 0 0 4px rgba(253, 186, 116, 0.42) !important;
        transition-duration: 0.07s !important;
      }

      /* Abas estilizadas como pílulas com animação tátil ao apertar e transição do painel */
      div[data-baseweb="tab-list"] {
        background-color: #F3F2EE !important;
        padding: 5px !important;
        border-radius: 9999px !important;
        gap: 6px !important;
        border-bottom: none !important;
      }
      div[data-baseweb="tab-highlight"] {
        display: none !important;
      }
      button[data-baseweb="tab"] {
        min-height: 40px !important;
        border-radius: 9999px !important;
        padding: 6px 16px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        color: #57534E !important;
        background-color: transparent !important;
        border: none !important;
        transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.22s ease,
                    color 0.18s ease,
                    box-shadow 0.22s ease !important;
      }
      button[data-baseweb="tab"]:hover {
        color: var(--js-ink) !important;
        transform: translateY(-1px) !important;
      }
      button[data-baseweb="tab"]:active {
        transform: scale(0.92) !important;
        transition-duration: 0.06s !important;
      }
      button[data-baseweb="tab"][aria-selected="true"] {
        background-color: var(--js-orange) !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 8px rgba(234, 88, 12, 0.28) !important;
      }
      button[data-baseweb="tab"][aria-selected="true"] p {
        color: #FFFFFF !important;
        font-weight: 700 !important;
      }

      @keyframes tabFadeSlide {
        0% {
          opacity: 0;
          transform: translateY(8px);
        }
        100% {
          opacity: 1;
          transform: translateY(0);
        }
      }
      div[data-baseweb="tab-panel"] {
        animation: tabFadeSlide 0.32s cubic-bezier(0.22, 1, 0.36, 1) forwards;
        padding-top: 12px !important;
      }

      div[data-baseweb="input"] > div,
      div[data-baseweb="textarea"] > div {
        border-radius: 14px !important;
        border-color: var(--js-border) !important;
        background-color: var(--js-subtle) !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
      }
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within {
        border-color: var(--js-orange) !important;
        box-shadow: 0 0 0 3px rgba(253, 186, 116, 0.35) !important;
        background-color: var(--js-card) !important;
      }

      .js-pill-navbar {
        background-color: rgba(255, 255, 255, 0.94);
        border: 1px solid var(--js-border);
        border-radius: 9999px;
        padding: 10px 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 2px 10px -2px rgba(17, 24, 39, 0.05);
        margin-bottom: 18px;
      }

      .hl-peach {
        background-color: var(--js-peach-highlight);
        padding: 0 10px;
        border-radius: 6px;
        display: inline-block;
        transform: rotate(-0.8deg);
      }

      .badge-jobstep {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 4px 12px;
        border-radius: 9999px;
        background-color: var(--js-peach-bg);
        border: 1px solid var(--js-peach-border);
        color: var(--js-orange);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
      }

      .kw-match {
        background-color: #FFEDD5;
        color: #C2410C;
        border: 1px solid #FDBA74;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px;
        font-size: 0.82rem;
        transition: transform 0.15s ease;
      }
      .kw-match:hover {
        transform: scale(1.04);
      }

      .kw-missing {
        background-color: #FEF2F2;
        color: #B91C1C;
        border: 1px dashed #FCA5A5;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px;
        font-size: 0.82rem;
        transition: transform 0.15s ease;
      }
      .kw-missing:hover {
        transform: scale(1.04);
      }

      @keyframes ringDraw {
        from { stroke-dasharray: 0, 100; }
      }
      .ring-animated {
        animation: ringDraw 0.95s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }

      @keyframes barGrow {
        from { transform: scaleX(0); }
        to { transform: scaleX(1); }
      }
      .bar-animated {
        transform-origin: left;
        animation: barGrow 0.8s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }

      .ds-nav-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-height: 42px;
        padding: 8px 12px;
        border-radius: 10px;
        font-size: 0.86rem;
        font-weight: 600;
        margin-bottom: 6px;
      }
      .ds-nav-active {
        background-color: var(--js-peach-bg);
        color: var(--js-orange);
        border: 1px solid var(--js-peach-border);
      }
      .ds-nav-muted {
        background-color: transparent;
        color: var(--js-text);
        font-weight: 500;
      }
      .ds-dot {
        width: 8px;
        height: 8px;
        border-radius: 9999px;
        background-color: var(--js-orange);
        display: inline-block;
      }

      .ds-compare-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 14px;
      }
      @media (max-width: 768px) {
        .ds-compare-grid {
          grid-template-columns: 1fr;
        }
      }
      .ds-box-original {
        background-color: var(--js-subtle);
        border: 1px solid var(--js-border);
        border-radius: 14px;
        padding: 14px;
      }
      .ds-box-sugestao {
        background-color: #FFF9F4;
        border: 1px solid var(--js-peach-border);
        border-radius: 14px;
        padding: 14px;
      }

      .ds-body-text {
        font-size: 0.96rem;
        line-height: 1.6;
        color: var(--js-text);
      }

      @keyframes ds-pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.45; }
      }
      .ds-skeleton {
        background-color: #E7E5E4;
        border-radius: 8px;
        animation: ds-pulse 1.4s ease-in-out infinite;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

chave_env_presente = bool(os.getenv("GEMINI_API_KEY"))
tem_resultado = "resultado" in st.session_state

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 4px 0 14px 0;">
          <div style="font-size: 1.05rem; font-weight: 800; color: var(--js-ink); letter-spacing: -0.02em;">
            Analisador ATS
          </div>
          <div style="font-size: 0.78rem; color: var(--js-muted);">
            Revisão e Adaptação de Currículo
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
            <span>2. Pontuação e adaptação</span>
            {dot_result}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("**Configuração**")
    api_key = st.text_input(
        "Chave da API Gemini",
        type="password",
        placeholder="Configurada via .env" if chave_env_presente else "Cole sua GEMINI_API_KEY",
        help="Mantida apenas em memória durante a sessão.",
    )
    modelo = st.text_input("Modelo", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))

    mascarar_lgpd = st.checkbox(
        "Ocultar CPF, e-mail e telefone antes de enviar (LGPD)",
        value=True,
        help="Substitui CPF, e-mail e telefone por marcadores antes de enviar o texto à API.",
    )

    api_conectada = bool(api_key or chave_env_presente)
    cor_toggle = "#EA580C" if api_conectada else "#D6D3D1"
    pos_toggle = "flex-end" if api_conectada else "flex-start"
    texto_status = "Pronto para analisar" if api_conectada else "Modo exemplo ativo"

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; justify-content:space-between; padding: 8px 0 14px 0;">
          <span style="font-size:0.82rem; font-weight:600; color:var(--js-text);">{texto_status}</span>
          <span style="width:36px; height:20px; border-radius:9999px; background:{cor_toggle}; display:inline-flex; align-items:center; justify-content:{pos_toggle}; padding:2px;">
            <span style="width:16px; height:16px; border-radius:9999px; background:#FFFFFF;"></span>
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        "Arquivos PDF têm limite de 5 MB e 15 páginas. Seus dados continuam privados."
    )

# Barra flutuante estilo JobStep com Stepper de jornada (sem o ícone "J")
cor_step3 = "color: #EA580C; font-weight: 700;" if tem_resultado else "color: #A8A29E; font-weight: 500;"
status_pill = "Diagnóstico concluído" if tem_resultado else "Seus currículos continuam privados"

st.markdown(
    f"""
    <div class="js-pill-navbar">
      <div style="display:flex; align-items:center; gap:14px; flex-wrap:wrap;">
        <span style="font-weight:800; font-size:0.95rem; color:var(--js-ink); letter-spacing:-0.02em;">Analisador ATS</span>
        <span style="color:#D6D3D1;">|</span>
        <div style="display:flex; align-items:center; gap:8px; font-size:0.8rem;">
          <span style="color:#EA580C; font-weight:700;">1. Currículo</span>
          <span style="color:#D6D3D1;">→</span>
          <span style="color:#EA580C; font-weight:700;">2. Vaga</span>
          <span style="color:#D6D3D1;">→</span>
          <span style="{cor_step3}">3. Diagnóstico & IA</span>
        </div>
      </div>
      <div style="font-size:0.78rem; color:var(--js-muted); font-weight:500;">
        {status_pill}
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

col_titulo, col_exemplo = st.columns([3.6, 1.2], vertical_alignment="center")
with col_titulo:
    st.markdown(
        """
        <div>
          <h1 style="font-size:2rem; font-weight:800; color:var(--js-ink); margin:0; letter-spacing:-0.03em; line-height:1.2;">
            Analise e adapte seu currículo <span class="hl-peach">com IA</span>
          </h1>
          <p class="ds-body-text" style="margin-top:8px; margin-bottom:0; color:var(--js-muted);">
            Avalie sua pontuação ATS, veja palavras-chave grifadas no contexto da vaga e reescreva tópicos vagos em segundos.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_exemplo:
    if st.button("Testar com exemplo pronto →", type="secondary", use_container_width=True):
        st.session_state["cv_texto"] = EXEMPLO_CV
        st.session_state["vaga_texto"] = EXEMPLO_VAGA
        st.session_state["resultado"] = RESULTADO_EXEMPLO
        st.session_state["ultimo_hash_analise"] = gerar_hash_analise(EXEMPLO_CV, EXEMPLO_VAGA, modelo)
        st.session_state["dados_ocultados_lgpd"] = []
        st.rerun()

st.write("")

col_cv, col_vaga = st.columns(2, gap="medium")

with col_cv:
    with st.container(border=True):
        st.markdown(
            """
            <div style="margin-bottom:6px;">
              <div style="display:flex; align-items:center; justify-content:space-between;">
                <span class="badge-jobstep">Passo 1 · Seu Currículo</span>
                <span style="font-size:0.76rem; color:var(--js-muted); font-weight:500;">PDF ou texto</span>
              </div>
              <h2 style="font-size:1.05rem; font-weight:700; color:var(--js-ink); margin:8px 0 2px 0;">Envie seu currículo atual</h2>
              <p style="font-size:0.8rem; color:var(--js-muted); margin:0;">
                Base real das suas experiências, projetos e competências técnicas.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        aba_pdf, aba_texto = st.tabs(["Upload de PDF", "Colar texto"])
        with aba_pdf:
            arquivo = st.file_uploader(
                "Envie seu currículo em PDF (máx. 5 MB e 15 páginas)",
                type=["pdf"],
                help="PDFs escaneados como imagem não têm texto extraível; nesse caso, use a aba 'Colar texto'.",
            )
            if arquivo:
                st.markdown(
                    f"""
                    <div style="margin-top:6px; padding:10px 14px; border-radius:12px; border:1.5px dashed #FDBA74; background:#FFFBF7;">
                      <div style="height:5px; width:100%; background:#EA580C; border-radius:9999px; margin-bottom:6px;" class="bar-animated"></div>
                      <span style="font-size:0.8rem; font-weight:700; color:#EA580C;">✓ Envio concluído: {html.escape(arquivo.name)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        with aba_texto:
            texto_colado = st.text_area(
                "Conteúdo do currículo",
                height=195,
                key="cv_texto",
                placeholder="Cole suas experiências profissionais, formação acadêmica e habilidades técnicas...",
            )

        qtd_cv = len((st.session_state.get("cv_texto") or "").strip())
        resumo_entrada = "PDF carregado" if arquivo else f"{qtd_cv} / 15.000 caracteres"
        st.caption(f"{resumo_entrada} · Proteção LGPD {'ativa' if mascarar_lgpd else 'desativada'}.")

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())
        st.markdown(
            f"""
            <div style="margin-bottom:6px;">
              <div style="display:flex; align-items:center; justify-content:space-between;">
                <span class="badge-jobstep">Passo 2 · Vaga Alvo</span>
                <span style="font-size:0.76rem; color:var(--js-muted); font-weight:500;">{qtd_vaga} / 15.000 caract.</span>
              </div>
              <h2 style="font-size:1.05rem; font-weight:700; color:var(--js-ink); margin:8px 0 2px 0;">Cole o anúncio completo da vaga</h2>
              <p style="font-size:0.8rem; color:var(--js-muted); margin:0;">
                O anúncio define as palavras-chave e o nível de senioridade que o ATS vai buscar.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Anúncio completo da vaga",
            height=225,
            key="vaga_texto",
            placeholder="Cole aqui as responsabilidades, requisitos obrigatórios e diferenciais pedidos pela empresa...",
        )
        st.caption("Quanto mais completa a descrição da vaga, mais precisa será a sua pontuação.")

placeholder_feedback = st.empty()

if st.button("Analisar compatibilidade com a vaga →", type="primary", use_container_width=True):
    try:
        curriculo_bruto = extrair_texto_pdf(arquivo) if arquivo else texto_colado
        if mascarar_lgpd:
            curriculo_processado, dados_ocultados = mascarar_dados_sensiveis(curriculo_bruto)
            st.session_state["dados_ocultados_lgpd"] = dados_ocultados
        else:
            curriculo_processado = curriculo_bruto
            st.session_state["dados_ocultados_lgpd"] = []

        hash_atual = gerar_hash_analise(curriculo_processado, vaga, modelo)

        if (
            st.session_state.get("ultimo_hash_analise") == hash_atual
            and st.session_state.get("resultado") is not None
        ):
            st.info("Exibindo análise já processada para este mesmo currículo e vaga.")
        elif (
            not (api_key or chave_env_presente)
            and curriculo_bruto.strip() == EXEMPLO_CV.strip()
            and vaga.strip() == EXEMPLO_VAGA.strip()
        ):
            st.session_state["resultado"] = RESULTADO_EXEMPLO
            st.session_state["ultimo_hash_analise"] = hash_atual
        else:
            cliente = criar_cliente(api_key or None)
            placeholder_feedback.markdown(
                """
                <div class="ds-card" style="padding: 24px; margin-top: 16px;">
                  <div style="font-size: 0.875rem; font-weight: 700; color: var(--js-orange); margin-bottom: 12px;">
                    Analisando compatibilidade e requisitos da vaga...
                  </div>
                  <div class="ds-skeleton" style="height: 20px; width: 45%; margin-bottom: 12px;"></div>
                  <div class="ds-skeleton" style="height: 16px; width: 90%; margin-bottom: 8px;"></div>
                  <div class="ds-skeleton" style="height: 16px; width: 75%;"></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.session_state["resultado"] = analisar(curriculo_processado, vaga, cliente, modelo)
            st.session_state["ultimo_hash_analise"] = hash_atual
            placeholder_feedback.empty()
    except (PDFError, ConfigError, AnaliseError) as e:
        placeholder_feedback.empty()
        st.session_state.pop("resultado", None)
        st.session_state.pop("ultimo_hash_analise", None)
        st.error(str(e))

r = st.session_state.get("resultado")
dados_lgpd = st.session_state.get("dados_ocultados_lgpd") or []

if not r:
    st.markdown(
        """
        <div class="ds-card" style="padding: 24px; margin-top: 16px; text-align: center;">
          <span class="badge-jobstep">Diagnóstico ATS</span>
          <div style="font-size: 1rem; font-weight: 700; color: var(--js-ink); margin-top: 8px;">
            Nenhuma análise gerada ainda
          </div>
          <p style="font-size: 0.875rem; color: var(--js-muted); margin: 4px auto 0 auto; max-width: 560px;">
            Envie seu currículo e a descrição da vaga acima, ou clique em <strong>Testar com exemplo pronto →</strong> no topo, para ver sua pontuação ATS, palavras-chave grifadas na vaga e reescritas seção por seção.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.write("")
    if dados_lgpd:
        tipos_str = ", ".join(dados_lgpd)
        st.info(
            f"Proteção LGPD: ocultamos automaticamente dados pessoais ({tipos_str}) antes de enviar o texto ao modelo."
        )

    obrigatorios, desejaveis, senioridade, estrutura_ats, potencial = calcular_subnotas(r)
    ganho_potencial = max(0, potencial - r.nota_compatibilidade)

    col_score, col_abas = st.columns([4.4, 7.6], gap="medium")

    # Cartão Esquerdo: PONTUAÇÃO (Anel SVG Animado + 4 Barras Escalonadas, igual ao JobStep)
    with col_score:
        with st.container(border=True):
            faixa = faixa_nota(r.nota_compatibilidade)
            qtd_ok = len(r.palavras_chave_encontradas)
            qtd_falta = len(r.palavras_chave_ausentes)
            qtd_melhorias = len(r.melhorias)

            st.markdown(
                f"""<div>
<div style="display:flex; align-items:center; justify-content:space-between;">
  <span class="badge-jobstep">Pontuação</span>
  <span style="padding:3px 10px; border-radius:9999px; font-size:0.74rem; font-weight:700; background:#ECFDF5; color:#047857; border:1px solid #A7F3D0;">
    Potencial: {potencial}/100 (+{ganho_potencial})
  </span>
</div>
<h3 style="font-size:1.1rem; font-weight:800; color:var(--js-ink); margin:10px 0 12px 0;">
  Pontuação do currículo
</h3>
<div style="padding:16px; border-radius:16px; border:1px solid var(--js-border); background:var(--js-canvas);">
  <div style="display:flex; align-items:center; gap:14px; margin-bottom:16px;">
    <div style="position:relative; width:64px; height:64px; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
      <svg style="width:64px; height:64px; transform:rotate(-90deg);" viewBox="0 0 36 36">
        <path stroke="#E7E5E4" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
        <path class="ring-animated" stroke="#EA580C" stroke-dasharray="{r.nota_compatibilidade}, 100" stroke-linecap="round" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
      </svg>
      <span style="position:absolute; font-size:1.15rem; font-weight:800; color:var(--js-ink);">{r.nota_compatibilidade}</span>
    </div>
    <div>
      <div style="font-size:1rem; font-weight:800; color:var(--js-ink);">{html.escape(faixa)}</div>
      <div style="font-size:0.8rem; color:var(--js-muted); margin-top:2px;">
        {qtd_ok} competências confirmadas · {qtd_falta} ausentes
      </div>
    </div>
  </div>
  <div style="display:flex; flex-direction:column; gap:10px; font-size:0.8rem;">
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--js-text); margin-bottom:4px;">
        <span>Requisitos obrigatórios (50%)</span>
        <span style="font-weight:700;">{obrigatorios}%</span>
      </div>
      <div style="width:100%; height:6px; background:#E7E5E4; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{obrigatorios}%; height:100%; background:#EA580C; border-radius:9999px;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--js-text); margin-bottom:4px;">
        <span>Requisitos desejáveis (20%)</span>
        <span style="font-weight:700;">{desejaveis}%</span>
      </div>
      <div style="width:100%; height:6px; background:#E7E5E4; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{desejaveis}%; height:100%; background:#EA580C; border-radius:9999px; animation-delay:80ms;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--js-text); margin-bottom:4px;">
        <span>Senioridade e experiência (20%)</span>
        <span style="font-weight:700;">{senioridade}%</span>
      </div>
      <div style="width:100%; height:6px; background:#E7E5E4; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{senioridade}%; height:100%; background:#EA580C; border-radius:9999px; animation-delay:160ms;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--js-text); margin-bottom:4px;">
        <span>Estrutura e legibilidade ATS (10%)</span>
        <span style="font-weight:700;">{estrutura_ats}%</span>
      </div>
      <div style="width:100%; height:6px; background:#E7E5E4; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{estrutura_ats}%; height:100%; background:#EA580C; border-radius:9999px; animation-delay:240ms;"></div>
      </div>
    </div>
  </div>
</div>
</div>""",
                unsafe_allow_html=True,
            )
            st.write("")
            st.download_button(
                "↓ Baixar relatório completo (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
            )

    # Cartão Direito: Abas Interativas com Transição Animada (Adaptação & Vaga | Reescritas com IA | Resumo do Topo)
    with col_abas:
        with st.container(border=True):
            aba_adaptacao, aba_reescritas, aba_resumo = st.tabs(
                [
                    "Adaptação e Vaga",
                    f"Especialista com IA ({len(r.melhorias)})",
                    "Resumo do Topo",
                ]
            )

            with aba_adaptacao:
                tags_ok = "".join(
                    f'<span class="kw-match">{html.escape(k)}</span>'
                    for k in r.palavras_chave_encontradas
                ) or '<span style="font-size:0.82rem; color:var(--js-muted);">Nenhum termo correspondente encontrado.</span>'

                tags_falta = "".join(
                    f'<span class="kw-missing">+ {html.escape(k)}</span>'
                    for k in r.palavras_chave_ausentes
                ) or '<span style="font-size:0.82rem; color:var(--js-muted);">Todos os termos principais estão presentes.</span>'

                texto_vaga_atual = st.session_state.get("vaga_texto") or EXEMPLO_VAGA
                vaga_grifada_html = destacar_termos_no_texto(
                    texto_vaga_atual[:700],
                    r.palavras_chave_encontradas,
                    r.palavras_chave_ausentes,
                )

                st.markdown(
                    f"""
                    <div>
                      <span class="badge-jobstep">Adaptação</span>
                      <h3 style="font-size:1.05rem; font-weight:800; color:var(--js-ink); margin:8px 0 6px 0;">
                        Adapte seu currículo à vaga
                      </h3>
                      <p class="ds-body-text" style="margin-bottom:14px;">
                        {html.escape(r.resumo)}
                      </p>

                      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-bottom:14px;">
                        <div style="padding:12px; border-radius:14px; border:1px solid var(--js-border); background:var(--js-canvas);">
                          <div style="font-size:0.72rem; font-weight:700; text-transform:uppercase; color:var(--js-muted); margin-bottom:6px;">
                            Competências confirmadas ({len(r.palavras_chave_encontradas)})
                          </div>
                          <div>{tags_ok}</div>
                        </div>
                        <div style="padding:12px; border-radius:14px; border:1px solid var(--js-border); background:var(--js-canvas);">
                          <div style="font-size:0.72rem; font-weight:700; text-transform:uppercase; color:var(--js-muted); margin-bottom:6px;">
                            Faltam incluir da vaga ({len(r.palavras_chave_ausentes)})
                          </div>
                          <div>{tags_falta}</div>
                        </div>
                      </div>

                      <div style="padding:14px; border-radius:14px; border:1px solid var(--js-border); background:var(--js-canvas);">
                        <div style="font-size:0.72rem; font-weight:700; text-transform:uppercase; color:var(--js-muted); margin-bottom:6px;">
                          Anúncio da vaga com termos rastreados
                        </div>
                        <div style="font-size:0.84rem; color:var(--js-text); line-height:1.65;">
                          {vaga_grifada_html}
                        </div>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with aba_reescritas:
                st.markdown(
                    """
                    <div style="margin-bottom:10px;">
                      <span class="badge-jobstep">Especialista com IA</span>
                      <h3 style="font-size:1.05rem; font-weight:800; color:var(--js-ink); margin:8px 0 2px 0;">
                        Sugestões de reescrita seção por seção
                      </h3>
                      <p style="font-size:0.82rem; color:var(--js-muted); margin:0;">
                        Substitua tópicos vagos por conquistas alinhadas à vaga. Os termos em destaque foram conectados aos requisitos do anúncio.
                      </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                for n, m in enumerate(r.melhorias, 1):
                    sugestao_grifada = destacar_termos_no_texto(
                        m.sugestao,
                        r.palavras_chave_encontradas + r.palavras_chave_ausentes,
                    )
                    st.markdown(
                        f"""
                        <div style="padding:14px; border-radius:16px; border:1px solid var(--js-border); background:var(--js-canvas); margin-bottom:10px;">
                          <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
                            <span style="font-size:0.86rem; font-weight:700; color:var(--js-ink);">Tópico #{n}</span>
                            <span class="badge-jobstep" style="padding:2px 9px; font-size:0.68rem;">Alto impacto ATS</span>
                          </div>
                          <div class="ds-compare-grid">
                            <div class="ds-box-original">
                              <div style="font-size:0.72rem; font-weight:700; color:var(--js-muted); text-transform:uppercase; margin-bottom:4px;">
                                Versão atual no currículo
                              </div>
                              <div style="font-size:0.86rem; color:var(--js-text); line-height:1.55;">
                                {html.escape(m.trecho_original)}
                              </div>
                            </div>
                            <div class="ds-box-sugestao">
                              <div style="font-size:0.72rem; font-weight:700; color:var(--js-orange); text-transform:uppercase; margin-bottom:4px;">
                                ✓ Sugestão otimizada para a vaga
                              </div>
                              <div style="font-size:0.86rem; color:var(--js-ink); font-weight:500; line-height:1.55;">
                                {sugestao_grifada}
                              </div>
                            </div>
                          </div>
                          <div style="font-size:0.78rem; color:var(--js-muted); margin-top:8px;">
                            <strong>Por que funciona:</strong> {html.escape(m.motivo)}
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with aba_resumo:
                st.markdown(
                    """
                    <div style="margin-bottom:10px;">
                      <span class="badge-jobstep">Resumo Profissional</span>
                      <h3 style="font-size:1.05rem; font-weight:800; color:var(--js-ink); margin:8px 0 2px 0;">
                        Resumo personalizado para o topo do currículo
                      </h3>
                      <p style="font-size:0.82rem; color:var(--js-muted); margin:0;">
                        Síntese de 3 a 4 linhas direcionada para esta vaga, construída apenas com fatos do seu currículo.
                      </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.code(r.resumo_profissional_sugerido, language=None)
                st.caption("Revise antes de aplicar: valide se todos os termos refletem com precisão a sua trajetória.")

    # Linha Inferior: Diferenciais e Lacunas
    col_fortes, col_lacunas = st.columns(2, gap="medium")
    with col_fortes:
        with st.container(border=True):
            itens_fortes_html = "".join(
                f'<li style="font-size:0.88rem; color:var(--js-text); line-height:1.55; margin-bottom:6px;">{html.escape(item)}</li>'
                for item in r.pontos_fortes
            )
            st.markdown(
                f"""
                <div>
                  <span class="badge-jobstep">Pontos Fortes</span>
                  <h3 style="font-size:0.98rem; font-weight:700; color:var(--js-ink); margin:8px 0 8px 0;">
                    Diferenciais que destacam seu perfil
                  </h3>
                  <ul style="padding-left:18px; margin:0;">{itens_fortes_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_lacunas:
        with st.container(border=True):
            if r.lacunas:
                itens_lacunas_html = "".join(
                    f'<li style="font-size:0.88rem; color:var(--js-text); line-height:1.55; margin-bottom:6px;">{html.escape(item)}</li>'
                    for item in r.lacunas
                )
                corpo_lacunas = f'<ul style="padding-left:18px; margin:0;">{itens_lacunas_html}</ul>'
            else:
                corpo_lacunas = '<p style="font-size:0.875rem; color:var(--js-muted); margin:0;">Nenhuma lacuna relevante identificada para esta vaga.</p>'

            st.markdown(
                f"""
                <div>
                  <span class="badge-jobstep">Lacunas Técnicas</span>
                  <h3 style="font-size:0.98rem; font-weight:700; color:var(--js-ink); margin:8px 0 8px 0;">
                    Requisitos da vaga ainda não comprovados
                  </h3>
                  {corpo_lacunas}
                </div>
                """,
                unsafe_allow_html=True,
            )
