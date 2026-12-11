"""API REST (FastAPI) que expõe o mesmo núcleo de análise usado pela interface Streamlit."""

import logging
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field

from src.analyzer import (
    DEFAULT_MODEL,
    AnaliseError,
    ConfigError,
    ResultadoAnalise,
    analisar,
    criar_cliente,
    mascarar_dados_sensiveis,
)
from src.prompts import IDIOMAS

logger = logging.getLogger("api")

LIMITE_REQUISICOES = 10
JANELA_SEGUNDOS = 60

app = FastAPI(
    title="Analisador de Currículo x Vaga",
    description="Compara um currículo com a descrição de uma vaga usando o Google Gemini.",
    version="1.0.0",
)

_requisicoes: dict[str, deque[float]] = defaultdict(deque)


class PedidoAnalise(BaseModel):
    curriculo: str = Field(min_length=50, max_length=50_000)
    vaga: str = Field(min_length=30, max_length=50_000)
    idioma: str = Field(default="pt", description=f"Um de: {', '.join(IDIOMAS)}")
    ocultar_dados_pessoais: bool = True


class RespostaAnalise(BaseModel):
    resultado: ResultadoAnalise
    dados_ocultados: list[str]


def _checar_limite(ip: str, agora: float | None = None) -> None:
    agora = time.monotonic() if agora is None else agora
    fila = _requisicoes[ip]
    while fila and agora - fila[0] > JANELA_SEGUNDOS:
        fila.popleft()
    if len(fila) >= LIMITE_REQUISICOES:
        raise HTTPException(status_code=429, detail="Muitas requisições. Aguarde um minuto e tente novamente.")
    fila.append(agora)


@app.middleware("http")
async def registrar_requisicao(request: Request, call_next):
    inicio = time.perf_counter()
    resposta = await call_next(request)
    logger.info(
        "%s %s -> %d em %.0f ms",
        request.method,
        request.url.path,
        resposta.status_code,
        (time.perf_counter() - inicio) * 1000,
    )
    return resposta


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "modelo_padrao": DEFAULT_MODEL}


@app.post("/analisar", response_model=RespostaAnalise)
def analisar_endpoint(
    pedido: PedidoAnalise,
    request: Request,
    x_gemini_key: str | None = Header(
        default=None, description="Chave Gemini do usuário (opcional se houver no servidor)"
    ),
) -> RespostaAnalise:
    _checar_limite(request.client.host if request.client else "desconhecido")
    if pedido.idioma not in IDIOMAS:
        raise HTTPException(status_code=422, detail=f"Idioma inválido. Use um de: {', '.join(IDIOMAS)}.")

    curriculo, ocultados = (
        mascarar_dados_sensiveis(pedido.curriculo) if pedido.ocultar_dados_pessoais else (pedido.curriculo, [])
    )
    try:
        cliente = criar_cliente(x_gemini_key)
        resultado = analisar(curriculo, pedido.vaga, cliente, idioma=pedido.idioma)
    except ConfigError as e:
        raise HTTPException(status_code=401, detail=str(e)) from e
    except AnaliseError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    return RespostaAnalise(resultado=resultado, dados_ocultados=ocultados)
