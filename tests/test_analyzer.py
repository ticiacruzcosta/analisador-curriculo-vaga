import json

import pytest

from src.analyzer import (
    AnaliseError,
    analisar,
    montar_prompt,
    parse_resposta,
    resultado_para_markdown,
)

CV = "Maria Silva. Desenvolvedora Python com 2 anos de experiência em APIs REST e SQL. " * 2
VAGA = "Vaga de Desenvolvedor Python Júnior. Requisitos: Python, Django, SQL e Git."

RESPOSTA = {
    "nota_compatibilidade": 72,
    "resumo": "Boa base em Python, falta Django.",
    "pontos_fortes": ["Python", "SQL"],
    "palavras_chave_encontradas": ["Python", "SQL"],
    "palavras_chave_ausentes": ["Django", "Git"],
    "lacunas": ["Não demonstra experiência com Django"],
    "melhorias": [
        {"trecho_original": "APIs REST", "sugestao": "Desenvolvi APIs REST em Python", "motivo": "Mais claro"}
    ],
    "resumo_profissional_sugerido": "Desenvolvedora Python com foco em APIs.",
}


class _Resp:
    def __init__(self, text):
        self.text = text


class _Models:
    def __init__(self, text):
        self.text, self.chamadas = text, []

    def generate_content(self, **kwargs):
        self.chamadas.append(kwargs)
        return _Resp(self.text)


class ClienteFalso:
    def __init__(self, text):
        self.models = _Models(text)


def test_parse_json_valido():
    r = parse_resposta(json.dumps(RESPOSTA))
    assert r.nota_compatibilidade == 72
    assert r.palavras_chave_ausentes == ["Django", "Git"]


def test_parse_json_com_cercas_markdown():
    r = parse_resposta("```json\n" + json.dumps(RESPOSTA) + "\n```")
    assert r.melhorias[0].trecho_original == "APIs REST"


@pytest.mark.parametrize("nota,esperado", [(150, 100), (-5, 0)])
def test_nota_e_limitada_entre_0_e_100(nota, esperado):
    r = parse_resposta(json.dumps({**RESPOSTA, "nota_compatibilidade": nota}))
    assert r.nota_compatibilidade == esperado


@pytest.mark.parametrize("texto", ["isso não é json", "", '{"nota_compatibilidade": 80}'])
def test_resposta_invalida_levanta_erro(texto):
    with pytest.raises(AnaliseError):
        parse_resposta(texto)


def test_analisar_envia_curriculo_e_vaga_delimitados():
    cliente = ClienteFalso(json.dumps(RESPOSTA))
    r = analisar(CV, VAGA, cliente, modelo="modelo-teste")
    chamada = cliente.models.chamadas[0]
    assert chamada["model"] == "modelo-teste"
    assert "<curriculo>" in chamada["contents"] and "Maria Silva" in chamada["contents"]
    assert "<vaga>" in chamada["contents"] and "Django" in chamada["contents"]
    assert r.nota_compatibilidade == 72


def test_entradas_curtas_sao_rejeitadas():
    cliente = ClienteFalso(json.dumps(RESPOSTA))
    with pytest.raises(AnaliseError):
        analisar("curto", VAGA, cliente)
    with pytest.raises(AnaliseError):
        analisar(CV, "curta", cliente)
    assert cliente.models.chamadas == []  # nem chegou a chamar a API


def test_erro_da_api_vira_analise_error():
    class Quebrado:
        class models:
            @staticmethod
            def generate_content(**_):
                raise RuntimeError("cota excedida")

    with pytest.raises(AnaliseError, match="cota excedida"):
        analisar(CV, VAGA, Quebrado())


def test_prompt_trunca_textos_enormes():
    assert len(montar_prompt("a" * 100_000, "b" * 100_000)) < 40_000


def test_markdown_contem_nota_e_secoes():
    md = resultado_para_markdown(parse_resposta(json.dumps(RESPOSTA)))
    assert "72/100" in md and "Palavras-chave ausentes" in md and "Django" in md
