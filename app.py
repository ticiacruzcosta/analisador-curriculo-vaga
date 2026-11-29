import html
import os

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

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

      :root {
        --ds-primary: #2563EB;
        --ds-primary-hover: #1D4ED8;
        --ds-primary-soft: #EFF6FF;
        --ds-sky: #60A5FA;
        --ds-sky-soft: #DBEAFE;
        --ds-mint: #10B981;
        --ds-mint-border: #34D399;
        --ds-mint-soft: #ECFDF5;
        --ds-violet: #8B5CF6;
        --ds-violet-border: #C4B5FD;
        --ds-violet-soft: #F5F3FF;
        --ds-charcoal: #111827;
        --ds-text-secondary: #374151;
        --ds-text-muted: #6B7280;
        --ds-border: #E5E7EB;
        --ds-surface: #FFFFFF;
        --ds-surface-subtle: #F9FAFB;
      }

      html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--ds-charcoal);
      }

      .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1180px;
      }

      .ds-card,
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--ds-surface) !important;
        border: 1px solid var(--ds-border) !important;
        border-radius: 16px !important;
        box-shadow: 0 1px 3px 0 rgba(17, 24, 39, 0.06), 0 1px 2px -1px rgba(17, 24, 39, 0.04) !important;
      }

      div.stButton > button[kind="primary"] {
        background-color: var(--ds-primary) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--ds-primary) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        min-height: 44px !important;
        padding: 0.5rem 1.25rem !important;
        box-shadow: 0 1px 2px rgba(37, 99, 235, 0.18) !important;
        transition: all 0.15s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: var(--ds-primary-hover) !important;
        border-color: var(--ds-primary-hover) !important;
      }
      div.stButton > button[kind="primary"]:active {
        transform: scale(0.985) !important;
        background-color: #1E40AF !important;
      }

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {
        background-color: var(--ds-surface) !important;
        color: var(--ds-primary) !important;
        border: 1px solid var(--ds-primary) !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        min-height: 44px !important;
        transition: all 0.15s ease !important;
      }
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {
        background-color: var(--ds-primary-soft) !important;
        color: var(--ds-primary-hover) !important;
      }
      div.stButton > button[kind="secondary"]:active,
      div.stDownloadButton > button:active {
        transform: scale(0.985) !important;
        background-color: var(--ds-sky-soft) !important;
      }

      button[data-baseweb="tab"] {
        min-height: 44px !important;
        font-weight: 600 !important;
      }

      div[data-baseweb="input"] > div,
      div[data-baseweb="textarea"] > div {
        border-radius: 12px !important;
        border-color: var(--ds-border) !important;
        background-color: var(--ds-surface-subtle) !important;
      }
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within {
        border-color: var(--ds-primary) !important;
        box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.25) !important;
        background-color: var(--ds-surface) !important;
      }

      .ds-nav-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-height: 44px;
        padding: 8px 12px;
        border-radius: 8px;
        font-size: 0.875rem;
        font-weight: 600;
        margin-bottom: 8px;
      }
      .ds-nav-active {
        background-color: var(--ds-primary-soft);
        color: var(--ds-primary);
      }
      .ds-nav-muted {
        background-color: transparent;
        color: var(--ds-text-secondary);
        font-weight: 500;
      }
      .ds-dot {
        width: 8px;
        height: 8px;
        border-radius: 9999px;
        background-color: var(--ds-primary);
        display: inline-block;
      }

      .ds-tag {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin: 4px 4px 4px 0;
      }
      .ds-tag-mint {
        background-color: var(--ds-mint-soft);
        color: var(--ds-mint);
        border: 1px solid var(--ds-mint-border);
      }
      .ds-tag-violet {
        background-color: var(--ds-violet-soft);
        color: var(--ds-violet);
        border: 1px solid var(--ds-violet-border);
      }
      .ds-tag-sky {
        background-color: var(--ds-sky-soft);
        color: var(--ds-primary);
      }

      .ds-score-circle {
        width: 4.5rem;
        height: 4.5rem;
        border-radius: 9999px;
        background-color: var(--ds-primary-soft);
        border: 3px solid var(--ds-primary);
        color: var(--ds-primary);
        font-size: 1.5rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 0 auto;
      }

      .ds-compare-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
      }
      @media (max-width: 768px) {
        .ds-compare-grid {
          grid-template-columns: 1fr;
        }
      }
      .ds-box-original {
        background-color: var(--ds-surface-subtle);
        border-left: 3px solid var(--ds-border);
        border-radius: 8px;
        padding: 16px;
      }
      .ds-box-sugestao {
        background-color: var(--ds-primary-soft);
        border-left: 3px solid var(--ds-primary);
        border-radius: 8px;
        padding: 16px;
      }

      .ds-body-text {
        font-size: 1rem;
        line-height: 1.6;
        color: var(--ds-text-secondary);
      }

      @keyframes ds-pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.45; }
      }
      .ds-skeleton {
        background-color: #E5E7EB;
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
        <div style="padding: 4px 0 16px 0;">
          <div style="font-size: 1.05rem; font-weight: 800; color: var(--ds-charcoal); letter-spacing: -0.02em;">
            Analisador ATS
          </div>
          <div style="font-size: 0.78rem; color: var(--ds-text-muted);">
            Alinhamento Currículo x Vaga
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
        <div style="margin-bottom: 16px;">
          <div class="{nav_entrada_cls}">
            <span>1. Currículo e vaga</span>
            {dot_entrada}
          </div>
          <div class="{nav_result_cls}">
            <span>2. Índice e melhorias</span>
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
    cor_toggle = "#2563EB" if api_conectada else "#D1D5DB"
    pos_toggle = "flex-end" if api_conectada else "flex-start"
    texto_status = "Pronto para analisar" if api_conectada else "Chave pendente"

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; justify-content:space-between; padding: 8px 0 16px 0;">
          <span style="font-size:0.82rem; font-weight:500; color:var(--ds-text-secondary);">{texto_status}</span>
          <span style="width:36px; height:20px; border-radius:9999px; background:{cor_toggle}; display:inline-flex; align-items:center; justify-content:{pos_toggle}; padding:2px;">
            <span style="width:16px; height:16px; border-radius:9999px; background:#FFFFFF;"></span>
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        "Arquivos PDF têm limite de 5 MB e 15 páginas. Evite incluir endereço residencial completo."
    )

