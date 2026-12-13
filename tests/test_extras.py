import io
import json

import pytest

from src.analyzer import AnaliseError, ConfigError, analisar, erro_transitorio, parse_resposta
from src.destaque import calcular_subnotas, destacar_termos_no_texto
from src.exemplos import EXEMPLOS
from src.historico import limpar_historico, listar_analises, salvar_analise
from src.pdf_utils import PDFError, extrair_texto_arquivo, extrair_texto_pdf
from src.prompts import montar_system_prompt
from src.ranking import ranking_vagas
from src.relatorio_pdf import resultado_para_pdf
from tests.test_analyzer import CV, RESPOSTA, VAGA, ClienteFalso


def _resultado(**extra):
    return parse_resposta(json.dumps({**RESPOSTA, **extra}))


class ClienteFlaky:
    """Falha com erro transitório N vezes e depois responde."""

    def __init__(self, falhas, erro="503 UNAVAILABLE"):
        self.falhas, self.erro, self.chamadas = falhas, erro, 0
        self.models = self

    def generate_content(self, **_):
        self.chamadas += 1
        if self.chamadas <= self.falhas:
            raise RuntimeError(self.erro)
        return type("R", (), {"text": json.dumps(RESPOSTA)})()


# --- retry, cache e idioma -------------------------------------------------


def test_retry_recupera_de_erro_transitorio():
    cliente = ClienteFlaky(falhas=2)
    esperas: list[float] = []
    r = analisar(CV, VAGA, cliente, dormir=esperas.append)
    assert r.nota_compatibilidade == 72
    assert cliente.chamadas == 3
    assert esperas == [1.0, 2.0]  # backoff exponencial


def test_retry_desiste_apos_limite_de_tentativas():
    cliente = ClienteFlaky(falhas=10)
    with pytest.raises(AnaliseError):
        analisar(CV, VAGA, cliente, dormir=lambda _: None)
    assert cliente.chamadas == 3


def test_erro_permanente_nao_e_repetido():
    cliente = ClienteFlaky(falhas=10, erro="400 API key not valid")
    with pytest.raises(AnaliseError, match="inválida"):
        analisar(CV, VAGA, cliente, dormir=lambda _: None)
    assert cliente.chamadas == 1


@pytest.mark.parametrize("msg,esperado", [("429 quota", True), ("deadline timed out", True), ("400 bad", False)])
def test_erro_transitorio(msg, esperado):
    assert erro_transitorio(RuntimeError(msg)) is esperado


def test_cache_evita_segunda_chamada():
    cliente = ClienteFalso(json.dumps(RESPOSTA))
    analisar(CV, VAGA, cliente, modelo="m-teste")
    analisar(CV, VAGA, cliente, modelo="m-teste")
    assert len(cliente.models.chamadas) == 1


def test_cache_pode_ser_desligado_e_respeita_idioma():
    cliente = ClienteFalso(json.dumps(RESPOSTA))
    analisar(CV, VAGA, cliente, modelo="m-teste", usar_cache=False)
    analisar(CV, VAGA, cliente, modelo="m-teste", usar_cache=False)
    analisar(CV, VAGA, cliente, modelo="m-teste", idioma="en")
    assert len(cliente.models.chamadas) == 3
    assert "inglês" in cliente.models.chamadas[-1]["config"].system_instruction


def test_idioma_invalido():
    with pytest.raises(ConfigError):
        analisar(CV, VAGA, ClienteFalso("{}"), idioma="xx")


def test_system_prompt_por_idioma():
    assert "português do Brasil" in montar_system_prompt("pt")
    assert "{idioma}" not in montar_system_prompt("en")


# --- destaque e subnotas ---------------------------------------------------


def test_destacar_termos_escapa_html_e_marca_termos():
    saida = destacar_termos_no_texto("Python <script>x</script> e SQL", ["Python"], ["SQL"])
    assert '<span class="kw-match">Python</span>' in saida
    assert '<span class="kw-missing">SQL</span>' in saida
    assert "<script>" not in saida


def test_subnotas_ficam_entre_0_e_100():
    for exemplo in EXEMPLOS.values():
        for valor in calcular_subnotas(exemplo["resultado"]):
            assert 0 <= valor <= 100


