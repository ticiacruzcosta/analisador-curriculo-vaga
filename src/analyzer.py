import hashlib
import logging
import os
import re
import time
from collections import OrderedDict
from collections.abc import Callable

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError, field_validator

from src.prompts import IDIOMAS, PROMPT_USUARIO, montar_system_prompt

logger = logging.getLogger(__name__)

MAX_TENTATIVAS = 3
ESPERA_BASE_SEGUNDOS = 1.0
CACHE_MAX_ITENS = 32
_CACHE: OrderedDict[str, "ResultadoAnalise"] = OrderedDict()
_MARCADORES_TRANSITORIOS = ("429", "500", "503", "504", "unavailable", "resource_exhausted", "timed out", "timeout")

DEFAULT_MODEL = "gemini-2.5-flash"
MAX_CHARS = 15_000
SCHEMA_VERSION = 2
_MODELO_REGEX = re.compile(r"^[a-zA-Z0-9._/-]{3,64}$")

_REGEX_CPF_FORMATADO = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_REGEX_CPF_ROTULADO = re.compile(r"(?i)(\bcpf\s*[:\-]?\s*)\d{11}\b")
_REGEX_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_REGEX_TELEFONE_BR = re.compile(r"(?:(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)(?:9\s*)?\d{4}\s*[-.\s]\s*\d{4})\b")


class ConfigError(Exception):
    pass


class AnaliseError(Exception):
    pass


class Melhoria(BaseModel):
    trecho_original: str = Field(description="Trecho do currículo que pode melhorar")
    sugestao: str = Field(description="Reescrita sugerida, sem inventar fatos")
    motivo: str = Field(description="Por que a mudança aproxima o currículo da vaga")


class ResultadoAnalise(BaseModel):
    schema_version: int = Field(default=SCHEMA_VERSION)
    nota_compatibilidade: int = Field(description="Nota de 0 a 100")
    resumo: str = Field(description="Avaliação geral em 2 a 3 frases")
    pontos_fortes: list[str]
    palavras_chave_encontradas: list[str]
    palavras_chave_ausentes: list[str]
    lacunas: list[str] = Field(description="Requisitos da vaga que o candidato não demonstra")
    melhorias: list[Melhoria]
    resumo_profissional_sugerido: str = Field(
        description="Resumo profissional de 3 a 4 linhas alinhado à vaga, usando só fatos do currículo"
    )
    mensagem_recrutador: str = Field(
        default="",
        description=(
            "Mensagem curta de 3 a 4 linhas para enviar ao recrutador no LinkedIn ou na candidatura, "
            "usando só fatos do currículo"
        ),
    )

    @field_validator("nota_compatibilidade")
    @classmethod
    def limitar_nota(cls, v: int) -> int:
        return max(0, min(100, v))


def criar_cliente(api_key: str | None = None) -> genai.Client:
    chave = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not chave or chave == "cole_sua_chave_aqui":
        raise ConfigError(
            "Para analisar um currículo próprio, informe sua chave de acesso em 'Privacidade e chave de acesso' "
            "ou escolha um dos exemplos prontos acima para testar."
        )
    return genai.Client(api_key=chave)


def mascarar_dados_sensiveis(texto: str) -> tuple[str, list[str]]:
    tipos_ocultados: list[str] = []
    resultado = texto or ""

    if _REGEX_CPF_FORMATADO.search(resultado) or _REGEX_CPF_ROTULADO.search(resultado):
        resultado = _REGEX_CPF_FORMATADO.sub("[CPF OCULTADO]", resultado)
        resultado = _REGEX_CPF_ROTULADO.sub(r"\1[CPF OCULTADO]", resultado)
        tipos_ocultados.append("CPF")

    if _REGEX_EMAIL.search(resultado):
        resultado = _REGEX_EMAIL.sub("[EMAIL OCULTADO]", resultado)
        tipos_ocultados.append("e-mail")

    if _REGEX_TELEFONE_BR.search(resultado):
        resultado = _REGEX_TELEFONE_BR.sub("[TELEFONE OCULTADO]", resultado)
        tipos_ocultados.append("telefone")

    return resultado, tipos_ocultados


def sanitizar_entrada_prompt(texto: str) -> str:
    limpo = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", texto or "")
    limpo = re.sub(r"</?\s*(curriculo|vaga)\s*>", r"[\1]", limpo, flags=re.IGNORECASE)
    return limpo[:MAX_CHARS]


def montar_prompt(curriculo: str, vaga: str) -> str:
    cv_seguro = sanitizar_entrada_prompt(curriculo)
    vaga_segura = sanitizar_entrada_prompt(vaga)
    return PROMPT_USUARIO.format(curriculo=cv_seguro, vaga=vaga_segura)


def gerar_hash_analise(curriculo: str, vaga: str, modelo: str, idioma: str = "pt") -> str:
    payload = (
        f"{SCHEMA_VERSION}||{modelo.strip()}||{idioma}||{curriculo.strip()[:MAX_CHARS]}||{vaga.strip()[:MAX_CHARS]}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def traduzir_erro_api(erro: Exception) -> str:
    bruto = str(erro)
    baixo = bruto.lower()

    if "api_key_invalid" in baixo or "api key not valid" in baixo or "401" in baixo or "403" in baixo:
        return (
            "A chave da API Gemini informada é inválida ou não tem permissão. "
            "Verifique a chave na barra lateral ou no arquivo .env."
        )
    if "resource_exhausted" in baixo or "quota" in baixo or "429" in baixo:
        return (
            "Limite de requisições da API Gemini atingido (cota excedida). Aguarde alguns instantes e tente novamente."
        )
    if "not_found" in baixo or "404" in baixo or "is not found for api version" in baixo:
        return (
            "O modelo configurado não foi encontrado na API do Gemini. "
            "Confira o nome do modelo na barra lateral (ex.: gemini-2.5-flash)."
        )
    if "timed out" in baixo or "timeout" in baixo or "connection" in baixo:
        return "Falha de conexão com a API do Gemini. Verifique sua internet e tente novamente."

    if "{" in bruto or "traceback" in baixo or "http" in baixo:
        return "Não foi possível concluir a chamada ao modelo de IA no momento. Tente novamente em instantes."

    return f"Falha ao chamar o modelo: {bruto}"


def parse_resposta(texto: str) -> ResultadoAnalise:
    limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texto or "").strip())
    try:
        return ResultadoAnalise.model_validate_json(limpo)
    except (ValidationError, ValueError) as e:
        raise AnaliseError("O modelo devolveu uma resposta fora do formato esperado. Tente novamente.") from e


