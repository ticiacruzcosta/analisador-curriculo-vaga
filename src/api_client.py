"""Cliente HTTP opcional para o Streamlit consumir a API FastAPI via API_BASE_URL."""

import os

import requests

from src.analyzer import AnaliseError, ConfigError, ResultadoAnalise
from src.ranking import ItemRanking

TIMEOUT_API_SEGUNDOS = 60


def obter_api_base_url() -> str | None:
    url = os.getenv("API_BASE_URL", "").strip().rstrip("/")
    return url or None


def _headers(api_key: str | None) -> dict[str, str]:
    cabecalhos = {"Content-Type": "application/json"}
    if api_key and api_key.strip():
        cabecalhos["X-Gemini-Key"] = api_key.strip()
    return cabecalhos


def _tratar_erro_http(resposta: requests.Response) -> None:
    if resposta.ok:
        return
    try:
        detalhe = resposta.json().get("detail", resposta.text)
    except ValueError:
        detalhe = resposta.text or f"Erro HTTP {resposta.status_code}"
    if resposta.status_code == 401:
        raise ConfigError(str(detalhe))
    raise AnaliseError(str(detalhe))


def analisar_via_api(
    base_url: str,
    curriculo: str,
    vaga: str,
    idioma: str = "pt",
    ocultar_dados_pessoais: bool = True,
    api_key: str | None = None,
    sessao: requests.Session | None = None,
) -> tuple[ResultadoAnalise, list[str]]:
    cliente = sessao or requests.Session()
    try:
        resposta = cliente.post(
            f"{base_url}/api/v1/analisar",
            json={
                "curriculo": curriculo,
                "vaga": vaga,
                "idioma": idioma,
                "ocultar_dados_pessoais": ocultar_dados_pessoais,
            },
            headers=_headers(api_key),
            timeout=TIMEOUT_API_SEGUNDOS,
        )
    except requests.RequestException as e:
        raise AnaliseError("Não foi possível conectar à API de análise. Tente novamente em instantes.") from e

    _tratar_erro_http(resposta)
    dados = resposta.json()
    return ResultadoAnalise.model_validate(dados["resultado"]), list(dados.get("dados_ocultados", []))


def ranking_via_api(
    base_url: str,
    curriculo: str,
    vagas: dict[str, str],
    idioma: str = "pt",
    ocultar_dados_pessoais: bool = True,
    api_key: str | None = None,
    sessao: requests.Session | None = None,
) -> tuple[list[ItemRanking], list[str]]:
    cliente = sessao or requests.Session()
    try:
        resposta = cliente.post(
            f"{base_url}/api/v1/ranking",
            json={
                "curriculo": curriculo,
                "vagas": vagas,
                "idioma": idioma,
                "ocultar_dados_pessoais": ocultar_dados_pessoais,
            },
            headers=_headers(api_key),
            timeout=TIMEOUT_API_SEGUNDOS,
        )
    except requests.RequestException as e:
        raise AnaliseError("Não foi possível conectar à API de ranking. Tente novamente em instantes.") from e

    _tratar_erro_http(resposta)
    dados = resposta.json()
    itens = [
        ItemRanking(
            rotulo=item["rotulo"],
            resultado=ResultadoAnalise.model_validate(item["resultado"]) if item.get("resultado") else None,
            erro=item.get("erro", ""),
        )
        for item in dados.get("itens", [])
    ]
    return itens, list(dados.get("dados_ocultados", []))
