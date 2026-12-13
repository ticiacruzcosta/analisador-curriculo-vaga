"""Seções extras da interface: histórico de análises e comparação com várias vagas."""

import pandas as pd
import streamlit as st

from src.analyzer import AnaliseError, ConfigError, criar_cliente, mascarar_dados_sensiveis
from src.api_client import obter_api_base_url, ranking_via_api
from src.historico import limpar_historico, listar_analises
from src.ranking import ranking_vagas


def renderizar_historico() -> None:
    registros = listar_analises()
    with st.expander(f"Histórico de análises ({len(registros)})", expanded=False):
        if not registros:
            st.caption(
                "Nenhuma análise salva ainda. Cada análise nova com a sua chave é guardada aqui, só neste computador."
            )
            return

        if len(registros) >= 2:
            delta_nota = registros[0].nota - registros[1].nota
            st.metric(
                label=f"Última análise ({registros[0].rotulo})",
                value=f"{registros[0].nota}/100",
                delta=f"{delta_nota:+d} pts vs. anterior",
            )

        tabela = pd.DataFrame(
            [
                {
                    "Data": r.criado_em.strftime("%d/%m/%Y %H:%M"),
                    "Vaga": r.rotulo,
                    "Nota": r.nota,
                    "Encontradas": r.encontradas,
                    "Ausentes": r.ausentes,
                }
                for r in registros
            ]
        )
        st.dataframe(tabela, hide_index=True, use_container_width=True)

        opcoes = {f"#{r.id} · {r.criado_em.strftime('%d/%m %H:%M')} · {r.rotulo} ({r.nota}/100)": r for r in registros}
        col_sel, col_abrir = st.columns([3, 1], vertical_alignment="bottom")
        with col_sel:
            escolha = st.selectbox(
                "Reabrir uma análise anterior",
                options=list(opcoes.keys()),
                key="historico_selecionado",
            )
        with col_abrir:
            if st.button("Abrir análise", key="reabrir_historico", use_container_width=True):
                st.session_state["resultado"] = opcoes[escolha].resultado()
                st.session_state["dados_ocultados_lgpd"] = []
                st.rerun()

        if len(registros) >= 2:
            evolucao = pd.DataFrame(
                {"Nota": [r.nota for r in reversed(registros)]},
                index=[r.criado_em for r in reversed(registros)],
            )
            st.caption("Evolução da nota ao longo do tempo")
            st.line_chart(evolucao, y="Nota")
        if st.button("Apagar histórico", key="apagar_historico"):
            limpar_historico()
            st.rerun()


def renderizar_ranking(curriculo: str, api_key: str, modelo: str, idioma: str, mascarar_lgpd: bool = True) -> None:
    with st.expander("Comparar este currículo com várias vagas", expanded=False):
        st.caption("Cole até 3 vagas. Cada uma gera uma análise em paralelo e o resultado é ordenado pela nota.")
        vagas: dict[str, str] = {}
        for i in range(1, 4):
            texto = st.text_area(f"Vaga {i}", key=f"ranking_vaga_{i}", height=110)
            if texto.strip():
                primeira_linha = texto.strip().splitlines()[0][:50]
                vagas[f"{i}. {primeira_linha}"] = texto
        if st.button("Gerar ranking", key="gerar_ranking", disabled=len(vagas) < 2):
            api_base_url = obter_api_base_url()
            try:
                if api_base_url:
                    with st.spinner("Analisando as vagas em paralelo..."):
                        itens, ocultados = ranking_via_api(
                            api_base_url,
                            curriculo,
                            vagas,
                            idioma=idioma,
                            ocultar_dados_pessoais=mascarar_lgpd,
                            api_key=api_key or None,
                        )
                else:
                    curriculo_envio, ocultados = (
                        mascarar_dados_sensiveis(curriculo) if mascarar_lgpd else (curriculo, [])
                    )
                    cliente = criar_cliente(api_key or None)
                    with st.spinner("Analisando as vagas em paralelo..."):
                        itens = ranking_vagas(curriculo_envio, vagas, cliente, modelo, idioma=idioma)
            except (ConfigError, AnaliseError) as e:
                st.error(str(e))
                return

            if ocultados:
                st.info(
                    f"Para sua privacidade, ocultamos automaticamente ({', '.join(ocultados)}) antes de comparar as vagas."
                )

            tabela = pd.DataFrame(
                [
                    {
                        "Vaga": i.rotulo,
                        "Nota": i.resultado.nota_compatibilidade if i.resultado else None,
                        "Termos ausentes": ", ".join(i.resultado.palavras_chave_ausentes[:5])
                        if i.resultado
                        else i.erro,
                    }
                    for i in itens
                ]
            )
            st.dataframe(tabela, hide_index=True, use_container_width=True)
        elif len(vagas) < 2:
            st.caption("Preencha pelo menos 2 vagas para comparar.")
