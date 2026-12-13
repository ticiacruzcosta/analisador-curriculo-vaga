"""API REST (FastAPI) que expõe o mesmo núcleo de análise usado pela interface Streamlit."""

import io
import json
import logging
import os
import threading
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.analyzer import (
    DEFAULT_MODEL,
    AnaliseError,
    ConfigError,
    ResultadoAnalise,
    analisar,
    criar_cliente,
    mascarar_dados_sensiveis,
    obter_estatisticas_cache,
    resultado_para_markdown,
)
from src.exemplos import EXEMPLOS
from src.pdf_utils import MAX_PDF_BYTES, PDFError, extrair_texto_arquivo
from src.prompts import IDIOMAS
from src.ranking import ranking_vagas
from src.relatorio_pdf import resultado_para_pdf
from src.vaga_url import VagaURLError, buscar_texto_vaga

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

logger = logging.getLogger("api")

LIMITE_REQUISICOES = 10
JANELA_SEGUNDOS = 60
MAX_IPS_EM_MEMORIA = 2_000


class ErroAPI(BaseModel):
    detail: str


class PedidoAnalise(BaseModel):
    curriculo: str = Field(min_length=50, max_length=50_000)
    vaga: str = Field(min_length=30, max_length=50_000)
    idioma: str = Field(default="pt", description=f"Um de: {', '.join(IDIOMAS)}")
    ocultar_dados_pessoais: bool = True


class RespostaAnalise(BaseModel):
    resultado: ResultadoAnalise
    dados_ocultados: list[str]


class PedidoRanking(BaseModel):
    curriculo: str = Field(min_length=50, max_length=50_000)
    vagas: dict[str, str] = Field(min_length=2, max_length=3, description="Mapa rótulo -> texto da vaga (2 a 3 vagas)")
    idioma: str = Field(default="pt", description=f"Um de: {', '.join(IDIOMAS)}")
    ocultar_dados_pessoais: bool = True


class ItemRankingAPI(BaseModel):
    rotulo: str
    resultado: ResultadoAnalise | None = None
    erro: str = ""


class RespostaRanking(BaseModel):
    itens: list[ItemRankingAPI]
    dados_ocultados: list[str]


class PedidoVagaURL(BaseModel):
    url: str = Field(min_length=8, max_length=2_000)


class RespostaVagaURL(BaseModel):
    texto: str


_RESPOSTAS_ERRO: dict[int | str, dict[str, Any]] = {
    401: {"model": ErroAPI, "description": "Chave da API Gemini ausente ou inválida"},
    422: {"model": ErroAPI, "description": "Erro de validação dos dados de entrada"},
    429: {"model": ErroAPI, "description": "Limite de requisições por IP excedido"},
    502: {"model": ErroAPI, "description": "Falha ao processar a análise no modelo de IA"},
}

app = FastAPI(
    title="Analisador de Currículo x Vaga",
    description="Compara um currículo com a descrição de uma vaga usando o Google Gemini.",
    version="2.0.0",
)

_origens_cors = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501").split(",") if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origens_cors,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Gemini-Key", "X-Request-ID"],
)

_RATE_LOCK = threading.Lock()
_requisicoes: dict[str, deque[float]] = defaultdict(deque)


def _obter_ip_cliente(request: Request) -> str:
    if os.getenv("TRUST_PROXY_HEADERS", "").strip() == "1":
        forwarded = request.headers.get("x-forwarded-for", "").strip()
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"


def _limpar_ips_expirados(agora: float) -> None:
    expirados = [ip for ip, fila in _requisicoes.items() if not fila or (agora - fila[-1] > JANELA_SEGUNDOS)]
    for ip in expirados:
        _requisicoes.pop(ip, None)


def _checar_limite(ip: str, agora: float | None = None) -> None:
    agora = time.monotonic() if agora is None else agora
    with _RATE_LOCK:
        if len(_requisicoes) > MAX_IPS_EM_MEMORIA:
            _limpar_ips_expirados(agora)
        fila = _requisicoes[ip]
        while fila and agora - fila[0] > JANELA_SEGUNDOS:
            fila.popleft()
        if len(fila) >= LIMITE_REQUISICOES:
            raise HTTPException(status_code=429, detail="Muitas requisições. Aguarde um minuto e tente novamente.")
        fila.append(agora)


@app.middleware("http")
async def registrar_requisicao(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
    inicio = time.perf_counter()
    resposta = await call_next(request)
    resposta.headers["X-Request-ID"] = request_id
    evento = {
        "event": "http_request",
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status": resposta.status_code,
        "latency_ms": round((time.perf_counter() - inicio) * 1000, 1),
    }
    logger.info(json.dumps(evento, ensure_ascii=False))
    return resposta


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "versao": app.version,
        "modelo_padrao": DEFAULT_MODEL,
        "cache": obter_estatisticas_cache(),
    }


def _executar_analise_texto(
    curriculo_bruto: str,
    vaga: str,
    idioma: str,
    ocultar_dados_pessoais: bool,
    x_gemini_key: str | None,
) -> RespostaAnalise:
    if idioma not in IDIOMAS:
        raise HTTPException(status_code=422, detail=f"Idioma inválido. Use um de: {', '.join(IDIOMAS)}.")

    curriculo, ocultados = (
        mascarar_dados_sensiveis(curriculo_bruto) if ocultar_dados_pessoais else (curriculo_bruto, [])
    )
    try:
        cliente = criar_cliente(x_gemini_key)
        resultado = analisar(curriculo, vaga, cliente, idioma=idioma)
    except ConfigError as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    except AnaliseError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    return RespostaAnalise(resultado=resultado, dados_ocultados=ocultados)