col_titulo, col_exemplo = st.columns([3.5, 1.2], vertical_alignment="center")
with col_titulo:
    st.markdown(
        """
        <div>
          <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
            <span class="ds-tag ds-tag-sky" style="margin:0;">Otimização para ATS</span>
            <span style="font-size:0.78rem; color:var(--ds-text-muted); font-weight:500;">Análise baseada apenas no seu histórico</span>
          </div>
          <h1 style="font-size:1.75rem; font-weight:800; color:var(--ds-charcoal); margin:0; letter-spacing:-0.025em;">
            Adapte seu currículo para a vaga certa e passe pelos filtros ATS
          </h1>
          <p class="ds-body-text" style="margin-top:8px; margin-bottom:0; color:var(--ds-text-muted);">
            Compare suas experiências com os requisitos do anúncio, descubra quais palavras-chave faltam e receba reescritas prontas para aplicar.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_exemplo:
    if st.button("Testar com exemplo", type="secondary", use_container_width=True):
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
            <div style="margin-bottom:8px;">
              <div style="display:flex; align-items:center; justify-content:space-between;">
                <h2 style="font-size:1rem; font-weight:700; color:var(--ds-charcoal); margin:0;">1. Envie ou cole seu currículo</h2>
                <span class="ds-tag ds-tag-sky" style="margin:0;">PDF ou texto</span>
              </div>
              <p style="font-size:0.82rem; color:var(--ds-text-muted); margin:4px 0 0 0;">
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
                    f'<span class="ds-tag ds-tag-mint">Arquivo validado: {html.escape(arquivo.name)}</span>',
                    unsafe_allow_html=True,
                )
        with aba_texto:
            texto_colado = st.text_area(
                "Conteúdo do currículo",
                height=220,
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
            <div style="margin-bottom:8px;">
              <div style="display:flex; align-items:center; justify-content:space-between;">
                <h2 style="font-size:1rem; font-weight:700; color:var(--ds-charcoal); margin:0;">2. Cole os requisitos da vaga</h2>
                <span class="ds-tag ds-tag-sky" style="margin:0;">{qtd_vaga} / 15.000 caract.</span>
              </div>
              <p style="font-size:0.82rem; color:var(--ds-text-muted); margin:4px 0 0 0;">
                O anúncio completo define as palavras-chave e o nível de senioridade avaliados.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Anúncio completo da vaga",
            height=220,
            key="vaga_texto",
            placeholder="Cole aqui as responsabilidades, requisitos obrigatórios e diferenciais pedidos pela empresa...",
        )
        st.caption("Quanto mais completa a descrição da vaga, mais precisa será a sua nota.")

placeholder_feedback = st.empty()

if st.button("Analisar currículo para esta vaga", type="primary", use_container_width=True):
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
        else:
            cliente = criar_cliente(api_key or None)
            placeholder_feedback.markdown(
                """
                <div class="ds-card" style="padding: 24px; margin-top: 16px;">
                  <div style="font-size: 0.875rem; font-weight: 600; color: var(--ds-primary); margin-bottom: 12px;">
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
          <div style="font-size: 0.95rem; font-weight: 700; color: var(--ds-charcoal);">
            Nenhuma análise gerada ainda
          </div>
          <p style="font-size: 0.875rem; color: var(--ds-text-muted); margin: 4px auto 0 auto; max-width: 560px;">
            Envie seu currículo e a descrição da vaga acima, ou clique em <strong>Testar com exemplo</strong> no topo, para visualizar sua nota de aderência ATS, palavras-chave ausentes e sugestões de reescrita.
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

    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; margin: 8px 0 16px 0;">
          <div>
            <h2 style="font-size:1.25rem; font-weight:800; color:var(--ds-charcoal); margin:0;">
              Índice de Aderência à Vaga
            </h2>
            <p style="font-size:0.82rem; color:var(--ds-text-muted); margin:4px 0 0 0;">
              Nota calculada sobre 4 critérios de recrutamento: 50% requisitos obrigatórios · 20% desejáveis · 20% senioridade · 10% legibilidade ATS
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
                <div style="text-align:center; padding: 8px 4px 12px 4px;">
                  <div class="ds-score-circle">{r.nota_compatibilidade}</div>
                  <div style="font-size:1rem; font-weight:700; color:var(--ds-charcoal); margin-top:12px;">
                    {html.escape(faixa)}
                  </div>
                  <div style="font-size:0.78rem; color:var(--ds-text-muted); margin-top:4px;">
                    Pontuação de triagem (0 a 100)
                  </div>

                  <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-top:16px; padding-top:16px; border-top:1px solid var(--ds-border);">
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:var(--ds-mint);">{qtd_ok}</div>
                      <div style="font-size:0.75rem; color:var(--ds-text-muted);">Confirmadas</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:var(--ds-violet);">{qtd_falta}</div>
                      <div style="font-size:0.75rem; color:var(--ds-text-muted);">Ausentes</div>
                    </div>
                    <div>
                      <div style="font-size:1.1rem; font-weight:800; color:var(--ds-primary);">{qtd_melhorias}</div>
                      <div style="font-size:0.75rem; color:var(--ds-text-muted);">Reescritas</div>
                    </div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.progress(r.nota_compatibilidade / 100)
            st.download_button(
                "Baixar análise em Markdown (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with col_parecer:
        with st.container(border=True):
            tags_ok = "".join(
                f'<span class="ds-tag ds-tag-mint">{html.escape(k)}</span>'
                for k in r.palavras_chave_encontradas
            ) or '<span style="font-size:0.82rem; color:var(--ds-text-muted);">Nenhum termo correspondente encontrado.</span>'

            tags_falta = "".join(
                f'<span class="ds-tag ds-tag-violet">+ {html.escape(k)}</span>'
                for k in r.palavras_chave_ausentes
            ) or '<span style="font-size:0.82rem; color:var(--ds-text-muted);">Todos os termos principais estão presentes.</span>'

            st.markdown(
                f"""
                <div>
                  <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
                    <h3 style="font-size:0.95rem; font-weight:700; color:var(--ds-charcoal); margin:0;">Parecer do Recrutador e Mapa de Palavras-Chave</h3>
                    <span class="ds-tag ds-tag-mint" style="margin:0;">{r.nota_compatibilidade}% de aderência</span>
                  </div>
                  <p class="ds-body-text" style="margin-bottom:16px;">
                    {html.escape(r.resumo)}
                  </p>

                  <div style="padding-top:12px; border-top:1px solid var(--ds-border); margin-bottom:12px;">
                    <div style="font-size:0.78rem; font-weight:700; color:var(--ds-text-secondary); margin-bottom:8px;">
                      Competências confirmadas no currículo
                    </div>
                    <div>{tags_ok}</div>
                  </div>

                  <div style="padding-top:12px; border-top:1px solid var(--ds-border);">
                    <div style="font-size:0.78rem; font-weight:700; color:var(--ds-text-secondary); margin-bottom:8px;">
                      Palavras-chave exigidas pela vaga e ausentes no texto
                    </div>
                    <div>{tags_falta}</div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    col_fortes, col_lacunas = st.columns(2, gap="medium")
    with col_fortes:
        with st.container(border=True):
            itens_fortes_html = "".join(
                f'<li class="ds-body-text" style="margin-bottom:6px;">{html.escape(item)}</li>'
                for item in r.pontos_fortes
            )
            st.markdown(
                f"""
                <div style="margin-bottom:8px;">
                  <h3 style="font-size:0.95rem; font-weight:700; color:var(--ds-charcoal); margin:0;">Diferenciais que destacam seu perfil</h3>
                  <p style="font-size:0.78rem; color:var(--ds-text-muted); margin:4px 0 8px 0;">Pontos do seu histórico já alinhados ao que a empresa procura</p>
                  <ul style="padding-left:18px; margin:0;">{itens_fortes_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_lacunas:
        with st.container(border=True):
            if r.lacunas:
                itens_lacunas_html = "".join(
                    f'<li class="ds-body-text" style="margin-bottom:6px;">{html.escape(item)}</li>'
                    for item in r.lacunas
                )
                corpo_lacunas = f'<ul style="padding-left:18px; margin:0;">{itens_lacunas_html}</ul>'
            else:
                corpo_lacunas = '<p style="font-size:0.875rem; color:var(--ds-text-muted); margin:0;">Nenhuma lacuna relevante identificada para esta vaga.</p>'

            st.markdown(
                f"""
                <div style="margin-bottom:8px;">
                  <h3 style="font-size:0.95rem; font-weight:700; color:var(--ds-charcoal); margin:0;">Requisitos da vaga ainda não comprovados</h3>
                  <p style="font-size:0.78rem; color:var(--ds-text-muted); margin:4px 0 8px 0;">Competências ou experiências ausentes que podem reduzir sua nota na triagem</p>
                  {corpo_lacunas}
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        """
        <div style="margin: 16px 0 8px 0;">
          <h2 style="font-size:1.15rem; font-weight:800; color:var(--ds-charcoal); margin:0;">
            Reescritas de Alto Impacto (Antes e Depois)
          </h2>
          <p style="font-size:0.82rem; color:var(--ds-text-muted); margin:4px 0 0 0;">
            Substitua trechos vagos por conquistas claras sem inventar experiências. Preencha os colchetes com seus números reais.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for n, m in enumerate(r.melhorias, 1):
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:12px;">
                  <h3 style="font-size:0.92rem; font-weight:700; color:var(--ds-charcoal); margin:0;">Reescrita recomendada #{n}</h3>
                  <span class="ds-tag ds-tag-sky" style="margin:0;">Otimização para ATS</span>
                </div>
                <div class="ds-compare-grid">
                  <div class="ds-box-original">
                    <div style="font-size:0.75rem; font-weight:700; color:var(--ds-text-muted); text-transform:uppercase; margin-bottom:4px;">
                      Versão atual no currículo
                    </div>
                    <div class="ds-body-text">
                      {html.escape(m.trecho_original)}
                    </div>
                  </div>
                  <div class="ds-box-sugestao">
                    <div style="font-size:0.75rem; font-weight:700; color:var(--ds-primary); text-transform:uppercase; margin-bottom:4px;">
                      Versão otimizada para a vaga
                    </div>
                    <div class="ds-body-text" style="color:var(--ds-charcoal); font-weight:500;">
                      {html.escape(m.sugestao)}
                    </div>
                  </div>
                </div>
                <div style="font-size:0.82rem; color:var(--ds-text-muted); margin-top:12px;">
                  <strong>Ganho na triagem:</strong> {html.escape(m.motivo)}
                </div>
                """,
                unsafe_allow_html=True,
            )

    with st.container(border=True):
        st.markdown(
            """
            <div style="margin-bottom:8px;">
              <div style="display:flex; align-items:center; justify-content:space-between;">
                <h3 style="font-size:0.95rem; font-weight:700; color:var(--ds-charcoal); margin:0;">Resumo Profissional Personalizado para o Topo do Currículo</h3>
                <span class="ds-tag ds-tag-mint" style="margin:0;">Copie em 1 clique</span>
              </div>
              <p style="font-size:0.78rem; color:var(--ds-text-muted); margin:4px 0 0 0;">
                Síntese de 3 a 4 linhas direcionada para esta vaga, construída apenas com fatos do seu currículo.
              </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.code(r.resumo_profissional_sugerido, language=None)
        st.caption(
            "Revise antes de aplicar: valide se todos os termos refletem com precisão a sua trajetória."
        )
