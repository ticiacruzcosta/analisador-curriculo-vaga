"""Extração de texto de currículos em PDF."""
from pypdf import PdfReader
from pypdf.errors import PyPdfError


class PDFError(Exception):
    """Erro ao ler o PDF."""


def extrair_texto_pdf(arquivo) -> str:
    """Recebe um caminho ou um arquivo aberto (ex.: upload do Streamlit) e devolve o texto."""
    try:
        leitor = PdfReader(arquivo)
        paginas = [(p.extract_text() or "") for p in leitor.pages]
    except (PyPdfError, ValueError, OSError) as e:
        raise PDFError(f"Não consegui ler o PDF: {e}") from e

    texto = "\n".join(paginas).strip()
    if not texto:
        raise PDFError(
            "O PDF não tem texto selecionável (pode ser um documento escaneado/imagem). "
            "Cole o texto do currículo manualmente."
        )
    return texto