v1 = APIRouter(prefix="/api/v1", tags=["v1"])


@v1.post("/analisar", response_model=RespostaAnalise, responses=_RESPOSTAS_ERRO)
def analisar_v1(
    pedido: PedidoAnalise,
    request: Request,
    x_gemini_key: str | None = Header(
        default=None, description="Chave Gemini do usuário (opcional se houver no servidor)"
    ),
) -> RespostaAnalise:
    _checar_limite(_obter_ip_cliente(request))
    return _executar_analise_texto(
        pedido.curriculo,
        pedido.vaga,
        pedido.idioma,
        pedido.ocultar_dados_pessoais,
        x_gemini_key,
    )


@v1.post("/analisar/arquivo", response_model=RespostaAnalise, responses=_RESPOSTAS_ERRO)
async def analisar_arquivo_v1(
    request: Request,
    arquivo: UploadFile = File(..., description="Currículo em PDF, DOCX ou TXT (até 5 MB)"),  # noqa: B008
    vaga: str = Form(..., min_length=30, max_length=50_000),
    idioma: str = Form(default="pt"),
    ocultar_dados_pessoais: bool = Form(default=True),
    x_gemini_key: str | None = Header(
        default=None, description="Chave Gemini do usuário (opcional se houver no servidor)"
    ),
) -> RespostaAnalise:
    _checar_limite(_obter_ip_cliente(request))
    conteudo = await arquivo.read(MAX_PDF_BYTES + 1)
    if len(conteudo) > MAX_PDF_BYTES:
        raise HTTPException(status_code=422, detail="O arquivo excede o limite de 5 MB.")

    buffer = io.BytesIO(conteudo)
    buffer.name = arquivo.filename or "curriculo.pdf"
    try:
        texto_cv = extrair_texto_arquivo(buffer)
    except PDFError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    return _executar_analise_texto(texto_cv, vaga, idioma, ocultar_dados_pessoais, x_gemini_key)


@v1.post("/ranking", response_model=RespostaRanking, responses=_RESPOSTAS_ERRO)
def ranking_v1(
    pedido: PedidoRanking,
    request: Request,
    x_gemini_key: str | None = Header(
        default=None, description="Chave Gemini do usuário (opcional se houver no servidor)"
    ),
) -> RespostaRanking:
    _checar_limite(_obter_ip_cliente(request))
    if pedido.idioma not in IDIOMAS:
        raise HTTPException(status_code=422, detail=f"Idioma inválido. Use um de: {', '.join(IDIOMAS)}.")

    curriculo, ocultados = (
        mascarar_dados_sensiveis(pedido.curriculo) if pedido.ocultar_dados_pessoais else (pedido.curriculo, [])
    )
    try:
        cliente = criar_cliente(x_gemini_key)
        itens = ranking_vagas(curriculo, pedido.vagas, cliente, idioma=pedido.idioma)
    except ConfigError as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    return RespostaRanking(
        itens=[ItemRankingAPI(rotulo=i.rotulo, resultado=i.resultado, erro=i.erro) for i in itens],
        dados_ocultados=ocultados,
    )


@v1.get("/exemplos")
def listar_exemplos_v1() -> dict[str, dict[str, Any]]:
    """Retorna os exemplos prontos para testar a aplicação sem chave de API."""
    saida: dict[str, dict[str, Any]] = {}
    for area, dados in EXEMPLOS.items():
        resultado = dados["resultado"]
        saida[area] = {
            "cv": dados["cv"],
            "vaga": dados["vaga"],
            "resultado": resultado.model_dump() if isinstance(resultado, ResultadoAnalise) else resultado,
        }
    return saida


@v1.post("/vaga-url", response_model=RespostaVagaURL, responses=_RESPOSTAS_ERRO)
def importar_vaga_url_v1(pedido: PedidoVagaURL, request: Request) -> RespostaVagaURL:
    _checar_limite(_obter_ip_cliente(request))
    try:
        texto = buscar_texto_vaga(pedido.url)
    except VagaURLError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return RespostaVagaURL(texto=texto)


@v1.post("/exportar/pdf")
def exportar_pdf_v1(resultado: ResultadoAnalise) -> Response:
    pdf_bytes = resultado_para_pdf(resultado)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="analise-curriculo.pdf"'},
    )


@v1.post("/exportar/markdown")
def exportar_markdown_v1(resultado: ResultadoAnalise) -> Response:
    md_texto = resultado_para_markdown(resultado)
    return Response(
        content=md_texto.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="analise-curriculo.md"'},
    )


app.include_router(v1)

if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", include_in_schema=False)
def pagina_inicial() -> Response:
    index_html = WEB_DIR / "index.html"
    if index_html.is_file():
        return FileResponse(index_html)
    return Response(content="API Analisador de Currículo x Vaga. Acesse /docs.", media_type="text/plain")


@app.post("/analisar", response_model=RespostaAnalise, include_in_schema=False)
def analisar_endpoint_legado(
    pedido: PedidoAnalise,
    request: Request,
    x_gemini_key: str | None = Header(default=None),
) -> RespostaAnalise:
    """Alias retrocompatível para POST /api/v1/analisar."""
    return analisar_v1(pedido, request, x_gemini_key)
