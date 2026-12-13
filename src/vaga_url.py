"""Extração do texto de uma vaga a partir de uma URL pública.

Protege contra SSRF (bloqueia IPs privados/locais), limita o tamanho da resposta
e aceita apenas http/https. Páginas que exigem login ou renderizam via JavaScript
(ex.: LinkedIn) não funcionam; nesses casos o usuário deve colar o texto.
"""

import ipaddress
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import requests

TIMEOUT_SEGUNDOS = 10
MAX_BYTES = 1_000_000
_TAGS_IGNORADAS = {"script", "style", "noscript", "svg", "head", "nav", "footer", "header"}


class VagaURLError(Exception):
    pass


class _ExtratorTexto(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._ignorar = 0
        self.partes: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in _TAGS_IGNORADAS:
            self._ignorar += 1

    def handle_endtag(self, tag):
        if tag in _TAGS_IGNORADAS and self._ignorar:
            self._ignorar -= 1
        if tag in {"p", "li", "br", "div", "h1", "h2", "h3", "tr"}:
            self.partes.append("\n")

    def handle_data(self, data):
        if not self._ignorar and data.strip():
            self.partes.append(data.strip() + " ")


def html_para_texto(conteudo: str) -> str:
    extrator = _ExtratorTexto()
    extrator.feed(conteudo)
    linhas = [" ".join(linha.split()) for linha in "".join(extrator.partes).splitlines()]
    return "\n".join(linha for linha in linhas if linha)


def validar_url(url: str) -> str:
    analisada = urlparse((url or "").strip())
    if analisada.scheme not in ("http", "https") or not analisada.hostname:
        raise VagaURLError("Informe uma URL completa começando com http:// ou https://.")
    try:
        enderecos = {info[4][0] for info in socket.getaddrinfo(analisada.hostname, None)}
    except socket.gaierror as e:
        raise VagaURLError("Não foi possível resolver o endereço informado.") from e
    for endereco in enderecos:
        ip = ipaddress.ip_address(endereco)
        if not ip.is_global:
            raise VagaURLError("Esse endereço não é permitido. Use o link público da vaga.")
    return analisada.geturl()


def buscar_texto_vaga(url: str, sessao: requests.Session | None = None) -> str:
    destino = validar_url(url)
    cliente = sessao or requests.Session()
    try:
        resposta = cliente.get(
            destino,
            timeout=TIMEOUT_SEGUNDOS,
            stream=True,
            allow_redirects=False,
            headers={"User-Agent": "analisador-curriculo-vaga/1.0"},
        )
        if resposta.is_redirect:
            raise VagaURLError("A página redireciona para outro endereço. Cole o link final da vaga.")
        resposta.raise_for_status()
        content_type = (getattr(resposta, "headers", None) or {}).get("Content-Type", "").lower()
        if content_type and not any(t in content_type for t in ("text/html", "text/plain", "application/xhtml")):
            raise VagaURLError("O link informado não aponta para uma página de texto/HTML. Cole o texto da vaga.")
        bruto = b""
        for pedaco in resposta.iter_content(chunk_size=65_536):
            bruto += pedaco
            if len(bruto) > MAX_BYTES:
                break
    except requests.RequestException as e:
        raise VagaURLError("Não foi possível abrir essa página. Cole o texto da vaga manualmente.") from e

    if len(bruto) > MAX_BYTES:
        raise VagaURLError("A página é grande demais para ser lida. Cole apenas o texto da vaga.")

    texto = html_para_texto(bruto.decode(resposta.encoding or "utf-8", errors="replace"))
    if len(texto) < 100:
        raise VagaURLError(
            "Quase não encontramos texto nessa página (pode exigir login ou usar JavaScript). Cole o texto da vaga."
        )
    return texto
