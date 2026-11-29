"""Lógica de análise: monta o prompt, chama o Gemini e valida a resposta."""
import os
import re

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError, field_validator

from src.prompts import PROMPT_USUARIO, SYSTEM_PROMPT

DEFAULT_MODEL = "gemini-2.5-flash"
MAX_CHARS = 15_000  # limite por texto, para controlar custo e tamanho do prompt


class ConfigError(Exception):
    """Configuração ausente (ex.: chave de API)."""


class AnaliseError(Exception):
    """Falha ao analisar (entrada inválida, erro da API ou resposta fora do formato)."""


class Melhoria(BaseModel):
    trecho_original: str = Field(description="Trecho do currículo que pode melhorar")
    sugestao: str = Field(description="Reescrita sugerida, sem inventar fatos")
    motivo: str = Field(description="Por que a mudança aproxima o currículo da vaga")


class ResultadoAnalise(BaseModel):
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

    @field_validator("nota_compatibilidade")
    @classmethod
    def limitar_nota(cls, v: int) -> int:
        return max(0, min(100, v))


def criar_cliente(api_key: str | None = None) -> genai.Client:
    chave = api_key or os.getenv("GEMINI_API_KEY")
    if not chave:
        raise ConfigError(
            "Chave da API não encontrada. Defina GEMINI_API_KEY no arquivo .env "
            "ou informe na barra lateral."
        )
    return genai.Client(api_key=chave)


def montar_prompt(curriculo: str, vaga: str) -> str:
    return PROMPT_USUARIO.format(curriculo=curriculo[:MAX_CHARS], vaga=vaga[:MAX_CHARS])


def parse_resposta(texto: str) -> ResultadoAnalise:
    """Converte o JSON devolvido pelo modelo em um objeto validado."""
    limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texto or "").strip())
    try:
        return ResultadoAnalise.model_validate_json(limpo)
    except (ValidationError, ValueError) as e:
        raise AnaliseError(
            "O modelo devolveu uma resposta fora do formato esperado. Tente novamente."
        ) from e


def analisar(curriculo: str, vaga: str, cliente, modelo: str | None = None) -> ResultadoAnalise:
    if len(curriculo.strip()) < 50:
        raise AnaliseError("O currículo está muito curto. Envie o PDF ou cole o texto completo.")
    if len(vaga.strip()) < 30:
        raise AnaliseError("A descrição da vaga está muito curta. Cole o texto completo da vaga.")

    try:
        resposta = cliente.models.generate_content(
            model=modelo or os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
            contents=montar_prompt(curriculo, vaga),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=ResultadoAnalise,
                temperature=0.2,  # baixa: queremos análises consistentes
            ),
        )
    except Exception as e:  # erros de rede, cota, chave inválida, modelo inexistente...
        raise AnaliseError(f"Falha ao chamar o modelo: {e}") from e

    return parse_resposta(resposta.text)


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
        f"**{n}. Trecho original:** {m.trecho_original}\n\n"
        f"**Sugestão:** {m.sugestao}\n\n**Motivo:** {m.motivo}"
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
    )
