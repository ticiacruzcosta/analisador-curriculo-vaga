import xml.etree.ElementTree as ET
import zipfile

from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_PDF_PAGES = 15
MAX_DOCX_XML_BYTES = 10 * 1024 * 1024


class PDFError(Exception):
    pass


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
    tamanho = _obter_tamanho_arquivo(arquivo)
    if tamanho is not None and tamanho > MAX_PDF_BYTES:
        raise PDFError("O arquivo excede o limite de 5 MB. Envie um arquivo menor.")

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
    except (PyPdfError, ValueError, OSError) as err:
        raise PDFError(
            "Não foi possível processar este arquivo PDF. Verifique se o arquivo é válido ou cole o texto manualmente."
        ) from err

    texto = "\n".join(paginas).strip()
    if not texto:
        raise PDFError(
            "O PDF não tem texto selecionável (pode ser um documento escaneado/imagem). "
            "Cole o texto do currículo manualmente."
        )
    return texto


def extrair_texto_docx(arquivo) -> str:
    tamanho = _obter_tamanho_arquivo(arquivo)
    if tamanho is not None and tamanho > MAX_PDF_BYTES:
        raise PDFError("O arquivo Word (.docx) excede o limite de 5 MB. Envie um arquivo menor.")

    try:
        with zipfile.ZipFile(arquivo) as docx_zip:
            if "word/document.xml" not in docx_zip.namelist():
                raise PDFError("O arquivo .docx enviado não contém um documento de texto válido.")
            info_xml = docx_zip.getinfo("word/document.xml")
            if info_xml.file_size > MAX_DOCX_XML_BYTES:
                raise PDFError("O conteúdo interno do arquivo Word (.docx) excede o limite de segurança.")
            xml_bytes = docx_zip.read("word/document.xml")

        raiz = ET.fromstring(xml_bytes)
        paragrafos: list[str] = []
        for elem in raiz.iter():
            tag_limpa = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            if tag_limpa == "p":
                trechos = [
                    n.text for n in elem.iter() if (n.tag.split("}")[-1] if "}" in n.tag else n.tag) == "t" and n.text
                ]
                if trechos:
                    paragrafos.append("".join(trechos))

        texto = "\n".join(paragrafos).strip()
    except PDFError:
        raise
    except (zipfile.BadZipFile, ET.ParseError, KeyError, ValueError, OSError) as err:
        raise PDFError("Não foi possível ler o arquivo Word (.docx). Verifique o arquivo ou cole o texto.") from err

    if not texto:
        raise PDFError("O arquivo Word (.docx) está vazio. Cole o texto do currículo manualmente.")
    return texto


def extrair_texto_arquivo(arquivo) -> str:
    nome = (getattr(arquivo, "name", "") or "").lower()
    if nome.endswith(".docx"):
        return extrair_texto_docx(arquivo)
    if nome.endswith(".txt"):
        tamanho = _obter_tamanho_arquivo(arquivo)
        if tamanho is not None and tamanho > MAX_PDF_BYTES:
            raise PDFError("O arquivo de texto excede o limite de 5 MB.")
        try:
            conteudo = arquivo.read()
            if hasattr(arquivo, "seek"):
                arquivo.seek(0)
            texto = (
                conteudo.decode("utf-8", errors="replace").strip()
                if isinstance(conteudo, bytes)
                else str(conteudo).strip()
            )
        except OSError as err:
            raise PDFError("Não foi possível ler o arquivo de texto (.txt).") from err
        if not texto:
            raise PDFError("O arquivo de texto (.txt) está vazio.")
        return texto
    return extrair_texto_pdf(arquivo)
