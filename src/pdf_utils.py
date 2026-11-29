"""Extração segura de texto de currículos em PDF com limites contra abuso/DoS."""
from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB: limite seguro para currículos
MAX_PDF_PAGES = 15  # evita travamento por PDFs gigantes


class PDFError(Exception):
    """Erro validado e seguro para exibição ao usuário ao ler o PDF."""


def _obter_tamanho_arquivo(arquivo) -> int | None:
    if hasattr(arquivo, "size") and isinstance(arquivo.size, int):
        return arquivo.size
    if hasattr(arquivo, "seek") and hasattr(arquivo, "tell"):
        try:
            pos_atual = arquivo.tell()
            arquivo.seek(0, 2)
            tamanho = arquivo.tell()
            arquivo.seek(pos_atual)
            return tamanho
        except OSError:
            return None
    return None


def extrair_texto_pdf(arquivo) -> str:
    """Recebe um caminho ou arquivo aberto, valida limites de segurança e extrai o texto."""
    tamanho = _obter_tamanho_arquivo(arquivo)
    if tamanho is not None and tamanho > MAX_PDF_BYTES:
        raise PDFError("O arquivo PDF excede o limite de segurança de 5 MB. Envie um arquivo menor.")

    try:
        leitor = PdfReader(arquivo)
        if getattr(leitor, "is_encrypted", False):
            raise PDFError("O PDF está protegido por senha. Envie um PDF desbloqueado ou cole o texto.")

        if len(leitor.pages) > MAX_PDF_PAGES:
            raise PDFError(
                f"O PDF possui {len(leitor.pages)} páginas (máximo permitido: {MAX_PDF_PAGES}). "
                "Envie apenas o currículo."
            )

        paginas = [(p.extract_text() or "") for p in leitor.pages]
    except PDFError:
        raise
    except (PyPdfError, ValueError, OSError):
        raise PDFError(
            "Não foi possível processar este arquivo PDF. Verifique se o arquivo é válido ou cole o texto manualmente."
        )

    texto = "\n".join(paginas).strip()
    if not texto:
        raise PDFError(
            "O PDF não tem texto selecionável (pode ser um documento escaneado/imagem). "
            "Cole o texto do currículo manualmente."
        )
    return texto