def test_exemplos_tem_estrutura_completa():
    assert len(EXEMPLOS) >= 3
    for dados in EXEMPLOS.values():
        assert {"cv", "vaga", "resultado"} <= dados.keys()


# --- pdf_utils -------------------------------------------------------------


def test_pdf_invalido_gera_erro_amigavel():
    with pytest.raises(PDFError):
        extrair_texto_pdf(io.BytesIO(b"isso nao e um pdf"))


def test_txt_vazio_e_valido():
    vazio = io.BytesIO(b"   ")
    vazio.name = "cv.txt"
    with pytest.raises(PDFError, match="vazio"):
        extrair_texto_arquivo(vazio)
    cheio = io.BytesIO("Experiência em Python".encode())
    cheio.name = "cv.txt"
    assert "Python" in extrair_texto_arquivo(cheio)


def test_docx_corrompido():
    ruim = io.BytesIO(b"nao e zip")
    ruim.name = "cv.docx"
    with pytest.raises(PDFError):
        extrair_texto_arquivo(ruim)


# --- histórico -------------------------------------------------------------


def test_historico_salva_lista_e_limpa(tmp_path):
    banco = tmp_path / "h.db"
    assert listar_analises(caminho=banco) == []
    id1 = salvar_analise(_resultado(nota_compatibilidade=40), "Vaga A", banco)
    salvar_analise(_resultado(nota_compatibilidade=80), "", banco)
    registros = listar_analises(caminho=banco)
    assert [r.nota for r in registros] == [80, 40]  # mais recente primeiro
    assert registros[0].rotulo == "Sem rótulo"
    antigo = next(r for r in registros if r.id == id1)
    assert antigo.resultado(banco).nota_compatibilidade == 40
    limpar_historico(banco)
    assert listar_analises(caminho=banco) == []


def test_historico_ativo_so_com_variavel(monkeypatch):
    from src.historico import historico_ativo

    monkeypatch.delenv("HISTORICO_LOCAL", raising=False)
    assert not historico_ativo()
    monkeypatch.setenv("HISTORICO_LOCAL", "1")
    assert historico_ativo()


# --- PDF do relatório e ranking -------------------------------------------


def test_relatorio_pdf_gera_arquivo_valido():
    pdf = resultado_para_pdf(_resultado(mensagem_recrutador="Olá — tudo bem? ●"))
    assert pdf.startswith(b"%PDF") and len(pdf) > 1000


def test_ranking_ordena_por_nota_e_tolera_falhas():
    class ClientePorVaga:
        def __init__(self):
            self.models = self

        def generate_content(self, **kw):
            if "ruim" in kw["contents"]:
                raise RuntimeError("400 falha permanente")
            nota = 90 if "otima" in kw["contents"] else 30
            return type("R", (), {"text": json.dumps({**RESPOSTA, "nota_compatibilidade": nota})})()

    vagas = {
        "baixa": VAGA + " baixa",
        "otima": VAGA + " otima",
        "falha": VAGA + " ruim",
    }
    itens = ranking_vagas(CV, vagas, ClientePorVaga(), "m-teste")
    assert [i.rotulo for i in itens] == ["otima", "baixa", "falha"]
    assert itens[-1].resultado is None and itens[-1].erro


def test_criterios_reais_calculam_nota_ponderada_deterministica():
    from src.analyzer import CriteriosNota, RespostaLLM, obter_estatisticas_cache
    from src.destaque import obter_criterios_exibicao

    criterios = CriteriosNota(
        requisitos_obrigatorios=80,  # 40
        requisitos_desejaveis=50,  # 10
        senioridade=100,  # 20
        estrutura_ats=100,  # 10  => total 80
    )

    class ProvedorCustom:
        def gerar_json(self, *, modelo, prompt_usuario, system_prompt, schema):
            payload = {**RESPOSTA, "nota_compatibilidade": 12, "criterios": criterios.model_dump()}
            return RespostaLLM(texto=json.dumps(payload), tokens_entrada=120, tokens_saida=80)

    r = analisar(CV, VAGA, ProvedorCustom(), modelo="custom-1")
    assert r.nota_compatibilidade == 80
    assert len(obter_criterios_exibicao(r)) == 4
    stats = obter_estatisticas_cache()
    assert stats["misses"] >= 1 and stats["itens"] >= 1
