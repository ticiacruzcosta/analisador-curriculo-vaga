"""Seções extras da interface: histórico de análises e comparação com várias vagas."""

import pandas as pd
import streamlit as st

from src.analyzer import AnaliseError, ConfigError, criar_cliente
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


def renderizar_ranking(curriculo: str, api_key: str, modelo: str, idioma: str) -> None:
    with st.expander("Comparar este currículo com várias vagas", expanded=False):
        st.caption("Cole até 3 vagas. Cada uma gera uma análise e o resultado é ordenado pela nota.")
        vagas: dict[str, str] = {}
        for i in range(1, 4):
            texto = st.text_area(f"Vaga {i}", key=f"ranking_vaga_{i}", height=110)
            if texto.strip():
                primeira_linha = texto.strip().splitlines()[0][:50]
                vagas[f"{i}. {primeira_linha}"] = texto
        if st.button("Gerar ranking", key="gerar_ranking", disabled=len(vagas) < 2):
            try:
                cliente = criar_cliente(api_key or None)
                with st.spinner("Analisando as vagas..."):
                    itens = ranking_vagas(curriculo, vagas, cliente, modelo, idioma=idioma)
            except (ConfigError, AnaliseError) as e:
                st.error(str(e))
                return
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
