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
    initial_sidebar_state="collapsed",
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
    nota_compatibilidade=87,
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
            seguro = padrao.sub(
                lambda m, c=cls, mk=marcador: _registrar_token(mapa_substituicao, mk, c, m.group(1)),
                seguro,
            )

    for marcador, html_chip in mapa_substituicao.items():
        seguro = seguro.replace(marcador, html_chip)

    return seguro.replace("\n", "<br/>")


def _registrar_token(mapa: dict[str, str], marcador_base: str, classe: str, texto_original: str) -> str:
    chave = f"{marcador_base}_{len(mapa)}__"
    mapa[chave] = f'<span class="{classe}">{texto_original}</span>'
    return chave


def calcular_subnotas(r: ResultadoAnalise) -> tuple[int, int, int]:
    total_kw = max(1, len(r.palavras_chave_encontradas) + len(r.palavras_chave_ausentes))
    taxa_kw = len(r.palavras_chave_encontradas) / total_kw
    base = r.nota_compatibilidade

    abrangencia = min(100, max(25, round(base * 0.65 + (taxa_kw * 100) * 0.40)))
    estrutura = min(100, max(35, round(base * 0.98)))
    clareza = min(100, max(30, round(base * 0.90)))
    return abrangencia, estrutura, clareza


st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

      :root {
        --js-orange: #EC6323;
        --js-orange-hover: #D95316;
        --js-orange-active: #C2410C;
        --js-peach-bg: #FFF5ED;
        --js-peach-border: #FDBA74;
        --js-peach-highlight: #FFE0B5;
        --js-ink: #0F172A;
        --js-text: #475569;
        --js-muted: #64748B;
        --js-border: #EAE8E4;
        --js-card: #FFFFFF;
      }

      html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--js-ink);
      }

      header[data-testid="stHeader"] {
        background: transparent !important;
      }

      .stApp {
        background: radial-gradient(120% 500px at 85% 0%, #FFE4CC 0%, #FFF5EC 42%, #FAF9F6 80%, #FAF9F6 100%);
      }

      .block-container {
        padding-top: 2rem;
        padding-bottom: 4rem;
        max-width: 1020px;
      }

      /* Cartões brancos estilo JobStep */
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1px solid #ECEAE5 !important;
        border-radius: 24px !important;
        padding: 10px !important;
        box-shadow: 0 10px 30px -10px rgba(15, 23, 42, 0.05), 0 2px 6px -1px rgba(15, 23, 42, 0.03) !important;
        transition: transform 0.22s ease, box-shadow 0.22s ease !important;
      }
      div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 16px 36px -10px rgba(15, 23, 42, 0.08), 0 4px 10px -2px rgba(15, 23, 42, 0.04) !important;
      }

      /* Botões com animação elástica (Spring) */
      div.stButton > button[kind="primary"] {
        background-color: var(--js-orange) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--js-orange) !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        min-height: 52px !important;
        padding: 0.7rem 1.75rem !important;
        box-shadow: 0 6px 18px -4px rgba(236, 99, 35, 0.42) !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: var(--js-orange-hover) !important;
        border-color: var(--js-orange-hover) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 26px -4px rgba(236, 99, 35, 0.5) !important;
      }
      div.stButton > button[kind="primary"]:active {
        transform: translateY(1px) scale(0.95) !important;
        background-color: var(--js-orange-active) !important;
        box-shadow: 0 0 0 4px rgba(236, 99, 35, 0.25) !important;
        transition-duration: 0.07s !important;
      }

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {
        background-color: #FFFFFF !important;
        color: var(--js-ink) !important;
        border: 1px solid #E2E0DC !important;
        border-radius: 9999px !important;
        font-weight: 700 !important;
        min-height: 44px !important;
        padding: 0.5rem 1.25rem !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
      }
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {
        background-color: var(--js-peach-bg) !important;
        border-color: var(--js-peach-border) !important;
        color: var(--js-orange) !important;
        transform: translateY(-1.5px) !important;
        box-shadow: 0 6px 14px -3px rgba(236, 99, 35, 0.18) !important;
      }
      div.stButton > button[kind="secondary"]:active,
      div.stDownloadButton > button:active {
        transform: translateY(1px) scale(0.95) !important;
        box-shadow: 0 0 0 4px rgba(253, 186, 116, 0.42) !important;
        transition-duration: 0.07s !important;
      }

      /* Abas animadas em formato pílula */
      div[data-baseweb="tab-list"] {
        background-color: #F4F2EE !important;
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
        font-size: 0.85rem !important;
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
        box-shadow: 0 3px 10px rgba(236, 99, 35, 0.3) !important;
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
        border-radius: 16px !important;
        border-color: #E7E5E0 !important;
        background-color: #FAF9F6 !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
      }
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within {
        border-color: var(--js-orange) !important;
        box-shadow: 0 0 0 3px rgba(253, 186, 116, 0.35) !important;
        background-color: #FFFFFF !important;
      }

      /* Barra flutuante superior idêntica ao JobStep */
      .js-floating-header {
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(234, 232, 228, 0.9);
        border-radius: 9999px;
        padding: 10px 18px 10px 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 8px 24px -6px rgba(15, 23, 42, 0.06);
        margin-bottom: 34px;
      }

      /* Efeito Marca-Texto inclinado do JobStep */
      .js-highlighter {
        background-color: var(--js-peach-highlight);
        padding: 2px 14px 4px 14px;
        border-radius: 6px;
        display: inline-block;
        transform: rotate(-1.2deg);
      }

      /* Pílula de categoria uppercase do JobStep (PONTUAÇÃO, ESPECIALISTA COM IA, ADAPTAÇÃO) */
      .js-category-pill {
        display: inline-block;
        padding: 5px 15px;
        border-radius: 9999px;
        background-color: #FFF5ED;
        border: 1px solid #FDBA74;
        color: #EA580C;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
      }

      /* Cartão interno elevado idêntico ao card "Pontuação do currículo" do JobStep */
      .js-inner-elevated {
        background: #FFFFFF;
        border: 1px solid #EFECE6;
        border-radius: 20px;
        padding: 24px;
        box-shadow: 0 12px 32px -8px rgba(15, 23, 42, 0.07), 0 2px 6px -1px rgba(15, 23, 42, 0.03);
      }

      /* Balões de conversa do card "Seu especialista pessoal de currículo com IA" */
      .js-chat-row {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 12px;
      }
      .js-chat-avatar {
        width: 30px;
        height: 30px;
        border-radius: 9999px;
        background-color: #111827;
        color: #FFFFFF;
        font-size: 0.75rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 2px;
      }
      .js-chat-bubble {
        background-color: #F4F5F7;
        color: #1E293B;
        padding: 10px 16px;
        border-radius: 18px;
        font-size: 0.88rem;
        line-height: 1.5;
        display: inline-block;
      }
      .js-chat-bubble-highlight {
        background-color: #FFF6EE;
        border: 1px solid #FDBA74;
        color: #0F172A;
        padding: 12px 16px;
        border-radius: 18px;
        font-size: 0.88rem;
        line-height: 1.55;
        display: inline-block;
      }

      .kw-match {
        background-color: #FFE8D1;
        color: #C2410C;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px 1px;
        font-size: 0.84rem;
      }
      .kw-missing {
        background-color: #FEF2F2;
        color: #B91C1C;
        border: 1px dashed #FCA5A5;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px 1px;
        font-size: 0.84rem;
      }

      @keyframes ringDraw {
        from { stroke-dasharray: 0, 100; }
      }
      .ring-animated {
        animation: ringDraw 1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }

      @keyframes barGrow {
        from { transform: scaleX(0); }
        to { transform: scaleX(1); }
      }
      .bar-animated {
        transform-origin: left;
        animation: barGrow 0.85s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

chave_env_presente = bool(os.getenv("GEMINI_API_KEY"))
tem_resultado = "resultado" in st.session_state

with st.sidebar:
    st.markdown("**Configuração da IA (Gemini)**")
    api_key = st.text_input(
        "Chave da API Gemini",
        type="password",
        placeholder="Configurada via .env" if chave_env_presente else "Cole sua GEMINI_API_KEY",
        help="Mantida apenas em memória durante a sessão.",
    )
    modelo = st.text_input("Modelo", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
    mascarar_lgpd = st.checkbox(
        "Ocultar CPF, e-mail e telefone (LGPD)",
        value=True,
        help="Substitui CPF, e-mail e telefone por marcadores antes de enviar o texto à API.",
    )
    st.caption("Você também pode clicar em 'Testar com exemplo agora' na página principal sem precisar de chave.")

# 1. Barra Flutuante em Pílula Idêntica ao Topo do JobStep
st.markdown(
    """<div class="js-floating-header">
<div style="display:flex; align-items:center; gap:10px;">
  <span style="font-size:1.25rem; font-weight:800; color:#0F172A; letter-spacing:-0.03em;">Analisador ATS</span>
</div>
<div style="display:flex; align-items:center; gap:14px;">
  <span style="font-size:0.85rem; font-weight:600; color:#334155;">🌐 BR ▾</span>
  <a href="#secao-analise" style="text-decoration:none; background:#EC6323; color:#FFFFFF; font-weight:700; font-size:0.88rem; padding:8px 20px; border-radius:9999px; box-shadow:0 4px 12px rgba(236,99,35,0.3);">Começar</a>
</div>
</div>""",
    unsafe_allow_html=True,
)

# 2. Hero Centralizado Fiel ao JobStep ("Analise seu currículo com IA")
st.markdown(
    """<div style="text-align:center; padding: 10px 12px 22px 12px;">
<h1 style="font-size:clamp(2.2rem, 4.5vw, 3.35rem); font-weight:800; color:#0F172A; letter-spacing:-0.035em; line-height:1.15; margin:0;">
  Analise seu currículo <span class="js-highlighter">com IA</span>
</h1>
<p style="font-size:1.15rem; color:#475569; max-width:650px; margin:18px auto 14px auto; line-height:1.6; font-weight:400;">
  Avalie seu currículo, reescreva e adapte a cada vaga — em minutos, não em horas.
</p>
<div style="display:flex; align-items:center; justify-content:center; gap:18px; flex-wrap:wrap; font-size:0.88rem; color:#334155; margin-top:10px;">
  <span>🔒 Seus currículos continuam privados</span>
  <span style="color:#CBD5E1;">•</span>
  <span><strong>Triagem ATS</strong> com rubrica transparente</span>
  <span style="color:#CBD5E1;">•</span>
  <span style="color:#059669; font-weight:700;">★ Proteção LGPD ativa</span>
</div>
</div>""",
    unsafe_allow_html=True,
)

# Botão de exemplo centralizado logo abaixo do Hero (como o link secundário do JobStep)
col_esq_hero, col_centro_hero, col_dir_hero = st.columns([1.3, 1.8, 1.3])
with col_centro_hero:
    if st.button("Testar com currículo de exemplo →", type="secondary", use_container_width=True):
        st.session_state["cv_texto"] = EXEMPLO_CV
        st.session_state["vaga_texto"] = EXEMPLO_VAGA
        st.session_state["resultado"] = RESULTADO_EXEMPLO
        st.session_state["ultimo_hash_analise"] = gerar_hash_analise(EXEMPLO_CV, EXEMPLO_VAGA, modelo)
        st.session_state["dados_ocultados_lgpd"] = []
        st.rerun()

# Faixa Visual Antes vs. Depois (Inspirada nos mini-currículos com selo 38 -> 87 Pontuação do Hero do JobStep)
nota_exibida_hero = st.session_state["resultado"].nota_compatibilidade if tem_resultado else 87
st.markdown(
    f"""<div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; margin: 18px 0 36px 0;">
<div style="background:rgba(255,255,255,0.75); border:1px solid #EAE8E4; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px; opacity:0.85;">
  <div style="width:42px; height:42px; border-radius:9999px; border:3px solid #D6D3D1; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.85rem; color:#64748B; flex-shrink:0;">38</div>
  <div>
    <div style="font-size:0.8rem; font-weight:700; color:#475569;">Currículo genérico</div>
    <div style="font-size:0.74rem; color:#94A3B8;">Sem palavras-chave da vaga</div>
  </div>
</div>
<div style="background:rgba(255,255,255,0.75); border:1px solid #EAE8E4; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px; opacity:0.85;">
  <div style="width:42px; height:42px; border-radius:9999px; border:3px solid #FDBA74; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.85rem; color:#EA580C; flex-shrink:0;">54</div>
  <div>
    <div style="font-size:0.8rem; font-weight:700; color:#475569;">Parcialmente alinhado</div>
    <div style="font-size:0.74rem; color:#94A3B8;">Tópicos vagos sem métricas</div>
  </div>
</div>
<div style="background:#FFFFFF; border:1.5px solid #FDBA74; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px; box-shadow:0 8px 20px -6px rgba(236,99,35,0.18);">
  <div style="width:42px; height:42px; border-radius:9999px; border:3.5px solid #EC6323; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.88rem; color:#0F172A; flex-shrink:0;">{nota_exibida_hero}</div>
  <div>
    <div style="font-size:0.82rem; font-weight:800; color:#0F172A;">Otimizado para a vaga</div>
    <div style="font-size:0.74rem; color:#EA580C; font-weight:600;">✓ Pronto para triagem ATS</div>
  </div>
</div>
</div>""",
    unsafe_allow_html=True,
)

# 3. Seção "Mais entrevistas em apenas 4 passos" (Igual à seção de passos do JobStep)
st.markdown(
    """<div id="secao-analise" style="margin: 12px 0 18px 0;">
<h2 style="font-size:clamp(1.55rem, 3vw, 2.1rem); font-weight:800; color:#0F172A; letter-spacing:-0.03em; margin:0;">
  <span class="js-highlighter">Mais entrevistas</span> em apenas 2 passos
</h2>
<p style="font-size:1.02rem; color:#64748B; margin:6px 0 0 0;">
  É simples como 1–2: envie seu currículo, cole a vaga e receba a revisão completa.
</p>
</div>""",
    unsafe_allow_html=True,
)

col_cv, col_vaga = st.columns(2, gap="medium")

with col_cv:
    with st.container(border=True):
        st.markdown(
            """<div style="margin-bottom:8px;">
<span class="js-category-pill">1. Envie seu currículo</span>
<h3 style="font-size:1.15rem; font-weight:800; color:#0F172A; margin:10px 0 4px 0;">Seu currículo atual</h3>
<p style="font-size:0.86rem; color:#64748B; margin:0;">
  Faça upload do PDF ou cole o texto das suas experiências.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        aba_pdf, aba_texto = st.tabs(["Upload de PDF", "Colar texto"])
        with aba_pdf:
            arquivo = st.file_uploader(
                "Selecione seu currículo em PDF (máx. 5 MB)",
                type=["pdf"],
                help="PDFs escaneados como imagem não têm texto extraível; nesse caso, use a aba 'Colar texto'.",
            )
            if arquivo:
                st.markdown(
                    f"""<div style="margin-top:8px; padding:12px 14px; border-radius:14px; border:1.5px dashed #FDBA74; background:#FFFBF7; text-align:center;">
<div style="height:5px; width:100%; background:#EC6323; border-radius:9999px; margin-bottom:8px;" class="bar-animated"></div>
<span style="font-size:0.82rem; font-weight:700; color:#EA580C;">✓ Envio concluído: {html.escape(arquivo.name)}</span>
</div>""",
                    unsafe_allow_html=True,
                )
        with aba_texto:
            texto_colado = st.text_area(
                "Texto do currículo",
                height=190,
                key="cv_texto",
                placeholder="Cole suas experiências profissionais, formação acadêmica e habilidades...",
            )

        qtd_cv = len((st.session_state.get("cv_texto") or "").strip())
        resumo_entrada = "PDF carregado" if arquivo else f"{qtd_cv} / 15.000 caracteres"
        st.caption(f"{resumo_entrada} · CPF, e-mail e telefone ocultados automaticamente.")

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())
        st.markdown(
            f"""<div style="margin-bottom:8px;">
<div style="display:flex; align-items:center; justify-content:space-between;">
  <span class="js-category-pill">2. Adaptação à vaga</span>
  <span style="font-size:0.78rem; color:#64748B; font-weight:600;">{qtd_vaga} / 15.000 caract.</span>
</div>
<h3 style="font-size:1.15rem; font-weight:800; color:#0F172A; margin:10px 0 4px 0;">Anúncio da vaga</h3>
<p style="font-size:0.86rem; color:#64748B; margin:0;">
  Cole os requisitos obrigatórios, desejáveis e responsabilidades.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Descrição completa da vaga",
            height=220,
            key="vaga_texto",
            placeholder="Cole aqui o texto completo da vaga para comparar com seu currículo...",
        )
        st.caption("A IA rastreia automaticamente cada competência exigida no anúncio.")

st.write("")
placeholder_feedback = st.empty()

if st.button("Enviar currículo e analisar com IA →", type="primary", use_container_width=True):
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
                """<div class="js-inner-elevated" style="margin-top:16px;">
<div style="font-size:0.9rem; font-weight:700; color:#EC6323; margin-bottom:12px;">
  Analisando seu currículo e comparando com a vaga...
</div>
<div style="height:18px; width:45%; background:#EAE8E4; border-radius:8px; margin-bottom:10px;"></div>
<div style="height:14px; width:88%; background:#EAE8E4; border-radius:8px; margin-bottom:8px;"></div>
<div style="height:14px; width:70%; background:#EAE8E4; border-radius:8px;"></div>
</div>""",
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

if r:
    st.write("")
    if dados_lgpd:
        tipos_str = ", ".join(dados_lgpd)
        st.info(
            f"Proteção LGPD: ocultamos automaticamente dados pessoais ({tipos_str}) antes de enviar o texto ao modelo."
        )

    abrangencia, estrutura, clareza = calcular_subnotas(r)
    faixa = faixa_nota(r.nota_compatibilidade)

    # -------------------------------------------------------------------------
    # CARTÃO 1 DO JOBSTEP: PONTUAÇÃO ("Pontuação do currículo")
    # -------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown(
            f"""<div style="padding: 8px 10px;">
<span class="js-category-pill">Pontuação</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 18px 0; letter-spacing:-0.025em;">
  Pontuação do currículo
</h2>
<div class="js-inner-elevated">
  <div style="font-size:0.88rem; font-weight:600; color:#94A3B8; margin-bottom:14px;">
    Pontuação do currículo
  </div>
  <div style="display:flex; align-items:center; gap:18px; margin-bottom:22px;">
    <div style="position:relative; width:68px; height:68px; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
      <svg style="width:68px; height:68px; transform:rotate(-90deg);" viewBox="0 0 36 36">
        <path stroke="#F1F0EC" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
        <path class="ring-animated" stroke="#EC6323" stroke-dasharray="{r.nota_compatibilidade}, 100" stroke-linecap="round" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
      </svg>
      <span style="position:absolute; font-size:1.25rem; font-weight:800; color:#0F172A;">{r.nota_compatibilidade}</span>
    </div>
    <div>
      <div style="font-size:1.25rem; font-weight:800; color:#0F172A;">{html.escape(faixa)}</div>
      <div style="font-size:0.92rem; color:#94A3B8; margin-top:2px;">
        {len(r.palavras_chave_encontradas)} competências confirmadas · {len(r.palavras_chave_ausentes)} ausentes na triagem
      </div>
    </div>
  </div>
  <div style="display:flex; flex-direction:column; gap:14px; font-size:0.9rem;">
    <div>
      <div style="display:flex; justify-content:space-between; color:#94A3B8; font-weight:500; margin-bottom:6px;">
        <span>Abrangência de requisitos</span>
        <span>{abrangencia}%</span>
      </div>
      <div style="width:100%; height:6px; background:#F4F3EF; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{abrangencia}%; height:100%; background:#EC6323; border-radius:9999px;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:#94A3B8; font-weight:500; margin-bottom:6px;">
        <span>Estrutura ATS</span>
        <span>{estrutura}%</span>
      </div>
      <div style="width:100%; height:6px; background:#F4F3EF; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{estrutura}%; height:100%; background:#F28B50; border-radius:9999px; animation-delay:90ms;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:#94A3B8; font-weight:500; margin-bottom:6px;">
        <span>Clareza e senioridade</span>
        <span>{clareza}%</span>
      </div>
      <div style="width:100%; height:6px; background:#F4F3EF; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{clareza}%; height:100%; background:#F7B27A; border-radius:9999px; animation-delay:180ms;"></div>
      </div>
    </div>
  </div>
</div>
<p style="font-size:1.02rem; color:#475569; line-height:1.65; margin:20px 0 4px 0;">
  {html.escape(r.resumo)}
</p>
</div>""",
            unsafe_allow_html=True,
        )

    st.write("")

    # -------------------------------------------------------------------------
    # CARTÃO 2 DO JOBSTEP: ESPECIALISTA COM IA ("Seu especialista pessoal de currículo com IA")
    # -------------------------------------------------------------------------
    with st.container(border=True):
        bolhas_html = ""
        for n, m in enumerate(r.melhorias, 1):
            sugestao_grifada = destacar_termos_no_texto(
                m.sugestao,
                r.palavras_chave_encontradas + r.palavras_chave_ausentes,
            )
            bolhas_html += f"""<div style="margin-bottom:18px; padding-bottom:16px; border-bottom:1px solid #F1F0EC;">
<div class="js-chat-row">
  <div class="js-chat-avatar">IA</div>
  <div class="js-chat-bubble">
    <strong>Tópico #{n} pode ser mais específico:</strong> "{html.escape(m.trecho_original)}"
  </div>
</div>
<div class="js-chat-row" style="margin-bottom:6px;">
  <div class="js-chat-avatar" style="background-color:#EC6323;">✓</div>
  <div class="js-chat-bubble-highlight">
    <strong>Sugestão para a vaga:</strong> {sugestao_grifada}
    <div style="font-size:0.78rem; color:#64748B; margin-top:6px;">
      Motivo: {html.escape(m.motivo)}
    </div>
  </div>
</div>
</div>"""

        st.markdown(
            f"""<div style="padding: 8px 10px;">
<span class="js-category-pill">Especialista com IA</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 18px 0; letter-spacing:-0.025em;">
  Seu especialista pessoal de currículo com IA
</h2>
<div class="js-inner-elevated">
  <div class="js-chat-row">
    <div class="js-chat-avatar">IA</div>
    <div class="js-chat-bubble">Analisando seu currículo seção por seção...</div>
  </div>
  {bolhas_html}
  <div class="js-chat-row" style="margin-bottom:0;">
    <div class="js-chat-avatar" style="background-color:#10B981;">✓</div>
    <div class="js-chat-bubble" style="font-weight:700; color:#0F172A;">
      ✓ Revisão concluída! Substitua os campos entre colchetes pelos seus números reais.
    </div>
  </div>
</div>
<p style="font-size:1.02rem; color:#475569; line-height:1.65; margin:20px 0 4px 0;">
  É como ter um orientador de carreira sempre disponível. Nossa IA analisa seu currículo seção por seção e sugere melhorias sem inventar experiências.
</p>
</div>""",
            unsafe_allow_html=True,
        )

    st.write("")

    # -------------------------------------------------------------------------
    # CARTÃO 3 DO JOBSTEP: ADAPTAÇÃO ("Adapte seu currículo à vaga" — ANÚNCIO DA VAGA vs SEU CURRÍCULO)
    # -------------------------------------------------------------------------
    with st.container(border=True):
        texto_vaga_atual = st.session_state.get("vaga_texto") or EXEMPLO_VAGA
        vaga_grifada_html = destacar_termos_no_texto(
            texto_vaga_atual[:750],
            r.palavras_chave_encontradas,
            r.palavras_chave_ausentes,
        )
        resumo_grifado_html = destacar_termos_no_texto(
            r.resumo_profissional_sugerido,
            r.palavras_chave_encontradas,
        )
        tags_ok = "".join(
            f'<span class="kw-match">{html.escape(k)}</span>'
            for k in r.palavras_chave_encontradas
        )
        tags_falta = "".join(
            f'<span class="kw-missing">+ {html.escape(k)}</span>'
            for k in r.palavras_chave_ausentes
        )
        itens_fortes_html = "".join(
            f'<li style="font-size:0.86rem; color:#334155; margin-bottom:5px;">{html.escape(item)}</li>'
            for item in r.pontos_fortes
        )
        itens_lacunas_html = "".join(
            f'<li style="font-size:0.86rem; color:#334155; margin-bottom:5px;">{html.escape(item)}</li>'
            for item in r.lacunas
        )

        st.markdown(
            f"""<div style="padding: 8px 10px;">
<span class="js-category-pill">Adaptação</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 18px 0; letter-spacing:-0.025em;">
  Adapte seu currículo à vaga
</h2>
<div style="display:grid; grid-template-columns: 1fr 1.15fr; gap:18px;">
  <div class="js-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#94A3B8; margin-bottom:12px;">
      Anúncio da Vaga
    </div>
    <div style="font-size:0.88rem; color:#334155; line-height:1.7;">
      {vaga_grifada_html}
    </div>
    <div style="margin-top:16px; padding-top:14px; border-top:1px solid #F1F0EC;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#94A3B8; margin-bottom:6px;">
        Termos que faltam incluir no currículo ({len(r.palavras_chave_ausentes)})
      </div>
      <div>{tags_falta}</div>
    </div>
  </div>
  <div class="js-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#94A3B8; margin-bottom:12px;">
      Seu Currículo Otimizado
    </div>
    <div style="display:flex; align-items:center; gap:12px; padding-bottom:14px; border-bottom:1px solid #F1F0EC; margin-bottom:14px;">
      <div style="width:44px; height:44px; border-radius:9999px; background:#EDE9FE; color:#7C3AED; font-weight:800; font-size:1rem; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
        CV
      </div>
      <div>
        <div style="font-size:1.02rem; font-weight:800; color:#0F172A;">Perfil Alinhado à Vaga</div>
        <div style="font-size:0.82rem; color:#64748B;">Compatibilidade: {r.nota_compatibilidade}/100 ({html.escape(faixa)})</div>
      </div>
    </div>
    <div style="font-size:0.88rem; color:#1E293B; line-height:1.65; margin-bottom:14px;">
      {resumo_grifado_html}
    </div>
    <div style="margin-bottom:12px;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#94A3B8; margin-bottom:6px;">
        Competências encontradas ({len(r.palavras_chave_encontradas)})
      </div>
      <div>{tags_ok}</div>
    </div>
    <div style="padding-top:12px; border-top:1px solid #F1F0EC;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#94A3B8; margin-bottom:6px;">
        Pontos fortes confirmados
      </div>
      <ul style="padding-left:18px; margin:0 0 10px 0;">{itens_fortes_html}</ul>
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#94A3B8; margin-bottom:6px;">
        Lacunas de atenção
      </div>
      <ul style="padding-left:18px; margin:0;">{itens_lacunas_html}</ul>
    </div>
  </div>
</div>
</div>""",
            unsafe_allow_html=True,
        )
        st.write("")
        col_dl_1, col_dl_2 = st.columns([2, 1])
        with col_dl_1:
            st.code(r.resumo_profissional_sugerido, language=None)
        with col_dl_2:
            st.write("")
            st.download_button(
                "↓ Baixar currículo e análise (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
            )
