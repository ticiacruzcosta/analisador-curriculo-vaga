"""Interface Streamlit do Analisador de Currículo x Vaga."""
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

st.set_page_config(page_title="Analisador de Currículo x Vaga", page_icon="📄", layout="wide")
st.title("📄 Analisador de Currículo × Vaga")
st.caption("Compare seu currículo com a descrição de uma vaga e receba sugestões de melhoria com IA (Gemini).")

with st.sidebar:
    st.header("Configuração")
    api_key = st.text_input(
        "Chave da API Gemini",
        type="password",
        help="Opcional se GEMINI_API_KEY estiver no arquivo .env. Não é armazenada.",
    )
    modelo = st.text_input("Modelo", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
    st.warning(
        "Na camada gratuita do Gemini, o Google pode usar o que você enviar para melhorar "
        "seus produtos. Remova CPF, telefone, endereço e outros dados sensíveis antes de analisar."
    )

col_cv, col_vaga = st.columns(2)
with col_cv:
    st.subheader("1. Seu currículo")
    arquivo = st.file_uploader("Envie em PDF", type=["pdf"])
    texto_colado = st.text_area("...ou cole o texto", height=260, key="cv_texto")
with col_vaga:
    st.subheader("2. Descrição da vaga")
    vaga = st.text_area("Cole a descrição completa da vaga", height=360, key="vaga_texto")

if st.button("🔍 Analisar", type="primary", use_container_width=True):
    try:
        curriculo = extrair_texto_pdf(arquivo) if arquivo else texto_colado
        cliente = criar_cliente(api_key or None)
        with st.spinner("Analisando... isso leva alguns segundos."):
            st.session_state["resultado"] = analisar(curriculo, vaga, cliente, modelo)
    except (PDFError, ConfigError, AnaliseError) as e:
        st.session_state.pop("resultado", None)
        st.error(str(e))

r = st.session_state.get("resultado")
if r:
    st.divider()
    topo_nota, topo_resumo = st.columns([1, 3])
    topo_nota.metric("Compatibilidade", f"{r.nota_compatibilidade}/100", faixa_nota(r.nota_compatibilidade), delta_color="off")
    topo_nota.progress(r.nota_compatibilidade / 100)
    topo_resumo.markdown(f"**Avaliação geral**\n\n{r.resumo}")

    ok, falta = st.columns(2)
    with ok:
        st.subheader("✅ Palavras-chave encontradas")
        st.write(", ".join(f"`{k}`" for k in r.palavras_chave_encontradas) or "Nenhuma")
        st.subheader("💪 Pontos fortes")
        for item in r.pontos_fortes:
            st.markdown(f"- {item}")
    with falta:
        st.subheader("❌ Palavras-chave ausentes")
        st.write(", ".join(f"`{k}`" for k in r.palavras_chave_ausentes) or "Nenhuma")
        st.subheader("⚠️ Lacunas")
        for item in r.lacunas:
            st.markdown(f"- {item}")

    st.subheader("✍️ Melhorias sugeridas")
    for n, m in enumerate(r.melhorias, 1):
        with st.expander(f"Melhoria {n}", expanded=(n == 1)):
            st.markdown(f"**Original:** {m.trecho_original}")
            st.markdown(f"**Sugestão:** {m.sugestao}")
            st.caption(f"Por quê: {m.motivo}")

    st.subheader("📝 Resumo profissional sugerido")
    st.info(r.resumo_profissional_sugerido)
    st.caption("Revise tudo antes de usar: a IA pode errar e só você sabe o que é verdade no seu histórico.")

    st.download_button(
        "⬇️ Baixar análise (.md)",
        resultado_para_markdown(r),
        file_name="analise-curriculo.md",
        mime="text/markdown",
    )
