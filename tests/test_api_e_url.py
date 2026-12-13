import json

import pytest
import requests
from fastapi.testclient import TestClient

import api.main as api_main
from src import vaga_url
from src.vaga_url import VagaURLError, buscar_texto_vaga, html_para_texto, validar_url
from tests.test_analyzer import CV, RESPOSTA, VAGA

# --- vaga_url --------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "",
        "ftp://exemplo.com",
        "javascript:alert(1)",
        "http://127.0.0.1/admin",
        "http://localhost:8501",
        "http://10.0.0.5/x",
    ],
)
def test_validar_url_bloqueia_invalidas_e_privadas(url):
    with pytest.raises(VagaURLError):
        validar_url(url)


def test_validar_url_aceita_publica(monkeypatch):
    monkeypatch.setattr(vaga_url.socket, "getaddrinfo", lambda *_a, **_k: [(2, 1, 6, "", ("93.184.216.34", 0))])
    assert validar_url("https://exemplo.com/vaga") == "https://exemplo.com/vaga"


def test_html_para_texto_remove_scripts():
    texto = html_para_texto("<html><script>evil()</script><body><h1>Vaga</h1><li>Python</li><li>SQL</li></body></html>")
    assert "evil" not in texto and "Python" in texto and texto.splitlines()[0] == "Vaga"


class _Resp:
    def __init__(self, corpo: bytes, redirect=False, status=200):
        self.corpo, self.is_redirect, self.status, self.encoding = corpo, redirect, status, "utf-8"

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError("erro")

    def iter_content(self, chunk_size):
        yield self.corpo


class _Sessao:
    def __init__(self, resp):
        self.resp = resp

    def get(self, *_a, **_k):
        return self.resp


@pytest.fixture
def dns_publico(monkeypatch):
    monkeypatch.setattr(vaga_url.socket, "getaddrinfo", lambda *_a, **_k: [(2, 1, 6, "", ("93.184.216.34", 0))])


def test_buscar_texto_vaga_ok(dns_publico):
    corpo = ("<body><p>" + "Requisitos: Python, Django e SQL. " * 10 + "</p></body>").encode()
    assert "Django" in buscar_texto_vaga("https://x.com/v", _Sessao(_Resp(corpo)))


def test_buscar_texto_vaga_erros(dns_publico):
    with pytest.raises(VagaURLError, match="redireciona"):
        buscar_texto_vaga("https://x.com/v", _Sessao(_Resp(b"", redirect=True)))
    with pytest.raises(VagaURLError, match="Quase não"):
        buscar_texto_vaga("https://x.com/v", _Sessao(_Resp(b"<p>oi</p>")))
    with pytest.raises(VagaURLError, match="Não foi possível abrir"):
        buscar_texto_vaga("https://x.com/v", _Sessao(_Resp(b"x", status=500)))
    with pytest.raises(VagaURLError, match="grande demais"):
        buscar_texto_vaga("https://x.com/v", _Sessao(_Resp(b"a" * 1_100_000)))


# --- API -------------------------------------------------------------------


@pytest.fixture
def cliente_api(monkeypatch):
    api_main._requisicoes.clear()

    class Falso:
        def __init__(self):
            self.models = self

        def generate_content(self, **_):
            return type("R", (), {"text": json.dumps(RESPOSTA)})()

    monkeypatch.setattr(api_main, "criar_cliente", lambda chave=None: Falso())
    return TestClient(api_main.app)


def test_health(cliente_api):
    r = cliente_api.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_analisar_ok_e_mascara_dados(cliente_api):
    cv = CV + " contato: maria@email.com"
    r = cliente_api.post("/analisar", json={"curriculo": cv, "vaga": VAGA})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["resultado"]["nota_compatibilidade"] == 72
    assert corpo["dados_ocultados"] == ["e-mail"]


def test_analisar_valida_entrada(cliente_api):
    assert cliente_api.post("/analisar", json={"curriculo": "curto", "vaga": VAGA}).status_code == 422
    r = cliente_api.post("/analisar", json={"curriculo": CV, "vaga": VAGA, "idioma": "xx"})
    assert r.status_code == 422


