"""Funções puras de apoio à interface: grifo de termos e subnotas."""

import html
import re

from src.analyzer import ResultadoAnalise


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

            def _substituir(m: re.Match[str], c: str = cls, mk: str = marcador) -> str:
                return _registrar_token(mapa_substituicao, mk, c, m.group(1))

            seguro = padrao.sub(_substituir, seguro)

    for marcador, html_chip in mapa_substituicao.items():
        seguro = seguro.replace(marcador, html_chip)

    return seguro.replace("\n", "<br/>")


def _registrar_token(mapa: dict[str, str], marcador_base: str, classe: str, texto_original: str) -> str:
    chave = f"{marcador_base}_{len(mapa)}__"
    mapa[chave] = f'<span class="{classe}">{texto_original}</span>'
    return chave


def obter_criterios_exibicao(r: ResultadoAnalise) -> list[tuple[str, int]]:
    """Retorna os 4 critérios da nota para exibição (reais do modelo ou fallback legado)."""
    if r.criterios is not None:
        return [
            ("Requisitos obrigatórios (50%)", r.criterios.requisitos_obrigatorios),
            ("Requisitos desejáveis (20%)", r.criterios.requisitos_desejaveis),
            ("Senioridade e experiência (20%)", r.criterios.senioridade),
            ("Estrutura e leitura ATS (10%)", r.criterios.estrutura_ats),
        ]
    abrangencia, estrutura, clareza = calcular_subnotas(r)
    return [
        ("Abrangência de requisitos", abrangencia),
        ("Estrutura e leitura", estrutura),
        ("Clareza e senioridade", clareza),
    ]


def calcular_subnotas(r: ResultadoAnalise) -> tuple[int, int, int]:
    if r.criterios is not None:
        return (
            r.criterios.requisitos_obrigatorios,
            r.criterios.estrutura_ats,
            r.criterios.senioridade,
        )
    total_kw = max(1, len(r.palavras_chave_encontradas) + len(r.palavras_chave_ausentes))
    taxa_kw = len(r.palavras_chave_encontradas) / total_kw
    base = r.nota_compatibilidade

    abrangencia = min(100, max(25, round(base * 0.65 + (taxa_kw * 100) * 0.40)))
    estrutura = min(100, max(35, round(base * 0.98)))
    clareza = min(100, max(30, round(base * 0.90)))
    return abrangencia, estrutura, clareza
