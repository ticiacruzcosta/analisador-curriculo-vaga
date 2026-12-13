"""Exportação do resultado da análise em PDF (fpdf2, fontes padrão)."""

from fpdf import FPDF

from src.analyzer import ResultadoAnalise, faixa_nota

_SUBSTITUICOES = {"●": "-", "·": "-", "—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "•": "-"}


def _latin1(texto: str) -> str:
    for origem, destino in _SUBSTITUICOES.items():
        texto = texto.replace(origem, destino)
    return texto.encode("latin-1", errors="replace").decode("latin-1")


def resultado_para_pdf(r: ResultadoAnalise) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    largura = pdf.w - pdf.l_margin - pdf.r_margin

    def titulo(texto: str) -> None:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(194, 77, 20)
        pdf.multi_cell(largura, 7, _latin1(texto), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(34, 32, 30)

    def paragrafo(texto: str) -> None:
        pdf.set_font("Helvetica", "", 10.5)
        pdf.multi_cell(largura, 5.5, _latin1(texto), new_x="LMARGIN", new_y="NEXT")

    def lista(itens: list[str]) -> None:
        for item in itens or ["(nenhum)"]:
            paragrafo(f"- {item}")

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, _latin1("Análise de currículo x vaga"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        _latin1(f"Nota: {r.nota_compatibilidade}/100 - {faixa_nota(r.nota_compatibilidade)}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    paragrafo(r.resumo)

    if r.criterios is not None:
        titulo("Critérios da nota")
        lista(
            [
                f"Requisitos obrigatórios (50%): {r.criterios.requisitos_obrigatorios}/100",
                f"Requisitos desejáveis (20%): {r.criterios.requisitos_desejaveis}/100",
                f"Senioridade e experiência (20%): {r.criterios.senioridade}/100",
                f"Estrutura e legibilidade ATS (10%): {r.criterios.estrutura_ats}/100",
            ]
        )

    titulo("Pontos fortes")
    lista(r.pontos_fortes)
    titulo("Palavras-chave encontradas")
    paragrafo(", ".join(r.palavras_chave_encontradas) or "(nenhuma)")
    titulo("Palavras-chave ausentes")
    paragrafo(", ".join(r.palavras_chave_ausentes) or "(nenhuma)")
    titulo("Lacunas")
    lista(r.lacunas)

    titulo("Melhorias sugeridas")
    for n, m in enumerate(r.melhorias, 1):
        paragrafo(f"{n}. Trecho original: {m.trecho_original}")
        paragrafo(f"   Sugestão: {m.sugestao}")
        paragrafo(f"   Motivo: {m.motivo}")
        pdf.ln(1)

    titulo("Resumo profissional sugerido")
    paragrafo(r.resumo_profissional_sugerido)
    if r.mensagem_recrutador:
        titulo("Mensagem para o recrutador")
        paragrafo(r.mensagem_recrutador)

    return bytes(pdf.output())
