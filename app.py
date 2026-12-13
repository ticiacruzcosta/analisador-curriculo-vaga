import html
import logging
import os

import streamlit as st
from dotenv import load_dotenv

from src.analyzer import (
    DEFAULT_MODEL,
    SCHEMA_VERSION,
    AnaliseError,
    ConfigError,
    analisar,
    criar_cliente,
    gerar_hash_analise,
    mascarar_dados_sensiveis,
)
from src.api_client import analisar_via_api, obter_api_base_url
from src.exemplos import EXEMPLOS
from src.historico import historico_ativo, salvar_analise
from src.pdf_utils import PDFError, extrair_texto_arquivo
from src.prompts import IDIOMAS
from src.ui.estilos import gerar_css
from src.ui.extras import renderizar_historico, renderizar_ranking
from src.ui.resultado import renderizar_resultado
from src.vaga_url import VagaURLError, buscar_texto_vaga

load_dotenv(override=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

st.set_page_config(
    page_title="Analisador de Currículo x Vaga",
    layout="wide",
    initial_sidebar_state="collapsed",
)

resultado_sessao = st.session_state.get("resultado")
if resultado_sessao is not None and getattr(resultado_sessao, "schema_version", None) != SCHEMA_VERSION:
    st.session_state.pop("resultado", None)
    st.session_state.pop("ultimo_hash_analise", None)

if "modo_entrada_cv" not in st.session_state or st.session_state["modo_entrada_cv"] not in (
    "Enviar arquivo",
    "Colar texto",
):
    st.session_state["modo_entrada_cv"] = "Enviar arquivo"

if "area_exemplo" not in st.session_state:
    st.session_state["area_exemplo"] = "Tecnologia (Python)"

if "tema_escuro" not in st.session_state:
    st.session_state["tema_escuro"] = False


def alternar_tema() -> None:
    st.session_state["tema_escuro"] = not st.session_state["tema_escuro"]


def carregar_exemplo() -> None:
    area = st.session_state.get("area_exemplo", "Tecnologia (Python)")
    dados = EXEMPLOS.get(area, EXEMPLOS["Tecnologia (Python)"])
    st.session_state["cv_texto"] = dados["cv"]
    st.session_state["vaga_texto"] = dados["vaga"]
    st.session_state["modo_entrada_cv"] = "Colar texto"
    st.session_state["resultado"] = dados["resultado"]
    st.session_state["dados_ocultados_lgpd"] = []


def buscar_vaga_por_link() -> None:
    st.session_state.pop("erro_vaga_url", None)
    try:
        st.session_state["vaga_texto"] = buscar_texto_vaga(st.session_state.get("vaga_url", ""))
    except VagaURLError as e:
        st.session_state["erro_vaga_url"] = str(e)


def limpar_analise() -> None:
    st.session_state["cv_texto"] = ""
    st.session_state["vaga_texto"] = ""
    st.session_state.pop("resultado", None)
    st.session_state.pop("ultimo_hash_analise", None)
    st.session_state.pop("dados_ocultados_lgpd", None)


tema_escuro = bool(st.session_state.get("tema_escuro", False))


st.markdown(gerar_css(tema_escuro), unsafe_allow_html=True)

chave_env_presente = bool(os.getenv("GEMINI_API_KEY"))
tem_resultado = "resultado" in st.session_state

col_hdr_bar, col_hdr_tema = st.columns([4.2, 1.1], vertical_alignment="center")
with col_hdr_bar:
    st.markdown(
        """<div class="ui-floating-header">
<div style="display:flex; align-items:center; gap:10px;">
  <span style="width:10px; height:10px; border-radius:9999px; background:var(--ui-amber); display:inline-block;"></span>
  <span style="font-size:1.15rem; font-weight:800; color:var(--ui-ink); letter-spacing:-0.02em;">Analisador de Currículo</span>
</div>
<span style="font-size:0.84rem; font-weight:600; color:var(--ui-muted);">Simples, humano e direto</span>
</div>""",
        unsafe_allow_html=True,
    )
with col_hdr_tema:
    st.button(
        "Modo claro" if tema_escuro else "Modo escuro",
        type="secondary",
        use_container_width=True,
        on_click=alternar_tema,
    )

st.markdown(
    """<div id="secao-analise" style="text-align:center; padding: 20px 12px 18px 12px;">
<h1 style="font-size:clamp(2rem, 4vw, 2.95rem); font-weight:800; color:var(--ui-ink); letter-spacing:-0.03em; line-height:1.15; margin:0;">
  Compare seu currículo <span class="ui-highlighter">com a vaga</span>
</h1>
<p style="font-size:1.03rem; color:var(--ui-muted); max-width:570px; margin:12px auto 0 auto; line-height:1.6;">
  Veja quais requisitos da vaga já aparecem no seu currículo, o que ficou de fora e como melhorar cada trecho.
</p>
</div>""",
    unsafe_allow_html=True,
)

tem_dados = bool(tem_resultado or st.session_state.get("cv_texto") or st.session_state.get("vaga_texto"))
if tem_dados:
    col_sel_area, col_btn_ex, col_btn_limpar = st.columns([2.2, 1.3, 0.9], vertical_alignment="bottom")
else:
    col_sel_area, col_btn_ex = st.columns([2.4, 1.4], vertical_alignment="bottom")
    col_btn_limpar = None

with col_sel_area:
    st.selectbox(
        "Testar com exemplo de área:",
        options=list(EXEMPLOS.keys()),
        key="area_exemplo",
    )
with col_btn_ex:
    st.button(
        "Carregar exemplo",
        type="secondary",
        use_container_width=True,
        on_click=carregar_exemplo,
    )
if col_btn_limpar is not None:
    with col_btn_limpar:
        st.button(
            "Limpar",
            type="secondary",
            use_container_width=True,
            on_click=limpar_analise,
        )

modelo = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
with st.expander("Privacidade e chave de acesso (opcional)", expanded=False):
    col_cfg_1, col_cfg_2 = st.columns([1.6, 1.4], vertical_alignment="bottom")
    with col_cfg_1:
        api_key = st.text_input(
            "Chave de acesso pessoal (opcional para testar os exemplos)",
            type="password",
            placeholder="Acesso já ativo"
            if chave_env_presente
            else "Informe sua chave se quiser analisar textos próprios",
            help="Usada apenas durante o seu acesso atual e nunca fica salva.",
        )
    with col_cfg_2:
        mascarar_lgpd = st.checkbox(
            "Ocultar meu CPF, e-mail e telefone durante a análise",
            value=True,
            help="Remove seus dados de contato automaticamente antes de analisar o currículo.",
        )
    idioma = st.radio(
        "Idioma da análise",
        options=list(IDIOMAS),
        format_func=lambda c: {"pt": "Português", "en": "English"}[c],
        horizontal=True,
    )

col_cv, col_vaga = st.columns(2, gap="medium")
arquivo = None
texto_arquivo_extraido = ""
erro_leitura_arquivo = ""

with col_cv:
    with st.container(border=True):
        st.markdown(
            """<div style="margin-bottom:6px;">
<span class="ui-category-pill">1. Seu currículo</span>
<h3 style="font-size:1.15rem; font-weight:800; color:var(--ui-ink); margin:10px 0 2px 0;">Seu currículo atual</h3>
<p style="font-size:0.86rem; color:var(--ui-muted); margin:0;">
  Envie seu arquivo em PDF ou Word, ou cole o texto diretamente.
</p>
</div>""",
            unsafe_allow_html=True,
        )

        modo_cv = st.segmented_control(
            "Formato de entrada do currículo",
            options=["Enviar arquivo", "Colar texto"],
            key="modo_entrada_cv",
            label_visibility="collapsed",
        )

        if modo_cv == "Enviar arquivo":
            arquivo = st.file_uploader(
                "Selecione o arquivo do seu currículo",
                type=["pdf", "docx", "txt"],
                help="Se o seu PDF for uma foto ou documento escaneado, prefira enviar em Word ou usar a opção 'Colar texto'.",
            )
            if arquivo:
                try:
                    texto_arquivo_extraido = extrair_texto_arquivo(arquivo)
                    st.markdown(
                        f"""<div class="ui-draft-saved">
<div class="ui-draft-icon">✓</div>
<div>
  <div style="font-size:0.86rem; font-weight:700; color:var(--ui-ink);">Arquivo carregado com sucesso</div>
  <div style="font-size:0.78rem; color:var(--ui-muted);">{html.escape(arquivo.name)}</div>
</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                    with st.expander("Ver texto lido do seu currículo"):
                        st.text(texto_arquivo_extraido[:1500] + ("..." if len(texto_arquivo_extraido) > 1500 else ""))
                except PDFError as err:
                    erro_leitura_arquivo = str(err)
                    st.error(erro_leitura_arquivo)
        else:
            st.text_area(
                "Texto do currículo",
                height=210,
                key="cv_texto",
                placeholder="Cole aqui suas experiências profissionais, cursos e habilidades...",
            )

        texto_cv_ativo = (
            texto_arquivo_extraido
            if (modo_cv == "Enviar arquivo" and arquivo)
            else (st.session_state.get("cv_texto") or "")
        )
        qtd_cv = len(texto_cv_ativo.strip())
        if qtd_cv >= 50:
            st.markdown(
                '<div style="margin-top:6px;"><span class="ui-status-pill-ok">● Currículo pronto</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="margin-top:6px;"><span class="ui-status-pill-wait">● Aguardando currículo</span></div>',
                unsafe_allow_html=True,
            )

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())

        st.markdown(
            """<div style="margin-bottom:6px;">
<span class="ui-category-pill">2. Sobre a vaga</span>
<h3 style="font-size:1.15rem; font-weight:800; color:var(--ui-ink); margin:10px 0 2px 0;">Descrição da vaga</h3>
<p style="font-size:0.86rem; color:var(--ui-muted); margin:0;">
  Copie e cole o texto do anúncio da vaga (atividades e requisitos).
</p>
</div>""",
            unsafe_allow_html=True,
        )
        with st.expander("Buscar a vaga por link (opcional)"):
            st.text_input("Link público da vaga", key="vaga_url", placeholder="https://...")
            st.button("Importar texto do link", on_click=buscar_vaga_por_link)
            if st.session_state.get("erro_vaga_url"):
                st.warning(st.session_state["erro_vaga_url"])
        vaga = st.text_area(
            "Texto da vaga",
            height=242,
            key="vaga_texto",
            placeholder="Cole aqui o texto completo da vaga para comparar com seu currículo...",
        )
        if qtd_vaga >= 30:
            st.markdown(
                '<div style="margin-top:6px;"><span class="ui-status-pill-ok">● Vaga pronta</span></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div style="margin-top:6px;"><span class="ui-status-pill-wait">● Aguardando descrição da vaga</span></div>',
                unsafe_allow_html=True,
            )

st.write("")
placeholder_feedback = st.empty()

if st.button("Analisar currículo", type="primary", use_container_width=True):
    if erro_leitura_arquivo:
        st.error(erro_leitura_arquivo)
    else:
        try:
            curriculo_bruto = texto_cv_ativo
            if mascarar_lgpd:
                curriculo_processado, dados_ocultados = mascarar_dados_sensiveis(curriculo_bruto)
                st.session_state["dados_ocultados_lgpd"] = dados_ocultados
            else:
                curriculo_processado = curriculo_bruto
                st.session_state["dados_ocultados_lgpd"] = []

            hash_atual = gerar_hash_analise(curriculo_processado, vaga, modelo, idioma)

            exemplo_correspondente = None
            for item_ex in EXEMPLOS.values():
                if curriculo_bruto.strip() == item_ex["cv"].strip() and vaga.strip() == item_ex["vaga"].strip():
                    exemplo_correspondente = item_ex["resultado"]
                    break

            if (
                st.session_state.get("ultimo_hash_analise") == hash_atual
                and st.session_state.get("resultado") is not None
            ):
                st.info("Exibindo análise já processada para este mesmo currículo e vaga.")
            elif not (api_key or chave_env_presente) and exemplo_correspondente is not None:
                st.session_state["resultado"] = exemplo_correspondente
                st.session_state["ultimo_hash_analise"] = hash_atual
            else:
                api_base_url = obter_api_base_url()
                placeholder_feedback.markdown(
                    """<div class="ui-inner-elevated" style="margin-top:16px;">
<div style="font-size:0.92rem; font-weight:700; color:var(--ui-amber); margin-bottom:12px;">
  Analisando seu currículo e comparando com a vaga...
</div>
<div style="height:16px; width:45%; background:var(--ui-ring-track); border-radius:8px; margin-bottom:10px;"></div>
<div style="height:12px; width:88%; background:var(--ui-ring-track); border-radius:8px; margin-bottom:8px;"></div>
<div style="height:12px; width:70%; background:var(--ui-ring-track); border-radius:8px;"></div>
</div>""",
                    unsafe_allow_html=True,
                )
                if api_base_url:
                    resultado_api, ocultados_api = analisar_via_api(
                        api_base_url,
                        curriculo_bruto,
                        vaga,
                        idioma=idioma,
                        ocultar_dados_pessoais=mascarar_lgpd,
                        api_key=api_key or None,
                    )
                    st.session_state["resultado"] = resultado_api
                    st.session_state["dados_ocultados_lgpd"] = ocultados_api
                else:
                    cliente = criar_cliente(api_key or None)
                    st.session_state["resultado"] = analisar(curriculo_processado, vaga, cliente, modelo, idioma=idioma)
                if historico_ativo():
                    salvar_analise(st.session_state["resultado"], vaga.strip().splitlines()[0][:60])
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
    renderizar_resultado(r, dados_lgpd)

renderizar_ranking(texto_cv_ativo, api_key, modelo, idioma, mascarar_lgpd=mascarar_lgpd)
if historico_ativo():
    renderizar_historico()

st.write("")

st.markdown(
    """<div style="margin: 24px 0 12px 0;">
<span class="ui-category-pill">Dúvidas Frequentes</span>
<h2 style="font-size:1.55rem; font-weight:800; color:var(--ui-ink); margin:10px 0 4px 0; letter-spacing:-0.025em;">
  Dúvidas comuns sobre a análise de currículo
</h2>
</div>""",
    unsafe_allow_html=True,
)

with st.expander("1. Como as empresas avaliam currículos e como essa nota funciona?"):
    st.write(
        "Muitas empresas usam sites de recrutamento que buscam palavras específicas da vaga antes mesmo de o recrutador "
        "abrir o currículo. Aqui, a nota de 0 a 100 mostra o quanto o seu texto atende aos requisitos principais da vaga (50%), "
        "aos diferenciais pedidos (20%), ao tempo de experiência esperado (20%) e se as informações estão fáceis de ler (10%)."
    )

with st.expander("2. Meus dados pessoais ou meu currículo ficam salvos no site?"):
    st.write(
        "Não. O arquivo enviado é lido apenas enquanto você está com a página aberta e não fica guardado no site. "
        "Além disso, ocultamos automaticamente seu CPF, e-mail e telefone durante a análise."
    )

with st.expander("3. Devo colocar no currículo todas as palavras que faltaram?"):
    st.write(
        "Coloque apenas as ferramentas, conhecimentos ou atividades com as quais você já teve contato "
        "(no trabalho, estágio, faculdade ou cursos). O objetivo não é inventar experiências, e sim ajudar você "
        "a lembrar de habilidades importantes que você tem mas esqueceu de escrever."
    )