def limpar_cache() -> None:
    _CACHE.clear()


def erro_transitorio(erro: Exception) -> bool:
    """Indica se vale a pena tentar de novo (limite de cota, indisponibilidade, timeout)."""
    baixo = str(erro).lower()
    return any(m in baixo for m in _MARCADORES_TRANSITORIOS)


def _chamar_com_retry(chamada: Callable, dormir: Callable[[float], None] = time.sleep):
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            return chamada()
        except Exception as e:
            if tentativa == MAX_TENTATIVAS or not erro_transitorio(e):
                raise
            espera = ESPERA_BASE_SEGUNDOS * 2 ** (tentativa - 1)
            logger.warning(
                "Falha transitória na API (tentativa %d/%d); nova tentativa em %.1fs", tentativa, MAX_TENTATIVAS, espera
            )
            dormir(espera)


def analisar(
    curriculo: str,
    vaga: str,
    cliente,
    modelo: str | None = None,
    idioma: str = "pt",
    usar_cache: bool = True,
    dormir: Callable[[float], None] = time.sleep,
) -> ResultadoAnalise:
    if len(curriculo.strip()) < 50:
        raise AnaliseError("O currículo está muito curto. Envie o PDF ou cole o texto completo.")
    if len(vaga.strip()) < 30:
        raise AnaliseError("A descrição da vaga está muito curta. Cole o texto completo da vaga.")

    modelo_escolhido = (modelo or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip()
    if not _MODELO_REGEX.match(modelo_escolhido):
        raise ConfigError(
            "Nome de modelo inválido. Use apenas letras, números, pontos e hífens (ex.: gemini-2.5-flash)."
        )

    if idioma not in IDIOMAS:
        raise ConfigError(f"Idioma não suportado: {idioma}. Use um destes: {', '.join(IDIOMAS)}.")

    chave = gerar_hash_analise(curriculo, vaga, modelo_escolhido, idioma)
    if usar_cache and chave in _CACHE:
        _CACHE.move_to_end(chave)
        logger.info("Análise servida do cache")
        return _CACHE[chave]

    inicio = time.perf_counter()
    try:
        resposta = _chamar_com_retry(
            lambda: cliente.models.generate_content(
                model=modelo_escolhido,
                contents=montar_prompt(curriculo, vaga),
                config=types.GenerateContentConfig(
                    system_instruction=montar_system_prompt(idioma),
                    response_mime_type="application/json",
                    response_schema=ResultadoAnalise,
                    temperature=0.2,
                ),
            ),
            dormir,
        )
    except Exception as e:
        logger.error("Falha ao chamar o modelo %s: %s", modelo_escolhido, type(e).__name__)
        raise AnaliseError(traduzir_erro_api(e)) from e

    resultado = parse_resposta(resposta.text)
    logger.info(
        "Análise concluída em %.2fs (modelo=%s, nota=%d)",
        time.perf_counter() - inicio,
        modelo_escolhido,
        resultado.nota_compatibilidade,
    )

    if usar_cache:
        _CACHE[chave] = resultado
        while len(_CACHE) > CACHE_MAX_ITENS:
            _CACHE.popitem(last=False)
    return resultado


def faixa_nota(nota: int) -> str:
    if nota >= 75:
        return "Alta compatibilidade"
    if nota >= 50:
        return "Compatibilidade média"
    return "Baixa compatibilidade"


def resultado_para_markdown(r: ResultadoAnalise) -> str:
    def lista(itens):
        return "\n".join(f"- {i}" for i in itens) or "- (nenhum)"

    melhorias = "\n\n".join(
        f"**{n}. Trecho original:** {m.trecho_original}\n\n**Sugestão:** {m.sugestao}\n\n**Motivo:** {m.motivo}"
        for n, m in enumerate(r.melhorias, 1)
    )
    return (
        f"# Análise de currículo x vaga\n\n"
        f"**Nota:** {r.nota_compatibilidade}/100 ({faixa_nota(r.nota_compatibilidade)})\n\n"
        f"{r.resumo}\n\n"
        f"## Pontos fortes\n{lista(r.pontos_fortes)}\n\n"
        f"## Palavras-chave encontradas\n{lista(r.palavras_chave_encontradas)}\n\n"
        f"## Palavras-chave ausentes\n{lista(r.palavras_chave_ausentes)}\n\n"
        f"## Lacunas\n{lista(r.lacunas)}\n\n"
        f"## Melhorias sugeridas\n{melhorias or '- (nenhuma)'}\n\n"
        f"## Resumo profissional sugerido\n{r.resumo_profissional_sugerido}\n"
        + (f"\n## Mensagem para o recrutador\n{r.mensagem_recrutador}\n" if r.mensagem_recrutador else "")
    )
