import io
import zipfile

import pytest
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter

from src.pdf_utils import (
    MAX_PDF_BYTES,
    MAX_PDF_PAGES,
    PDFError,
    extrair_texto_arquivo,
    extrair_texto_docx,
    extrair_texto_pdf,
)


def _criar_pdf_com_paginas(textos: list[str]) -> io.BytesIO:
    pdf = FPDF()
    for t in textos:
        pdf.add_page()
        if t:
            pdf.set_font("Helvetica", size=12)
            pdf.cell(0, 10, t)
    buf = io.BytesIO(bytes(pdf.output()))
    buf.name = "curriculo.pdf"
    return buf


def test_extrair_texto_pdf_valido():
    buf = _criar_pdf_com_paginas(["Maria Silva Python SQL FastAPI"])
    texto = extrair_texto_arquivo(buf)
    assert "Maria Silva" in texto and "FastAPI" in texto


def test_extrair_texto_pdf_escaneado_sem_texto():
    buf = _criar_pdf_com_paginas([""])
    with pytest.raises(PDFError, match="escaneado"):
        extrair_texto_pdf(buf)


def test_extrair_texto_pdf_acima_do_limite_de_paginas():
    buf = _criar_pdf_com_paginas(["Pagina"] * (MAX_PDF_PAGES + 1))
    with pytest.raises(PDFError, match="páginas"):
        extrair_texto_pdf(buf)


def test_extrair_texto_pdf_criptografado():
    original = _criar_pdf_com_paginas(["Texto secreto"])
    leitor = PdfReader(original)
    escritor = PdfWriter()
    for pagina in leitor.pages:
        escritor.add_page(pagina)
    escritor.encrypt("senha123")
    protegido = io.BytesIO()
    escritor.write(protegido)
    protegido.seek(0)
    with pytest.raises(PDFError, match="senha"):
        extrair_texto_pdf(protegido)


def test_docx_sem_document_xml_e_vazio():
    sem_xml = io.BytesIO()
    with zipfile.ZipFile(sem_xml, "w") as zf:
        zf.writestr("outro.txt", "oi")
    sem_xml.seek(0)
    with pytest.raises(PDFError, match="não contém"):
        extrair_texto_docx(sem_xml)

    vazio = io.BytesIO()
    with zipfile.ZipFile(vazio, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p></w:p></w:body></w:document>",
        )
    vazio.seek(0)
    with pytest.raises(PDFError, match="vazio"):
        extrair_texto_docx(vazio)


def test_docx_acima_limite_seguranca_zip_bomb(monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", "x" * 2048)
    buf.seek(0)
    monkeypatch.setattr("src.pdf_utils.MAX_DOCX_XML_BYTES", 512)
    with pytest.raises(PDFError, match="limite de segurança"):
        extrair_texto_docx(buf)


def test_txt_acima_de_5mb():
    grande = io.BytesIO(b"a" * (MAX_PDF_BYTES + 10))
    grande.name = "cv.txt"
    with pytest.raises(PDFError, match="5 MB"):
        extrair_texto_arquivo(grande)
