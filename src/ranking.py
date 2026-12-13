"""Compara um currículo com várias vagas em paralelo e ordena por compatibilidade."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from src.analyzer import AnaliseError, ProvedorLLM, ResultadoAnalise, analisar

MAX_WORKERS_RANKING = 3


@dataclass(frozen=True)
class ItemRanking:
    rotulo: str
    resultado: ResultadoAnalise | None
    erro: str = ""


def ranking_vagas(
    curriculo: str,
    vagas: dict[str, str],
    cliente: ProvedorLLM | Any,
    modelo: str | None = None,
    idioma: str = "pt",
) -> list[ItemRanking]:
    """Analisa cada vaga concorrentemente; falhas individuais não derrubam o ranking inteiro."""
    if not vagas:
        return []

    def _avaliar(par: tuple[str, str]) -> ItemRanking:
        rotulo, texto = par
        try:
            return ItemRanking(rotulo, analisar(curriculo, texto, cliente, modelo, idioma=idioma))
        except AnaliseError as e:
            return ItemRanking(rotulo, None, str(e))

    workers = min(MAX_WORKERS_RANKING, len(vagas))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        itens = list(executor.map(_avaliar, vagas.items()))

    return sorted(itens, key=lambda i: i.resultado.nota_compatibilidade if i.resultado else -1, reverse=True)