def test_analisar_sem_chave_retorna_401(monkeypatch):
    api_main._requisicoes.clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = TestClient(api_main.app).post("/analisar", json={"curriculo": CV, "vaga": VAGA})
    assert r.status_code == 401


def test_rate_limit(cliente_api):
    for _ in range(api_main.LIMITE_REQUISICOES):
        assert cliente_api.post("/analisar", json={"curriculo": CV, "vaga": VAGA}).status_code == 200
    assert cliente_api.post("/analisar", json={"curriculo": CV, "vaga": VAGA}).status_code == 429


def test_api_v1_analisar_e_request_id(cliente_api):
    r = cliente_api.post(
        "/api/v1/analisar",
        json={"curriculo": CV, "vaga": VAGA},
        headers={"X-Request-ID": "req-teste-123"},
    )
    assert r.status_code == 200
    assert r.headers["X-Request-ID"] == "req-teste-123"


def test_api_v1_analisar_arquivo_txt(cliente_api):
    r = cliente_api.post(
        "/api/v1/analisar/arquivo",
        files={"arquivo": ("cv.txt", CV.encode("utf-8"), "text/plain")},
        data={"vaga": VAGA, "idioma": "pt"},
    )
    assert r.status_code == 200
    assert r.json()["resultado"]["nota_compatibilidade"] == 72


def test_api_v1_ranking_e_lgpd(cliente_api):
    cv_pii = CV + " CPF 123.456.789-00"
    r = cliente_api.post(
        "/api/v1/ranking",
        json={"curriculo": cv_pii, "vagas": {"Vaga 1": VAGA, "Vaga 2": VAGA + " Pleno"}},
    )
    assert r.status_code == 200
    corpo = r.json()
    assert len(corpo["itens"]) == 2
    assert "CPF" in corpo["dados_ocultados"]


def test_vaga_url_bloqueia_content_type_binario(dns_publico):
    resp = _Resp(b"%PDF-1.4 ...")
    resp.headers = {"Content-Type": "application/pdf"}
    with pytest.raises(VagaURLError, match="texto/HTML"):
        buscar_texto_vaga("https://x.com/vaga.pdf", _Sessao(resp))


def test_api_client_analisar_e_ranking():
    from src.api_client import analisar_via_api, ranking_via_api

    class _RespHTTP:
        def __init__(self, status_code: int, payload: dict):
            self.status_code = status_code
            self.ok = 200 <= status_code < 300
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    class _SessaoHTTP:
        def post(self, url, **_):
            if url.endswith("/ranking"):
                return _RespHTTP(
                    200,
                    {
                        "itens": [{"rotulo": "V1", "resultado": RESPOSTA, "erro": ""}],
                        "dados_ocultados": ["e-mail"],
                    },
                )
            return _RespHTTP(200, {"resultado": RESPOSTA, "dados_ocultados": ["CPF"]})

    res, ocultados = analisar_via_api("http://api:8000", CV, VAGA, sessao=_SessaoHTTP())
    assert res.nota_compatibilidade == 72 and ocultados == ["CPF"]
    itens, ocultados_r = ranking_via_api("http://api:8000", CV, {"V1": VAGA}, sessao=_SessaoHTTP())
    assert len(itens) == 1 and itens[0].resultado is not None and ocultados_r == ["e-mail"]


def test_frontend_e_endpoints_apoio(cliente_api, monkeypatch):
    r_home = cliente_api.get("/")
    assert r_home.status_code == 200 and "Analisador de Currículo" in r_home.text

    r_ex = cliente_api.get("/api/v1/exemplos")
    assert r_ex.status_code == 200 and "Tecnologia (Python)" in r_ex.json()

    monkeypatch.setattr(api_main, "buscar_texto_vaga", lambda url: "Vaga Python FastAPI SQL " * 5)
    r_url = cliente_api.post("/api/v1/vaga-url", json={"url": "https://exemplo.com/vaga"})
    assert r_url.status_code == 200 and "FastAPI" in r_url.json()["texto"]

    r_pdf = cliente_api.post("/api/v1/exportar/pdf", json=RESPOSTA)
    assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF")

    r_md = cliente_api.post("/api/v1/exportar/markdown", json=RESPOSTA)
    assert r_md.status_code == 200 and "72/100" in r_md.text
