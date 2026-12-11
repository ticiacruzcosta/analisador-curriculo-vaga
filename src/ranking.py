"""Compara um currículo com várias vagas e ordena por compatibilidade."""

from dataclasses import dataclass

from src.analyzer import AnaliseError, ResultadoAnalise, analisar


@dataclass(frozen=True)
class ItemRanking:
    rotulo: str
    resultado: ResultadoAnalise | None
    erro: str = ""


def ranking_vagas(
    curriculo: str,
    vagas: dict[str, str],
    cliente,
    modelo: str | None = None,
    idioma: str = "pt",
) -> list[ItemRanking]:
    """Analisa cada vaga; falhas individuais não derrubam o ranking inteiro."""
    itens: list[ItemRanking] = []
    for rotulo, texto in vagas.items():
        try:
            itens.append(ItemRanking(rotulo, analisar(curriculo, texto, cliente, modelo, idioma=idioma)))
        except AnaliseError as e:
            itens.append(ItemRanking(rotulo, None, str(e)))
    return sorted(itens, key=lambda i: i.resultado.nota_compatibilidade if i.resultado else -1, reverse=True)
