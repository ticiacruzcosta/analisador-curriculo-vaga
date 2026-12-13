import os

import pytest

from evals.casos_referencia import CASOS_REFERENCIA, verificar_invariantes
from src.analyzer import CriteriosNota, ResultadoAnalise, analisar, criar_provedor


def test_verificar_invariantes_detecta_sucesso_e_falha():
    caso = CASOS_REFERENCIA[0]
    ok = ResultadoAnalise(
        nota_compatibilidade=90,
        criterios=CriteriosNota(
            requisitos_obrigatorios=90,
            requisitos_desejaveis=90,
            senioridade=90,
            estrutura_ats=90,
        ),
        resumo="Ótima aderência.",
        pontos_fortes=["Python"],
        palavras_chave_encontradas=["Python", "PostgreSQL", "FastAPI"],
        palavras_chave_ausentes=[],
        lacunas=[],
        melhorias=[],
        resumo_profissional_sugerido="Desenvolvedor Python.",
    )
    assert verificar_invariantes(caso, ok) == []

    ruim = ok.model_copy(
        update={
            "criterios": CriteriosNota(
                requisitos_obrigatorios=10,
                requisitos_desejaveis=10,
                senioridade=10,
                estrutura_ats=10,
            ),
            "nota_compatibilidade": 10,
            "palavras_chave_encontradas": [],
        }
    )
    falhas = verificar_invariantes(caso, ruim)
    assert len(falhas) >= 2


@pytest.mark.eval
@pytest.mark.skipif(not os.getenv("GEMINI_API_KEY"), reason="Defina GEMINI_API_KEY para rodar evals reais")
@pytest.mark.parametrize("caso", CASOS_REFERENCIA, ids=lambda c: c.nome)
def test_eval_real_gemini(caso):
    provedor = criar_provedor()
    resultado = analisar(caso.curriculo, caso.vaga, provedor, usar_cache=False)
    falhas = verificar_invariantes(caso, resultado)
    assert not falhas, f"Falhas no caso {caso.nome}: {falhas}"
