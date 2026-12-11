"""Renderização da seção de resultado da análise."""

import html

import pandas as pd
import streamlit as st

from src.analyzer import ResultadoAnalise, faixa_nota, resultado_para_markdown
from src.destaque import calcular_subnotas, destacar_termos_no_texto
from src.exemplos import EXEMPLOS
from src.relatorio_pdf import resultado_para_pdf


def renderizar_resultado(r: ResultadoAnalise, dados_lgpd: list[str]) -> None:
    if dados_lgpd:
        tipos_str = ", ".join(dados_lgpd)
        st.info(
            f"Para sua privacidade, ocultamos automaticamente seus dados de contato ({tipos_str}) durante a análise."
        )

    abrangencia, estrutura, clareza = calcular_subnotas(r)
    faixa = faixa_nota(r.nota_compatibilidade)

    with st.container(border=True):
        col_top_titulo, col_top_dl = st.columns([2.6, 1.2], vertical_alignment="center")
        with col_top_titulo:
            st.markdown(
                """<div style="padding: 4px 6px;">
<span class="ui-category-pill">Resultado</span>
<h2 style="font-size:1.6rem; font-weight:800; color:var(--ui-ink); margin:10px 0 0 0; letter-spacing:-0.025em;">
  Pontuação do currículo
</h2>
</div>""",
                unsafe_allow_html=True,
            )
        with col_top_dl:
            st.download_button(
                "Baixar resultado da análise",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
                key="dl_top",
            )

        st.markdown(
            f"""<div class="ui-inner-elevated" style="margin-top:14px;">
  <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:14px;">
    <span style="font-size:0.88rem; font-weight:700; color:var(--ui-muted);">Compatibilidade geral</span>
    <span class="ui-status-pill-ok">● {html.escape(faixa)}</span>
  </div>
  <div style="display:flex; align-items:center; gap:18px; margin-bottom:22px;">
    <div style="position:relative; width:68px; height:68px; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
      <svg style="width:68px; height:68px; transform:rotate(-90deg);" viewBox="0 0 36 36">
        <path stroke="var(--ui-ring-track)" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
        <path class="ring-animated" stroke="var(--ui-amber)" stroke-dasharray="{r.nota_compatibilidade}, 100" stroke-linecap="round" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
      </svg>
      <span style="position:absolute; font-size:1.25rem; font-weight:800; color:var(--ui-amber);">{r.nota_compatibilidade}</span>
    </div>
    <div>
      <div style="font-size:1.2rem; font-weight:800; color:var(--ui-ink);">{html.escape(faixa)}</div>
      <div style="font-size:0.92rem; color:var(--ui-muted); margin-top:2px;">
        {len(r.palavras_chave_encontradas)} competências encontradas · {len(r.palavras_chave_ausentes)} ausentes
      </div>
    </div>
  </div>
  <div style="display:flex; flex-direction:column; gap:14px; font-size:0.9rem;">
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--ui-text); font-weight:600; margin-bottom:6px;">
        <span>Abrangência de requisitos</span>
        <span style="color:var(--ui-amber); font-weight:800;">{abrangencia}%</span>
      </div>
      <div style="width:100%; height:7px; background:var(--ui-ring-track); border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{abrangencia}%; height:100%; background:var(--ui-amber); border-radius:9999px;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--ui-text); font-weight:600; margin-bottom:6px;">
        <span>Estrutura e leitura</span>
        <span style="color:var(--ui-amber); font-weight:800;">{estrutura}%</span>
      </div>
      <div style="width:100%; height:7px; background:var(--ui-ring-track); border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{estrutura}%; height:100%; background:var(--ui-amber); border-radius:9999px; animation-delay:90ms;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:var(--ui-text); font-weight:600; margin-bottom:6px;">
        <span>Clareza e senioridade</span>
        <span style="color:var(--ui-amber); font-weight:800;">{clareza}%</span>
      </div>
      <div style="width:100%; height:7px; background:var(--ui-ring-track); border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{clareza}%; height:100%; background:var(--ui-amber); border-radius:9999px; animation-delay:180ms;"></div>
      </div>
    </div>
  </div>
</div>
<p style="font-size:1.02rem; color:var(--ui-text); line-height:1.65; margin:18px 4px 4px 4px;">
  {html.escape(r.resumo)}
</p>""",
            unsafe_allow_html=True,
        )

    st.write("")

    aba_vaga, aba_sugestoes, aba_resumo, aba_revisao, aba_graficos = st.tabs(
        [
            "Vaga x Currículo",
            f"Sugestões de escrita ({len(r.melhorias)})",
            "Resumo e mensagem",
            "Checklist de revisão",
            "Gráficos",
        ]
    )

    with aba_graficos, st.container(border=True):
        col_g1, col_g2 = st.columns(2, gap="medium")
        with col_g1:
            st.markdown("**Palavras-chave da vaga**")
            st.bar_chart(
                pd.DataFrame(
                    {"Quantidade": [len(r.palavras_chave_encontradas), len(r.palavras_chave_ausentes)]},
                    index=["Encontradas", "Ausentes"],
                ),
                horizontal=True,
            )
        with col_g2:
            st.markdown("**Indicadores (0 a 100)**")
            st.bar_chart(
                pd.DataFrame(
                    {"Pontuação": [r.nota_compatibilidade, abrangencia, estrutura, clareza]},
                    index=["Nota geral", "Abrangência", "Estrutura", "Clareza"],
                ),
                horizontal=True,
            )
        st.caption(
            "Os indicadores de abrangência, estrutura e clareza são estimativas derivadas da nota geral "
            "e da proporção de palavras-chave; servem como referência visual, não como medições independentes."
        )

    with aba_vaga:
        with st.container(border=True):
            vaga_padrao = EXEMPLOS[st.session_state.get("area_exemplo", "Tecnologia (Python)")]["vaga"]
            texto_vaga_atual = str(st.session_state.get("vaga_texto") or vaga_padrao)
            vaga_grifada_html = destacar_termos_no_texto(
                texto_vaga_atual[:750],
                r.palavras_chave_encontradas,
                r.palavras_chave_ausentes,
            )
            resumo_grifado_html = destacar_termos_no_texto(
                r.resumo_profissional_sugerido,
                r.palavras_chave_encontradas,
            )
            tags_ok = "".join(f'<span class="kw-match">{html.escape(k)}</span>' for k in r.palavras_chave_encontradas)
            tags_falta = "".join(
                f'<span class="kw-missing">+ {html.escape(k)}</span>' for k in r.palavras_chave_ausentes
            )
            itens_fortes_html = "".join(
                f'<li style="font-size:0.88rem; color:var(--ui-text); margin-bottom:6px;">{html.escape(item)}</li>'
                for item in r.pontos_fortes
            )
            itens_lacunas_html = "".join(
                f'<li style="font-size:0.88rem; color:var(--ui-text); margin-bottom:6px;">{html.escape(item)}</li>'
                for item in r.lacunas
            )

            st.markdown(
                f"""<div style="padding: 6px 8px;">
<span class="ui-category-pill">Comparativo</span>
<h2 style="font-size:1.55rem; font-weight:800; color:var(--ui-ink); margin:10px 0 16px 0; letter-spacing:-0.025em;">
  O que a vaga pede e o que você já tem
</h2>
<div class="ui-grid-compare">
  <div class="ui-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:var(--ui-amber); margin-bottom:12px;">
      Anúncio da Vaga
    </div>
    <div style="font-size:0.89rem; color:var(--ui-text); line-height:1.7;">
      {vaga_grifada_html}
    </div>
    <div style="margin-top:16px; padding-top:14px; border-top:1px solid var(--ui-border);">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:var(--ui-amber); margin-bottom:8px;">
        Termos que faltam no currículo ({len(r.palavras_chave_ausentes)})
      </div>
      <div>{tags_falta}</div>
    </div>
  </div>
  <div class="ui-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:var(--ui-amber); margin-bottom:12px;">
      Seu Perfil para a Vaga
    </div>
    <div style="font-size:0.89rem; color:var(--ui-text); line-height:1.65; margin-bottom:14px; padding-bottom:14px; border-bottom:1px solid var(--ui-border);">
      {resumo_grifado_html}
    </div>
    <div style="margin-bottom:14px;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:var(--ui-sage-text); margin-bottom:8px;">
        Competências encontradas ({len(r.palavras_chave_encontradas)})
      </div>
      <div>{tags_ok}</div>
    </div>
    <div style="padding-top:14px; border-top:1px solid var(--ui-border);">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:var(--ui-sage-text); margin-bottom:6px;">
        Pontos fortes confirmados
      </div>
      <ul style="padding-left:18px; margin:0 0 12px 0;">{itens_fortes_html}</ul>
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:var(--ui-amber); margin-bottom:6px;">
        Pontos de atenção
      </div>
      <ul style="padding-left:18px; margin:0;">{itens_lacunas_html}</ul>
    </div>
  </div>
</div>
</div>""",
                unsafe_allow_html=True,
            )

    with aba_sugestoes:
        with st.container(border=True):
            st.markdown(
                """<div style="padding: 6px 8px 4px 8px;">
<span class="ui-category-pill">Sugestões de reescrita</span>
<h2 style="font-size:1.55rem; font-weight:800; color:var(--ui-ink); margin:10px 0 6px 0; letter-spacing:-0.025em;">
  Trechos do currículo que podem melhorar
</h2>
<p style="font-size:0.93rem; color:var(--ui-muted); margin:0 0 14px 0;">
  Veja abaixo como deixar seus textos mais fortes e copie diretamente para o seu currículo.
</p>
</div>""",
                unsafe_allow_html=True,
            )

            for n, m in enumerate(r.melhorias, 1):
                sugestao_grifada = destacar_termos_no_texto(
                    m.sugestao,
                    r.palavras_chave_encontradas + r.palavras_chave_ausentes,
                )
                st.markdown(
                    f"""<div class="ui-inner-elevated" style="margin-bottom:10px; padding:18px 20px;">
<div class="ui-chat-row">
  <div class="ui-chat-avatar">{n}</div>
  <div class="ui-chat-bubble">
    <strong>Como está hoje:</strong> "{html.escape(m.trecho_original)}"
  </div>
</div>
<div class="ui-chat-row" style="margin-bottom:4px;">
  <div class="ui-chat-avatar" style="background-color:var(--ui-amber); border-color:var(--ui-amber); color:#FFFFFF;">+</div>
  <div class="ui-chat-bubble-highlight">
    <strong style="color:var(--ui-amber);">Sugestão para esta vaga:</strong> {sugestao_grifada}
    <div style="font-size:0.8rem; color:var(--ui-muted); margin-top:6px;">
      Por que ajuda: {html.escape(m.motivo)}
    </div>
  </div>
</div>
</div>""",
                    unsafe_allow_html=True,
                )
                st.code(m.sugestao, language=None)

    with aba_resumo, st.container(border=True):
        st.markdown(
            """<div style="padding: 6px 8px 10px 8px;">
<span class="ui-category-pill">Pronto para copiar</span>
<h2 style="font-size:1.55rem; font-weight:800; color:var(--ui-ink); margin:10px 0 6px 0; letter-spacing:-0.025em;">
  Resumo profissional e mensagem ao recrutador
</h2>
<p style="font-size:0.93rem; color:var(--ui-muted); margin:0 0 12px 0;">
  Passe o mouse sobre os quadros abaixo para copiar em um clique.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        col_resumo_box, col_msg_box = st.columns(2, gap="medium")
        with col_resumo_box:
            st.markdown("**Resumo para o início do seu currículo:**")
            st.code(r.resumo_profissional_sugerido, language=None)
        with col_msg_box:
            texto_mensagem = r.mensagem_recrutador or (
                f"Olá! Me candidatei à vaga e gostaria de destacar minha experiência com "
                f"{', '.join(r.palavras_chave_encontradas[:4])}. Fico à disposição para conversarmos!"
            )
            st.markdown("**Mensagem curta para enviar ao recrutador:**")
            st.code(texto_mensagem, language=None)

    with aba_revisao, st.container(border=True):
        st.markdown(
            """<div style="padding: 6px 8px 4px 8px;">
<span class="ui-category-pill">Revisão Final</span>
<h2 style="font-size:1.55rem; font-weight:800; color:var(--ui-ink); margin:10px 0 4px 0; letter-spacing:-0.025em;">
  Lista de verificação antes de enviar
</h2>
<p style="font-size:0.92rem; color:var(--ui-muted); margin:0 0 12px 0;">
  Marque cada etapa conforme atualiza seu arquivo:
</p>
</div>""",
            unsafe_allow_html=True,
        )

        chk_1 = st.checkbox("1. Atualizei o resumo no início do meu currículo para combinar com a vaga")
        chk_2 = st.checkbox("2. Incluí as habilidades pedidas na vaga que eu realmente conheço")
        chk_3 = st.checkbox("3. Completei as sugestões de texto com os meus resultados reais")
        chk_4 = st.checkbox("4. Salvei meu currículo final em PDF pronto para enviar")

        concluidos = sum([chk_1, chk_2, chk_3, chk_4])
        st.progress(concluidos / 4)

        col_prog_txt, col_dl_fim = st.columns([2, 1], vertical_alignment="center")
        with col_prog_txt:
            if concluidos == 4:
                st.markdown(
                    """<div class="ui-draft-saved">
<div class="ui-draft-icon">✓</div>
<div>
  <div style="font-size:0.88rem; font-weight:700; color:var(--ui-ink);">Currículo revisado</div>
  <div style="font-size:0.8rem; color:var(--ui-muted);">Tudo pronto para você enviar na candidatura.</div>
</div>
</div>""",
                    unsafe_allow_html=True,
                )
            else:
                st.caption(f"Progresso da revisão: {concluidos} de 4 etapas concluídas.")
        with col_dl_fim:
            st.download_button(
                "Baixar em PDF",
                resultado_para_pdf(r),
                file_name="analise-curriculo.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="dl_pdf",
            )
            st.download_button(
                "Salvar análise completa",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
                key="dl_bottom",
            )
