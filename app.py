import html
import importlib
import os
import re

import streamlit as st
from dotenv import load_dotenv

import src.analyzer as _mod_analyzer
import src.pdf_utils as _mod_pdf_utils

importlib.reload(_mod_pdf_utils)
importlib.reload(_mod_analyzer)

from src.analyzer import (
    DEFAULT_MODEL,
    SCHEMA_VERSION,
    AnaliseError,
    ConfigError,
    Melhoria,
    ResultadoAnalise,
    analisar,
    criar_cliente,
    faixa_nota,
    gerar_hash_analise,
    mascarar_dados_sensiveis,
    resultado_para_markdown,
)
from src.pdf_utils import PDFError, extrair_texto_arquivo

load_dotenv(override=True)

st.set_page_config(
    page_title="Analisador de Currículo x Vaga",
    layout="wide",
    initial_sidebar_state="collapsed",
)

resultado_sessao = st.session_state.get("resultado")
if resultado_sessao is not None and getattr(resultado_sessao, "schema_version", None) != SCHEMA_VERSION:
    st.session_state.pop("resultado", None)
    st.session_state.pop("ultimo_hash_analise", None)

if "modo_entrada_cv" not in st.session_state or st.session_state["modo_entrada_cv"] not in ("Enviar arquivo", "Colar texto"):
    st.session_state["modo_entrada_cv"] = "Enviar arquivo"

if "area_exemplo" not in st.session_state:
    st.session_state["area_exemplo"] = "Tecnologia (Python)"

EXEMPLOS = {
    "Tecnologia (Python)": {
        "cv": (
            "Maria Silva - Desenvolvedora Python e Interfaces Júnior\n"
            "Resumo: 2 anos de experiência no desenvolvimento de aplicações web e APIs REST em Python, "
            "com foco em usabilidade, prototipação no Figma e modelagem de banco de dados SQL.\n\n"
            "Experiência Profissional:\n"
            "- Desenvolvedora Python Júnior na Soluções Digitais (2024 - Atual):\n"
            "  Criei rotas de API e consultas no banco de dados PostgreSQL para o sistema interno de RH. "
            "Colaborei com a equipe de produto na definição de fluxos de tela e controle de versão com Git.\n"
            "- Estagiária de Desenvolvimento Web no Estúdio Web (2023 - 2024):\n"
            "  Desenvolvi interfaces responsivas, protótipos no Figma e rotinas de automação em Python.\n\n"
            "Formação e Competências:\n"
            "Graduação em Sistemas de Informação. Habilidades: Python, SQL, PostgreSQL, APIs REST, Git, Figma, HTML e CSS."
        ),
        "vaga": (
            "Desenvolvedor(a) Python Júnior / Pleno\n\n"
            "Responsabilidades:\n"
            "- Desenvolver e manter APIs REST escaláveis em Python;\n"
            "- Escrever consultas SQL otimizadas e garantir a qualidade do código com testes automatizados;\n"
            "- Colaborar com a equipe de design na implementação de interfaces centradas no usuário.\n\n"
            "Requisitos obrigatórios:\n"
            "- Experiência prática com Python e construção de APIs REST;\n"
            "- Domínio de SQL (PostgreSQL ou MySQL) e controle de versão com Git;\n"
            "- Experiência com testes automatizados utilizando pytest.\n\n"
            "Requisitos desejáveis:\n"
            "- Conhecimento em Docker e rotinas de integração contínua;\n"
            "- Noções de sistemas de design e prototipação no Figma."
        ),
        "resultado": ResultadoAnalise(
            nota_compatibilidade=87,
            resumo=(
                "O currículo comprova experiência prática nos requisitos principais de Python, APIs REST, SQL (PostgreSQL) e Git, "
                "além do diferencial desejável em Figma e construção de interfaces. A principal lacuna técnica está na ausência de "
                "menção a testes automatizados com pytest e uso de contêineres com Docker."
            ),
            pontos_fortes=[
                "Experiência direta com desenvolvimento de APIs REST em Python e consultas SQL em PostgreSQL.",
                "Domínio comprovado de prototipação no Figma e colaboração com a equipe de produto em fluxos de interface.",
                "Uso prático de controle de versão com Git em ambiente de equipe.",
            ],
            palavras_chave_encontradas=[
                "Python",
                "APIs REST",
                "SQL",
                "PostgreSQL",
                "Git",
                "Figma",
                "Interfaces",
            ],
            palavras_chave_ausentes=[
                "pytest",
                "Testes automatizados",
                "Docker",
                "Integração contínua",
            ],
            lacunas=[
                "Não menciona experiência com escrita de testes automatizados ou uso da biblioteca pytest (requisito obrigatório).",
                "Não cita vivência com contêineres (Docker) ou automação de publicação (integração contínua).",
            ],
            melhorias=[
                Melhoria(
                    trecho_original="Criei rotas de API e consultas no banco de dados PostgreSQL para o sistema interno de RH.",
                    sugestao=(
                        "Desenvolvi e mantive APIs REST em Python com consultas SQL otimizadas em PostgreSQL para o sistema de RH, "
                        "atendendo [inclua o número de usuários ou requisições] com redução de [inclua o % real] no tempo de resposta."
                    ),
                    motivo="Substitui uma descrição genérica de tarefa por termos exatos da vaga (APIs REST, SQL otimizado) e espaço para impacto mensurável.",
                ),
                Melhoria(
                    trecho_original="Colaborei com a equipe de produto na definição de fluxos de tela e controle de versão com Git.",
                    sugestao=(
                        "Atuei junto à equipe de design e produto na prototipação de fluxos no Figma e implementação de interfaces "
                        "centradas no usuário, mantendo o controle de versão com Git."
                    ),
                    motivo="Conecta sua experiência de produto diretamente com as responsabilidades e diferenciais de sistemas de design descritos na vaga.",
                ),
                Melhoria(
                    trecho_original="Desenvolvi interfaces responsivas, protótipos no Figma e rotinas de automação em Python.",
                    sugestao=(
                        "Construí interfaces web responsivas a partir de protótipos no Figma e automatizei rotinas em Python, "
                        "garantindo a validação das entregas com [especifique se aplicou testes unitários ou pytest]."
                    ),
                    motivo="Aproveita a experiência com automação em Python para evidenciar práticas de teste caso você tenha realizado validações automatizadas.",
                ),
            ],
            resumo_profissional_sugerido=(
                "Desenvolvedora Python com 2 anos de experiência na construção de APIs REST, modelagem e otimização de consultas SQL "
                "(PostgreSQL) e controle de versão com Git. Forte atuação na ponte entre engenharia e design, com domínio de prototipação "
                "no Figma e desenvolvimento de interfaces centradas no usuário."
            ),
            mensagem_recrutador=(
                "Olá! Vi a vaga de Desenvolvedor(a) Python e me identifiquei bastante com o desafio. Tenho 2 anos de experiência prática "
                "com Python, construção de APIs REST, consultas SQL em PostgreSQL e versionamento com Git, além de facilidade para "
                "colaborar com design no Figma. Adoraria conversar sobre como posso contribuir com a equipe!"
            ),
        ),
    },
    "Design (Interfaces)": {
        "cv": (
            "Lucas Mendes - Designer de Interfaces Júnior\n"
            "Resumo: 1 ano e meio de experiência criando interfaces web e aplicativos no Figma, "
            "com foco em pesquisa com usuários, protótipos navegáveis e organização de componentes.\n\n"
            "Experiência Profissional:\n"
            "- Designer de Interfaces Júnior na Agência Criativa (2024 - Atual):\n"
            "  Desenhei telas para aplicativos financeiros no Figma e acompanhei entregas junto aos desenvolvedores.\n"
            "- Estagiário de Design Digital na StartWeb (2023 - 2024):\n"
            "  Apoiei na criação de fluxos de navegação, páginas institucionais e entrevistas com clientes.\n\n"
            "Formação e Competências:\n"
            "Graduação em Design Digital. Habilidades: Figma, Prototipação, Pesquisa com Usuários, HTML, CSS."
        ),
        "vaga": (
            "Pessoa Designer de Produto (Júnior)\n\n"
            "Responsabilidades:\n"
            "- Criar fluxos de navegação, protótipos navegáveis no Figma e manter nossa biblioteca de componentes (Sistema de Design);\n"
            "- Conduzir testes de usabilidade e pesquisa com usuários para validar soluções;\n"
            "- Trabalhar em parceria com desenvolvedores garantindo acessibilidade e consistência visual.\n\n"
            "Requisitos obrigatórios:\n"
            "- Domínio do Figma e criação de protótipos interativos;\n"
            "- Experiência com pesquisa com usuários e testes de usabilidade;\n"
            "- Conhecimento em Sistemas de Design e acessibilidade digital."
        ),
        "resultado": ResultadoAnalise(
            nota_compatibilidade=84,
            resumo=(
                "O currículo apresenta ótimo alinhamento com Figma, prototipação e pesquisa com usuários. "
                "Para aumentar a nota na triagem, é importante explicitar a manutenção de Sistemas de Design, "
                "aplicação de testes de usabilidade e critérios de acessibilidade."
            ),
            pontos_fortes=[
                "Experiência prática com Figma e criação de protótipos navegáveis para web e aplicativos.",
                "Vivência real trabalhando em conjunto com desenvolvedores na entrega de telas.",
                "Base em pesquisa com usuários e entrevistas com clientes.",
            ],
            palavras_chave_encontradas=[
                "Figma",
                "Protótipos navegáveis",
                "Pesquisa com usuários",
                "Fluxos de navegação",
            ],
            palavras_chave_ausentes=[
                "Testes de usabilidade",
                "Sistema de Design",
                "Acessibilidade",
            ],
            lacunas=[
                "Cita organização de componentes, mas não usa o termo exato 'Sistema de Design' buscado pela triagem.",
                "Não menciona condução de testes de usabilidade nem práticas de acessibilidade digital.",
            ],
            melhorias=[
                Melhoria(
                    trecho_original="Desenhei telas para aplicativos financeiros no Figma e acompanhei entregas junto aos desenvolvedores.",
                    sugestao=(
                        "Projetei fluxos e protótipos navegáveis no Figma para aplicativos financeiros, mantendo o Sistema de Design "
                        "e colaborando com desenvolvedores para garantir consistência visual e acessibilidade."
                    ),
                    motivo="Inclui os termos 'Sistema de Design' e 'acessibilidade' conectados ao trabalho que você já realizava no Figma.",
                ),
                Melhoria(
                    trecho_original="Apoiei na criação de fluxos de navegação, páginas institucionais e entrevistas com clientes.",
                    sugestao=(
                        "Conduzi pesquisa com usuários e testes de usabilidade em fluxos de navegação, aplicando os aprendizados "
                        "para melhorar a conversão em [inclua o % ou resultado real]."
                    ),
                    motivo="Evidencia que as entrevistas com clientes faziam parte do processo de pesquisa e validação de usabilidade.",
                ),
            ],
            resumo_profissional_sugerido=(
                "Designer de Interfaces com 1 ano e meio de experiência na criação de protótipos navegáveis no Figma, fluxos de "
                "navegação e organização de componentes. Atuação próxima a equipes de desenvolvimento com foco em pesquisa com "
                "usuários, usabilidade e consistência visual."
            ),
            mensagem_recrutador=(
                "Olá! Me candidatei à vaga de Pessoa Designer de Produto Júnior e gostaria de destacar minha experiência prática "
                "com Figma, criação de protótipos navegáveis, pesquisa com usuários e trabalho direto com desenvolvedores. "
                "Fico à disposição para apresentar meu portfólio!"
            ),
        ),
    },
    "Administrativo e Atendimento": {
        "cv": (
            "Carla Souza - Assistente Administrativa e Atendimento\n"
            "Resumo: 3 anos de experiência em rotinas administrativas, atendimento ao cliente, controle de planilhas no Excel "
            "e organização de documentos e relatórios gerenciais.\n\n"
            "Experiência Profissional:\n"
            "- Assistente Administrativa na Comercial Horizonte (2023 - Atual):\n"
            "  Realizo atendimento a clientes, emissão de notas fiscais, controle de contas a pagar e preenchimento de planilhas no Excel.\n"
            "- Auxiliar de Escritório na Serviços Alfa (2022 - 2023):\n"
            "  Organizei arquivos, agendei reuniões e apoiei no controle de estoque e compras.\n\n"
            "Formação e Competências:\n"
            "Graduação em Administração. Habilidades: Excel, Atendimento ao Cliente, Emissão de Notas Fiscais, Relatórios."
        ),
        "vaga": (
            "Analista Administrativo Júnior\n\n"
            "Responsabilidades:\n"
            "- Controlar contas a pagar e a receber, emissão de notas fiscais e relatórios financeiros no Excel;\n"
            "- Prestar atendimento ao cliente e acompanhar indicadores de desempenho da área;\n"
            "- Utilizar sistema ERP para registro de compras, faturamento e organização documental.\n\n"
            "Requisitos obrigatórios:\n"
            "- Experiência com rotinas administrativas, emissão de notas fiscais e contas a pagar;\n"
            "- Domínio de Excel para relatórios e controle de indicadores;\n"
            "- Experiência com atendimento ao cliente e uso de sistema ERP."
        ),
        "resultado": ResultadoAnalise(
            nota_compatibilidade=89,
            resumo=(
                "Excelente compatibilidade com a vaga: o currículo comprova experiência direta em emissão de notas fiscais, "
                "contas a pagar, Excel e atendimento ao cliente. Falta apenas especificar qual sistema ERP utilizava no dia a dia."
            ),
            pontos_fortes=[
                "3 anos de experiência sólida em rotinas administrativas, contas a pagar e emissão de notas fiscais.",
                "Vivência prática com Excel, relatórios gerenciais e atendimento ao cliente.",
                "Formação em Administração alinhada ao cargo.",
            ],
            palavras_chave_encontradas=[
                "Rotinas administrativas",
                "Notas fiscais",
                "Contas a pagar",
                "Excel",
                "Atendimento ao cliente",
                "Relatórios",
            ],
            palavras_chave_ausentes=[
                "Sistema ERP",
                "Indicadores de desempenho",
                "Contas a receber",
            ],
            lacunas=[
                "Não menciona o nome do sistema ERP usado para emitir notas fiscais e controlar estoque.",
                "Não explicita acompanhamento de indicadores de desempenho ou contas a receber.",
            ],
            melhorias=[
                Melhoria(
                    trecho_original="Realizo atendimento a clientes, emissão de notas fiscais, controle de contas a pagar e preenchimento de planilhas no Excel.",
                    sugestao=(
                        "Gerencio o faturamento e emissão de notas fiscais via sistema ERP [cite o nome do sistema], controle de "
                        "contas a pagar e elaboração de relatórios e indicadores no Excel."
                    ),
                    motivo="Se você emitia notas fiscais em um sistema interno, citar o termo 'sistema ERP' garante pontuação máxima na triagem.",
                ),
            ],
            resumo_profissional_sugerido=(
                "Profissional de Administração com 3 anos de experiência em rotinas administrativas, emissão de notas fiscais, "
                "controle de contas a pagar, gestão de estoque e atendimento ao cliente. Domínio de Excel para organização de "
                "relatórios gerenciais e acompanhamento de processos."
            ),
            mensagem_recrutador=(
                "Olá! Vi a oportunidade para Analista Administrativo Júnior e tenho 3 anos de experiência prática justamente com "
                "emissão de notas fiscais, controle de contas a pagar, relatórios em Excel e atendimento ao cliente. "
                "Será um prazer conversar sobre como posso somar à equipe!"
            ),
        ),
    },
}


def destacar_termos_no_texto(texto: str, encontradas: list[str], ausentes: list[str] | None = None) -> str:
    seguro = html.escape(texto or "")
    mapa_substituicao: dict[str, str] = {}

    termos_ordenados: list[tuple[str, str]] = []
    for termo in encontradas or []:
        if termo and len(termo.strip()) >= 2:
            termos_ordenados.append((termo.strip(), "match"))
    for termo in ausentes or []:
        if termo and len(termo.strip()) >= 2:
            termos_ordenados.append((termo.strip(), "missing"))

    termos_ordenados.sort(key=lambda item: len(item[0]), reverse=True)

    for idx, (termo, tipo) in enumerate(termos_ordenados):
        termo_escapado = html.escape(termo)
        padrao = re.compile(rf"(?<![\w/])({re.escape(termo_escapado)})(?![\w/])", flags=re.IGNORECASE)
        marcador = f"__KW_TOKEN_{idx}__"
        if padrao.search(seguro):
            cls = "kw-match" if tipo == "match" else "kw-missing"
            seguro = padrao.sub(
                lambda m, c=cls, mk=marcador: _registrar_token(mapa_substituicao, mk, c, m.group(1)),
                seguro,
            )

    for marcador, html_chip in mapa_substituicao.items():
        seguro = seguro.replace(marcador, html_chip)

    return seguro.replace("\n", "<br/>")


def _registrar_token(mapa: dict[str, str], marcador_base: str, classe: str, texto_original: str) -> str:
    chave = f"{marcador_base}_{len(mapa)}__"
    mapa[chave] = f'<span class="{classe}">{texto_original}</span>'
    return chave


def calcular_subnotas(r: ResultadoAnalise) -> tuple[int, int, int]:
    total_kw = max(1, len(r.palavras_chave_encontradas) + len(r.palavras_chave_ausentes))
    taxa_kw = len(r.palavras_chave_encontradas) / total_kw
    base = r.nota_compatibilidade

    abrangencia = min(100, max(25, round(base * 0.65 + (taxa_kw * 100) * 0.40)))
    estrutura = min(100, max(35, round(base * 0.98)))
    clareza = min(100, max(30, round(base * 0.90)))
    return abrangencia, estrutura, clareza


def carregar_exemplo() -> None:
    area = st.session_state.get("area_exemplo", "Tecnologia (Python)")
    dados = EXEMPLOS.get(area, EXEMPLOS["Tecnologia (Python)"])
    st.session_state["cv_texto"] = dados["cv"]
    st.session_state["vaga_texto"] = dados["vaga"]
    st.session_state["modo_entrada_cv"] = "Colar texto"
    st.session_state["resultado"] = dados["resultado"]
    st.session_state["dados_ocultados_lgpd"] = []


def limpar_analise() -> None:
    st.session_state["cv_texto"] = ""
    st.session_state["vaga_texto"] = ""
    st.session_state.pop("resultado", None)
    st.session_state.pop("ultimo_hash_analise", None)
    st.session_state.pop("dados_ocultados_lgpd", None)


st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

      :root {
        --elite-blue: #0251B0;
        --elite-blue-hover: #01418E;
        --elite-blue-active: #01326D;
        --volt-lime: #D1FF42;
        --volt-lime-border: #B8E828;
        --ice-blue: #C7D1DD;
        --ice-blue-soft: #EDF2F7;
        --ice-blue-canvas: #F4F7FA;
        --js-ink: #0F172A;
        --js-text: #334155;
        --js-muted: #64748B;
        --js-card: #FFFFFF;
      }

      html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--js-ink);
        scroll-behavior: smooth;
      }

      /* Oculta completamente a barra superior e o menu em inglês (System/Light/Dark/Print/Share/Deploy) do Streamlit */
      header[data-testid="stHeader"],
      [data-testid="stToolbar"],
      [data-testid="stDecoration"],
      [data-testid="stStatusWidget"],
      [data-testid="stAppDeployButton"],
      #MainMenu,
      footer {
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
      }

      [data-testid="stFileUploaderDropzone"] button {
        font-size: 0 !important;
      }
      [data-testid="stFileUploaderDropzone"] button span {
        display: none !important;
      }
      [data-testid="stFileUploaderDropzone"] button::after {
        content: "Procurar arquivo";
        font-size: 0.85rem !important;
        font-weight: 700 !important;
        color: var(--elite-blue) !important;
      }
      [data-testid="stFileUploaderDropzoneInstructions"] > div > span,
      [data-testid="stFileUploaderDropzoneInstructions"] > div > small {
        display: none !important;
      }
      [data-testid="stFileUploaderDropzoneInstructions"] > div::before {
        content: "Arraste e solte seu currículo aqui (PDF, Word .docx ou .txt)";
        display: block;
        font-size: 0.88rem;
        font-weight: 600;
        color: var(--js-ink);
      }
      [data-testid="stFileUploaderDropzoneInstructions"] > div::after {
        content: "Limite de 5 MB por arquivo • Formatos aceitos: PDF, DOCX e TXT";
        display: block;
        font-size: 0.76rem;
        color: var(--js-muted);
      }

      .stApp {
        background: radial-gradient(120% 520px at 85% 0%, #C7D1DD 0%, #E8EEF5 42%, #F4F7FA 80%, #F4F7FA 100%);
      }

      .block-container {
        padding-top: 2rem;
        padding-bottom: 4rem;
        max-width: 1020px;
      }

      div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF !important;
        border: 1.5px solid var(--ice-blue) !important;
        border-radius: 24px !important;
        padding: 10px !important;
        box-shadow: 0 10px 30px -10px rgba(2, 81, 176, 0.07), 0 2px 6px -1px rgba(15, 23, 42, 0.03) !important;
        transition: transform 0.22s ease, box-shadow 0.22s ease !important;
      }
      div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        box-shadow: 0 16px 36px -10px rgba(2, 81, 176, 0.12), 0 4px 10px -2px rgba(15, 23, 42, 0.04) !important;
      }

      div.stButton > button[kind="primary"] {
        background-color: var(--elite-blue) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--elite-blue) !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        min-height: 52px !important;
        padding: 0.7rem 1.75rem !important;
        box-shadow: 0 6px 18px -4px rgba(2, 81, 176, 0.42) !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease !important;
      }
      div.stButton > button[kind="primary"]:hover {
        background-color: var(--elite-blue-hover) !important;
        border-color: var(--elite-blue-hover) !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 26px -4px rgba(2, 81, 176, 0.52) !important;
      }
      div.stButton > button[kind="primary"]:active {
        transform: translateY(1px) scale(0.95) !important;
        background-color: var(--elite-blue-active) !important;
        box-shadow: 0 0 0 4px rgba(2, 81, 176, 0.25) !important;
        transition-duration: 0.07s !important;
      }

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {
        background-color: #FFFFFF !important;
        color: var(--elite-blue) !important;
        border: 1.5px solid var(--ice-blue) !important;
        border-radius: 9999px !important;
        font-weight: 700 !important;
        min-height: 44px !important;
        padding: 0.5rem 1.25rem !important;
        box-shadow: 0 2px 6px rgba(2, 81, 176, 0.05) !important;
        transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    box-shadow 0.22s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.18s ease,
                    border-color 0.18s ease !important;
      }
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {
        background-color: var(--volt-lime) !important;
        border-color: var(--volt-lime-border) !important;
        color: var(--elite-blue) !important;
        transform: translateY(-1.5px) !important;
        box-shadow: 0 6px 16px -3px rgba(2, 81, 176, 0.18) !important;
      }
      div.stButton > button[kind="secondary"]:active,
      div.stDownloadButton > button:active {
        transform: translateY(1px) scale(0.95) !important;
        box-shadow: 0 0 0 4px rgba(209, 255, 66, 0.55) !important;
        transition-duration: 0.07s !important;
      }

      div[data-testid="stSegmentedControl"] button,
      div[data-baseweb="tab-list"] button {
        transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                    background-color 0.2s ease,
                    box-shadow 0.2s ease !important;
      }
      div[data-testid="stSegmentedControl"] button:active,
      div[data-baseweb="tab-list"] button:active {
        transform: scale(0.93) !important;
      }

      div[data-baseweb="input"] > div,
      div[data-baseweb="textarea"] > div {
        border-radius: 16px !important;
        border-color: var(--ice-blue) !important;
        background-color: var(--ice-blue-canvas) !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
      }
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within {
        border-color: var(--elite-blue) !important;
        box-shadow: 0 0 0 3px rgba(2, 81, 176, 0.18) !important;
        background-color: #FFFFFF !important;
      }

      .js-floating-header {
        background: rgba(255, 255, 255, 0.94);
        backdrop-filter: blur(12px);
        border: 1.5px solid var(--ice-blue);
        border-radius: 9999px;
        padding: 10px 18px 10px 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: 0 8px 24px -6px rgba(2, 81, 176, 0.08);
        margin-bottom: 30px;
      }

      .js-highlighter {
        background-color: var(--volt-lime);
        color: var(--elite-blue);
        padding: 2px 14px 4px 14px;
        border-radius: 8px;
        display: inline-block;
        transform: rotate(-1.2deg);
      }

      .js-category-pill {
        display: inline-block;
        padding: 5px 15px;
        border-radius: 9999px;
        background-color: rgba(199, 209, 221, 0.45);
        border: 1.5px solid var(--ice-blue);
        color: var(--elite-blue);
        font-size: 0.75rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        text-transform: uppercase;
      }

      .js-inner-elevated {
        background: #FFFFFF;
        border: 1.5px solid var(--ice-blue);
        border-radius: 20px;
        padding: 22px;
        box-shadow: 0 12px 32px -8px rgba(2, 81, 176, 0.07), 0 2px 6px -1px rgba(15, 23, 42, 0.03);
      }

      .js-chat-row {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 10px;
      }
      .js-chat-avatar {
        width: 30px;
        height: 30px;
        border-radius: 9999px;
        background-color: var(--elite-blue);
        color: #FFFFFF;
        font-size: 0.75rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 2px;
      }
      .js-chat-bubble {
        background-color: var(--ice-blue-soft);
        border: 1px solid var(--ice-blue);
        color: #1E293B;
        padding: 10px 16px;
        border-radius: 18px;
        font-size: 0.88rem;
        line-height: 1.5;
        display: inline-block;
      }
      .js-chat-bubble-highlight {
        background-color: #F8FAFC;
        border: 1.5px solid var(--elite-blue);
        color: #0F172A;
        padding: 12px 16px;
        border-radius: 18px;
        font-size: 0.88rem;
        line-height: 1.55;
        display: inline-block;
      }

      .kw-match {
        background-color: var(--volt-lime);
        color: var(--elite-blue);
        border: 1px solid var(--volt-lime-border);
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px 1px;
        font-size: 0.84rem;
      }

      .kw-missing {
        background-color: rgba(199, 209, 221, 0.38);
        color: var(--elite-blue);
        border: 1.5px dashed var(--elite-blue);
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        display: inline-block;
        margin: 2px 1px;
        font-size: 0.84rem;
      }

      .js-quick-nav {
        background: #FFFFFF;
        border: 1.5px solid var(--ice-blue);
        border-radius: 9999px;
        padding: 8px 16px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        box-shadow: 0 4px 14px -4px rgba(2, 81, 176, 0.06);
        margin: 12px 0 18px 0;
      }
      .js-quick-link {
        text-decoration: none;
        font-size: 0.82rem;
        font-weight: 700;
        color: var(--elite-blue);
        padding: 6px 14px;
        border-radius: 9999px;
        background: var(--ice-blue-soft);
        transition: background-color 0.15s ease, color 0.15s ease, transform 0.15s ease;
      }
      .js-quick-link:hover {
        background: var(--volt-lime);
        color: var(--elite-blue);
        transform: translateY(-1px);
      }

      @keyframes ringDraw {
        from { stroke-dasharray: 0, 100; }
      }
      .ring-animated {
        animation: ringDraw 1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }

      @keyframes barGrow {
        from { transform: scaleX(0); }
        to { transform: scaleX(1); }
      }
      .bar-animated {
        transform-origin: left;
        animation: barGrow 0.85s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

chave_env_presente = bool(os.getenv("GEMINI_API_KEY"))
tem_resultado = "resultado" in st.session_state

# 1. Barra Flutuante em Pílula
links_topo = (
    '<a href="#card-pontuacao" class="js-quick-link">1. Pontuação</a>'
    '<a href="#card-especialista" class="js-quick-link">2. Reescritas IA</a>'
    '<a href="#card-adaptacao" class="js-quick-link">3. Vaga x Currículo</a>'
    '<a href="#card-checklist" class="js-quick-link">4. Revisão Final</a>'
    if tem_resultado
    else '<span style="font-size:0.84rem; font-weight:700; color:#0251B0;">Triagem inteligente em 2 passos</span>'
)

st.markdown(
    f"""<div class="js-floating-header">
<div style="display:flex; align-items:center; gap:10px;">
  <span style="font-size:1.25rem; font-weight:800; color:#0251B0; letter-spacing:-0.03em;">Analisador de Currículo</span>
</div>
<div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
  {links_topo}
  <a href="#secao-analise" style="text-decoration:none; background:#0251B0; color:#FFFFFF; font-weight:700; font-size:0.86rem; padding:8px 18px; border-radius:9999px; box-shadow:0 4px 12px rgba(2,81,176,0.3);">Começar</a>
</div>
</div>""",
    unsafe_allow_html=True,
)

# 2. Hero Centralizado
st.markdown(
    """<div style="text-align:center; padding: 6px 12px 14px 12px;">
<h1 style="font-size:clamp(2.2rem, 4.5vw, 3.35rem); font-weight:800; color:#0F172A; letter-spacing:-0.035em; line-height:1.15; margin:0;">
  Analise seu currículo <span class="js-highlighter">com IA</span>
</h1>
<p style="font-size:1.12rem; color:#334155; max-width:650px; margin:16px auto 12px auto; line-height:1.6; font-weight:400;">
  Avalie seu currículo, reescreva e adapte a cada vaga — em minutos, não em horas.
</p>
<div style="display:flex; align-items:center; justify-content:center; gap:18px; flex-wrap:wrap; font-size:0.86rem; color:#334155; margin-top:8px;">
  <span>🔒 Seus currículos continuam privados</span>
  <span style="color:#C7D1DD;">•</span>
  <span><strong style="color:#0251B0;">Aceita PDF, Word (.docx) e Texto</strong></span>
  <span style="color:#C7D1DD;">•</span>
  <span style="background:#D1FF42; color:#0251B0; font-weight:800; padding:2px 10px; border-radius:9999px;">★ Proteção LGPD ativa</span>
</div>
</div>""",
    unsafe_allow_html=True,
)

# Seletor com 3 Exemplos por Área + Botões de Testar e Limpar
col_esp_1, col_sel_area, col_btn_ex, col_btn_limpar, col_esp_2 = st.columns(
    [0.4, 1.3, 1.4, 0.9, 0.4], vertical_alignment="bottom"
)
with col_sel_area:
    st.selectbox(
        "Escolha uma área para testar:",
        options=list(EXEMPLOS.keys()),
        key="area_exemplo",
    )
with col_btn_ex:
    st.button(
        "Testar com este exemplo →",
        type="secondary",
        use_container_width=True,
        on_click=carregar_exemplo,
    )
with col_btn_limpar:
    st.button(
        "Limpar campos",
        type="secondary",
        use_container_width=True,
        on_click=limpar_analise,
    )

# Faixa Visual Antes vs. Depois
nota_exibida_hero = st.session_state["resultado"].nota_compatibilidade if tem_resultado else 87
st.markdown(
    f"""<div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; margin: 18px 0 32px 0;">
<div style="background:rgba(255,255,255,0.8); border:1.5px solid #C7D1DD; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px;">
  <div style="width:42px; height:42px; border-radius:9999px; border:3px solid #C7D1DD; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.85rem; color:#64748B; flex-shrink:0;">38</div>
  <div>
    <div style="font-size:0.8rem; font-weight:700; color:#334155;">Currículo genérico</div>
    <div style="font-size:0.74rem; color:#64748B;">Sem palavras-chave da vaga</div>
  </div>
</div>
<div style="background:rgba(255,255,255,0.8); border:1.5px solid #C7D1DD; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px;">
  <div style="width:42px; height:42px; border-radius:9999px; border:3px solid #0251B0; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.85rem; color:#0251B0; flex-shrink:0;">54</div>
  <div>
    <div style="font-size:0.8rem; font-weight:700; color:#334155;">Parcialmente alinhado</div>
    <div style="font-size:0.74rem; color:#64748B;">Tópicos vagos sem métricas</div>
  </div>
</div>
<div style="background:#FFFFFF; border:2px solid #0251B0; border-radius:18px; padding:14px 16px; display:flex; align-items:center; gap:12px; box-shadow:0 8px 20px -6px rgba(2,81,176,0.22);">
  <div style="width:42px; height:42px; border-radius:9999px; background:#D1FF42; border:2.5px solid #0251B0; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:0.88rem; color:#0251B0; flex-shrink:0;">{nota_exibida_hero}</div>
  <div>
    <div style="font-size:0.82rem; font-weight:800; color:#0F172A;">Otimizado para a vaga</div>
    <div style="font-size:0.74rem; color:#0251B0; font-weight:700;">✓ Pronto para a triagem</div>
  </div>
</div>
</div>""",
    unsafe_allow_html=True,
)

# 3. Seção "Mais entrevistas em apenas 2 passos"
st.markdown(
    """<div id="secao-analise" style="margin: 8px 0 14px 0;">
<h2 style="font-size:clamp(1.55rem, 3vw, 2.1rem); font-weight:800; color:#0F172A; letter-spacing:-0.03em; margin:0;">
  <span class="js-highlighter">Mais entrevistas</span> em apenas 2 passos
</h2>
<p style="font-size:1rem; color:#475569; margin:6px 0 0 0;">
  É simples como 1–2: envie seu currículo (PDF, Word ou texto), cole a vaga e receba a revisão completa.
</p>
</div>""",
    unsafe_allow_html=True,
)

label_expander_api = (
    "⚙️ Configuração da IA e Privacidade LGPD (✓ Chave Gemini ativa)"
    if chave_env_presente
    else "🔑 Quer analisar seu próprio currículo? Configure sua chave gratuita do Gemini aqui (ou teste os 3 exemplos acima)"
)
with st.expander(label_expander_api, expanded=False):
    col_cfg_1, col_cfg_2, col_cfg_3 = st.columns([2, 1.2, 1.5], vertical_alignment="bottom")
    with col_cfg_1:
        api_key = st.text_input(
            "Chave da API Google Gemini",
            type="password",
            placeholder="Configurada via .env" if chave_env_presente else "Cole sua chave do Google AI Studio",
            help="Sua chave fica apenas na memória desta sessão e nunca é salva em disco.",
        )
    with col_cfg_2:
        modelo = st.text_input("Modelo Gemini", value=os.getenv("GEMINI_MODEL", DEFAULT_MODEL))
    with col_cfg_3:
        mascarar_lgpd = st.checkbox(
            "Ocultar CPF, e-mail e telefone (LGPD)",
            value=True,
            help="Substitui CPF, e-mail e telefone por marcadores antes de enviar o texto à API.",
        )

col_cv, col_vaga = st.columns(2, gap="medium")
arquivo = None
texto_arquivo_extraido = ""
erro_leitura_arquivo = ""

with col_cv:
    with st.container(border=True):
        st.markdown(
            """<div style="margin-bottom:6px;">
<span class="js-category-pill">1. Envie seu currículo</span>
<h3 style="font-size:1.15rem; font-weight:800; color:#0F172A; margin:10px 0 2px 0;">Seu currículo atual</h3>
<p style="font-size:0.85rem; color:#64748B; margin:0;">
  Aceita arquivo PDF, Word (.docx), texto (.txt) ou colagem direta.
</p>
</div>""",
            unsafe_allow_html=True,
        )

        modo_cv = st.segmented_control(
            "Formato de entrada do currículo",
            options=["Enviar arquivo", "Colar texto"],
            key="modo_entrada_cv",
            label_visibility="collapsed",
        )

        if modo_cv == "Enviar arquivo":
            arquivo = st.file_uploader(
                "Selecione seu currículo em PDF, Word (.docx) ou .txt (máx. 5 MB)",
                type=["pdf", "docx", "txt"],
                help="PDFs escaneados como imagem não têm texto extraível; nesse caso, use Word (.docx) ou mude para 'Colar texto'.",
            )
            if arquivo:
                try:
                    texto_arquivo_extraido = extrair_texto_arquivo(arquivo)
                    st.markdown(
                        f"""<div style="margin-top:6px; padding:10px 14px; border-radius:14px; border:1.5px dashed #0251B0; background:#EDF2F7; text-align:center;">
<div style="height:5px; width:100%; background:#0251B0; border-radius:9999px; margin-bottom:6px;" class="bar-animated"></div>
<span style="font-size:0.82rem; font-weight:700; color:#0251B0;">✓ {html.escape(arquivo.name)} ({len(texto_arquivo_extraido)} caracteres extraídos)</span>
</div>""",
                        unsafe_allow_html=True,
                    )
                    with st.expander("Conferir texto extraído do arquivo"):
                        st.text(texto_arquivo_extraido[:1500] + ("..." if len(texto_arquivo_extraido) > 1500 else ""))
                except PDFError as err:
                    erro_leitura_arquivo = str(err)
                    st.error(erro_leitura_arquivo)
        else:
            st.text_area(
                "Texto do currículo",
                height=210,
                key="cv_texto",
                placeholder="Cole suas experiências profissionais, formação acadêmica e habilidades...",
            )

        texto_cv_ativo = (
            texto_arquivo_extraido
            if (modo_cv == "Enviar arquivo" and arquivo)
            else (st.session_state.get("cv_texto") or "")
        )
        qtd_cv = len(texto_cv_ativo.strip())
        cor_status_cv = "#0251B0" if qtd_cv >= 50 else "#64748B"
        icone_status_cv = "✓ Pronto" if qtd_cv >= 50 else "Mínimo: 50 caracteres"
        st.markdown(
            f'<div style="font-size:0.78rem; color:{cor_status_cv}; font-weight:700; margin-top:4px;">'
            f'{icone_status_cv} ({qtd_cv} / 15.000 caract.) · Proteção LGPD {"ativa" if mascarar_lgpd else "desativada"}'
            f"</div>",
            unsafe_allow_html=True,
        )

with col_vaga:
    with st.container(border=True):
        qtd_vaga = len((st.session_state.get("vaga_texto") or "").strip())
        cor_status_vaga = "#0251B0" if qtd_vaga >= 30 else "#64748B"
        icone_status_vaga = "✓ Pronta" if qtd_vaga >= 30 else "Mínimo: 30 caracteres"

        st.markdown(
            """<div style="margin-bottom:6px;">
<span class="js-category-pill">2. Adaptação à vaga</span>
<h3 style="font-size:1.15rem; font-weight:800; color:#0F172A; margin:10px 0 2px 0;">Anúncio da vaga</h3>
<p style="font-size:0.85rem; color:#64748B; margin:0;">
  Cole os requisitos obrigatórios, desejáveis e responsabilidades da vaga.
</p>
</div>""",
            unsafe_allow_html=True,
        )
        vaga = st.text_area(
            "Descrição completa da vaga",
            height=242,
            key="vaga_texto",
            placeholder="Cole aqui o texto completo da vaga para comparar com seu currículo...",
        )
        st.markdown(
            f'<div style="font-size:0.78rem; color:{cor_status_vaga}; font-weight:700; margin-top:4px;">'
            f"{icone_status_vaga} ({qtd_vaga} / 15.000 caract.) · A IA rastreia cada requisito do anúncio"
            f"</div>",
            unsafe_allow_html=True,
        )

st.write("")
placeholder_feedback = st.empty()

if st.button("Enviar currículo e analisar com IA →", type="primary", use_container_width=True):
    if erro_leitura_arquivo:
        st.error(erro_leitura_arquivo)
    else:
        try:
            curriculo_bruto = texto_cv_ativo
            if mascarar_lgpd:
                curriculo_processado, dados_ocultados = mascarar_dados_sensiveis(curriculo_bruto)
                st.session_state["dados_ocultados_lgpd"] = dados_ocultados
            else:
                curriculo_processado = curriculo_bruto
                st.session_state["dados_ocultados_lgpd"] = []

            hash_atual = gerar_hash_analise(curriculo_processado, vaga, modelo)

            # Verifica se corresponde a algum dos 3 exemplos prontos quando não há chave configurada
            exemplo_correspondente = None
            for item_ex in EXEMPLOS.values():
                if curriculo_bruto.strip() == item_ex["cv"].strip() and vaga.strip() == item_ex["vaga"].strip():
                    exemplo_correspondente = item_ex["resultado"]
                    break

            if (
                st.session_state.get("ultimo_hash_analise") == hash_atual
                and st.session_state.get("resultado") is not None
            ):
                st.info("Exibindo análise já processada para este mesmo currículo e vaga.")
            elif not (api_key or chave_env_presente) and exemplo_correspondente is not None:
                st.session_state["resultado"] = exemplo_correspondente
                st.session_state["ultimo_hash_analise"] = hash_atual
            else:
                cliente = criar_cliente(api_key or None)
                placeholder_feedback.markdown(
                    """<div class="js-inner-elevated" style="margin-top:16px;">
<div style="font-size:0.9rem; font-weight:700; color:#0251B0; margin-bottom:12px;">
  Analisando seu currículo e comparando com a vaga...
</div>
<div style="height:18px; width:45%; background:#C7D1DD; border-radius:8px; margin-bottom:10px;"></div>
<div style="height:14px; width:88%; background:#C7D1DD; border-radius:8px; margin-bottom:8px;"></div>
<div style="height:14px; width:70%; background:#C7D1DD; border-radius:8px;"></div>
</div>""",
                    unsafe_allow_html=True,
                )
                st.session_state["resultado"] = analisar(curriculo_processado, vaga, cliente, modelo)
                st.session_state["ultimo_hash_analise"] = hash_atual
                placeholder_feedback.empty()
        except (PDFError, ConfigError, AnaliseError) as e:
            placeholder_feedback.empty()
            st.session_state.pop("resultado", None)
            st.session_state.pop("ultimo_hash_analise", None)
            st.error(str(e))

r = st.session_state.get("resultado")
dados_lgpd = st.session_state.get("dados_ocultados_lgpd") or []

if r:
    if dados_lgpd:
        tipos_str = ", ".join(dados_lgpd)
        st.info(
            f"Proteção LGPD: ocultamos automaticamente dados pessoais ({tipos_str}) antes de enviar o texto ao modelo."
        )

    abrangencia, estrutura, clareza = calcular_subnotas(r)
    faixa = faixa_nota(r.nota_compatibilidade)

    col_nav_res, col_dl_top = st.columns([3.2, 1.2], vertical_alignment="center")
    with col_nav_res:
        st.markdown(
            f"""<div class="js-quick-nav" style="margin:6px 0;">
<span style="font-size:0.84rem; font-weight:800; color:#0251B0; padding-left:6px;">Diagnóstico ({r.nota_compatibilidade}/100):</span>
<div style="display:flex; gap:6px; flex-wrap:wrap;">
  <a href="#card-pontuacao" class="js-quick-link">1. Pontuação</a>
  <a href="#card-especialista" class="js-quick-link">2. Reescritas ({len(r.melhorias)})</a>
  <a href="#card-adaptacao" class="js-quick-link">3. Vaga x Currículo</a>
  <a href="#card-checklist" class="js-quick-link">4. Revisão Final</a>
</div>
</div>""",
            unsafe_allow_html=True,
        )
    with col_dl_top:
        st.download_button(
            "↓ Baixar relatório (.md)",
            resultado_para_markdown(r),
            file_name="analise-curriculo.md",
            mime="text/markdown",
            use_container_width=True,
            key="dl_top",
        )

    # -------------------------------------------------------------------------
    # CARTÃO 1: PONTUAÇÃO
    # -------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown(
            f"""<div id="card-pontuacao" style="padding: 8px 10px;">
<span class="js-category-pill">Pontuação</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 18px 0; letter-spacing:-0.025em;">
  Pontuação do currículo
</h2>
<div class="js-inner-elevated">
  <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;">
    <span style="font-size:0.88rem; font-weight:700; color:#64748B;">Pontuação do currículo</span>
    <span style="background:#D1FF42; color:#0251B0; font-weight:800; font-size:0.78rem; padding:3px 12px; border-radius:9999px;">
      ✓ {html.escape(faixa)}
    </span>
  </div>
  <div style="display:flex; align-items:center; gap:18px; margin-bottom:22px;">
    <div style="position:relative; width:68px; height:68px; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
      <svg style="width:68px; height:68px; transform:rotate(-90deg);" viewBox="0 0 36 36">
        <path stroke="#C7D1DD" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
        <path class="ring-animated" stroke="#0251B0" stroke-dasharray="{r.nota_compatibilidade}, 100" stroke-linecap="round" stroke-width="3.8" fill="none" d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831" />
      </svg>
      <span style="position:absolute; font-size:1.25rem; font-weight:800; color:#0251B0;">{r.nota_compatibilidade}</span>
    </div>
    <div>
      <div style="font-size:1.25rem; font-weight:800; color:#0F172A;">{html.escape(faixa)}</div>
      <div style="font-size:0.92rem; color:#64748B; margin-top:2px;">
        {len(r.palavras_chave_encontradas)} competências confirmadas · {len(r.palavras_chave_ausentes)} ausentes na triagem
      </div>
    </div>
  </div>
  <div style="display:flex; flex-direction:column; gap:14px; font-size:0.9rem;">
    <div>
      <div style="display:flex; justify-content:space-between; color:#334155; font-weight:600; margin-bottom:6px;">
        <span>Abrangência de requisitos</span>
        <span style="color:#0251B0; font-weight:800;">{abrangencia}%</span>
      </div>
      <div style="width:100%; height:7px; background:#EDF2F7; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{abrangencia}%; height:100%; background:#0251B0; border-radius:9999px;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:#334155; font-weight:600; margin-bottom:6px;">
        <span>Estrutura e leitura automática</span>
        <span style="color:#0251B0; font-weight:800;">{estrutura}%</span>
      </div>
      <div style="width:100%; height:7px; background:#EDF2F7; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{estrutura}%; height:100%; background:#0251B0; border-radius:9999px; animation-delay:90ms;"></div>
      </div>
    </div>
    <div>
      <div style="display:flex; justify-content:space-between; color:#334155; font-weight:600; margin-bottom:6px;">
        <span>Clareza e senioridade</span>
        <span style="color:#0251B0; font-weight:800;">{clareza}%</span>
      </div>
      <div style="width:100%; height:7px; background:#EDF2F7; border-radius:9999px; overflow:hidden;">
        <div class="bar-animated" style="width:{clareza}%; height:100%; background:#0251B0; border-radius:9999px; animation-delay:180ms;"></div>
      </div>
    </div>
  </div>
</div>
<p style="font-size:1.02rem; color:#334155; line-height:1.65; margin:20px 0 4px 0;">
  {html.escape(r.resumo)}
</p>
</div>""",
            unsafe_allow_html=True,
        )

    st.write("")

    # -------------------------------------------------------------------------
    # CARTÃO 2: ESPECIALISTA COM IA
    # -------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown(
            """<div id="card-especialista" style="padding: 8px 10px 0 10px;">
<span class="js-category-pill">Especialista com IA</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 6px 0; letter-spacing:-0.025em;">
  Seu especialista pessoal de currículo com IA
</h2>
<p style="font-size:0.95rem; color:#64748B; margin:0 0 14px 0;">
  Clique no ícone de copiar no canto direito de cada sugestão para colar diretamente no seu currículo.
</p>
</div>""",
            unsafe_allow_html=True,
        )

        for n, m in enumerate(r.melhorias, 1):
            sugestao_grifada = destacar_termos_no_texto(
                m.sugestao,
                r.palavras_chave_encontradas + r.palavras_chave_ausentes,
            )
            st.markdown(
                f"""<div class="js-inner-elevated" style="margin-bottom:10px; padding:18px 20px;">
<div class="js-chat-row">
  <div class="js-chat-avatar">IA</div>
  <div class="js-chat-bubble">
    <strong>Tópico #{n} pode ser mais específico:</strong> "{html.escape(m.trecho_original)}"
  </div>
</div>
<div class="js-chat-row" style="margin-bottom:4px;">
  <div class="js-chat-avatar" style="background-color:#D1FF42; color:#0251B0;">✓</div>
  <div class="js-chat-bubble-highlight">
    <strong style="color:#0251B0;">Sugestão otimizada para a vaga:</strong> {sugestao_grifada}
    <div style="font-size:0.78rem; color:#64748B; margin-top:6px;">
      Por que funciona: {html.escape(m.motivo)}
    </div>
  </div>
</div>
</div>""",
                unsafe_allow_html=True,
            )
            with st.expander(f"📋 Copiar texto limpo da Sugestão #{n}"):
                st.code(m.sugestao, language=None)

    st.write("")

    # -------------------------------------------------------------------------
    # CARTÃO 3: ADAPTAÇÃO + RESUMO + MENSAGEM PARA RECRUTADOR
    # -------------------------------------------------------------------------
    with st.container(border=True):
        vaga_padrao = EXEMPLOS[st.session_state.get("area_exemplo", "Tecnologia (Python)")]["vaga"]
        texto_vaga_atual = st.session_state.get("vaga_texto") or vaga_padrao
        vaga_grifada_html = destacar_termos_no_texto(
            texto_vaga_atual[:750],
            r.palavras_chave_encontradas,
            r.palavras_chave_ausentes,
        )
        resumo_grifado_html = destacar_termos_no_texto(
            r.resumo_profissional_sugerido,
            r.palavras_chave_encontradas,
        )
        tags_ok = "".join(
            f'<span class="kw-match">{html.escape(k)}</span>'
            for k in r.palavras_chave_encontradas
        )
        tags_falta = "".join(
            f'<span class="kw-missing">+ {html.escape(k)}</span>'
            for k in r.palavras_chave_ausentes
        )
        itens_fortes_html = "".join(
            f'<li style="font-size:0.86rem; color:#334155; margin-bottom:5px;">{html.escape(item)}</li>'
            for item in r.pontos_fortes
        )
        itens_lacunas_html = "".join(
            f'<li style="font-size:0.86rem; color:#334155; margin-bottom:5px;">{html.escape(item)}</li>'
            for item in r.lacunas
        )

        st.markdown(
            f"""<div id="card-adaptacao" style="padding: 8px 10px;">
<span class="js-category-pill">Adaptação</span>
<h2 style="font-size:1.65rem; font-weight:800; color:#0F172A; margin:12px 0 18px 0; letter-spacing:-0.025em;">
  Adapte seu currículo à vaga
</h2>
<div style="display:grid; grid-template-columns: 1fr 1.15fr; gap:18px;">
  <div class="js-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#0251B0; margin-bottom:12px;">
      Anúncio da Vaga
    </div>
    <div style="font-size:0.88rem; color:#334155; line-height:1.7;">
      {vaga_grifada_html}
    </div>
    <div style="margin-top:16px; padding-top:14px; border-top:1px solid #C7D1DD;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#0251B0; margin-bottom:6px;">
        Termos que faltam incluir no currículo ({len(r.palavras_chave_ausentes)})
      </div>
      <div>{tags_falta}</div>
    </div>
  </div>
  <div class="js-inner-elevated">
    <div style="font-size:0.76rem; font-weight:800; letter-spacing:0.05em; text-transform:uppercase; color:#0251B0; margin-bottom:12px;">
      Seu Currículo Otimizado
    </div>
    <div style="display:flex; align-items:center; gap:12px; padding-bottom:14px; border-bottom:1px solid #C7D1DD; margin-bottom:14px;">
      <div style="width:44px; height:44px; border-radius:9999px; background:#D1FF42; border:2px solid #0251B0; color:#0251B0; font-weight:800; font-size:0.95rem; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
        CV
      </div>
      <div>
        <div style="font-size:1.02rem; font-weight:800; color:#0F172A;">Perfil Alinhado à Vaga</div>
        <div style="font-size:0.82rem; color:#0251B0; font-weight:700;">Compatibilidade: {r.nota_compatibilidade}/100 ({html.escape(faixa)})</div>
      </div>
    </div>
    <div style="font-size:0.88rem; color:#1E293B; line-height:1.65; margin-bottom:14px;">
      {resumo_grifado_html}
    </div>
    <div style="margin-bottom:12px;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#0251B0; margin-bottom:6px;">
        Competências encontradas ({len(r.palavras_chave_encontradas)})
      </div>
      <div>{tags_ok}</div>
    </div>
    <div style="padding-top:12px; border-top:1px solid #C7D1DD;">
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#0251B0; margin-bottom:6px;">
        Pontos fortes confirmados
      </div>
      <ul style="padding-left:18px; margin:0 0 10px 0;">{itens_fortes_html}</ul>
      <div style="font-size:0.74rem; font-weight:800; text-transform:uppercase; color:#0251B0; margin-bottom:6px;">
        Lacunas de atenção
      </div>
      <ul style="padding-left:18px; margin:0;">{itens_lacunas_html}</ul>
    </div>
  </div>
</div>
</div>""",
            unsafe_allow_html=True,
        )

        st.write("")
        col_resumo_box, col_msg_box = st.columns(2, gap="medium")
        with col_resumo_box:
            st.markdown("**Resumo profissional para o topo do currículo (copie em 1 clique):**")
            st.code(r.resumo_profissional_sugerido, language=None)
        with col_msg_box:
            texto_mensagem = r.mensagem_recrutador or (
                f"Olá! Me candidatei à vaga e gostaria de destacar minha experiência com "
                f"{', '.join(r.palavras_chave_encontradas[:4])}. Fico à disposição para conversarmos!"
            )
            st.markdown("**Mensagem curta para enviar ao recrutador (LinkedIn / Candidatura):**")
            st.code(texto_mensagem, language=None)

    st.write("")

    # -------------------------------------------------------------------------
    # CARTÃO 4: CHECKLIST INTERATIVO DE REVISÃO ANTES DE ENVIAR
    # -------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown(
            """<div id="card-checklist" style="padding: 8px 10px 4px 10px;">
<span class="js-category-pill">Revisão Final</span>
<h2 style="font-size:1.5rem; font-weight:800; color:#0F172A; margin:12px 0 4px 0; letter-spacing:-0.025em;">
  Lista de verificação antes de enviar seu currículo
</h2>
<p style="font-size:0.92rem; color:#64748B; margin:0 0 12px 0;">
  Marque cada etapa conforme atualiza seu arquivo para garantir que nada ficou para trás:
</p>
</div>""",
            unsafe_allow_html=True,
        )

        chk_1 = st.checkbox("1. Substituí o resumo do topo do currículo pelo novo resumo direcionado à vaga")
        chk_2 = st.checkbox("2. Incluí as palavras-chave ausentes que eu realmente domino nas minhas experiências")
        chk_3 = st.checkbox("3. Troquei os marcadores entre [colchetes] das sugestões pelos meus números reais")
        chk_4 = st.checkbox("4. Salvei o arquivo final em PDF com texto selecionável (não escaneado)")

        concluidos = sum([chk_1, chk_2, chk_3, chk_4])
        st.progress(concluidos / 4)

        col_prog_txt, col_dl_fim = st.columns([2, 1], vertical_alignment="center")
        with col_prog_txt:
            if concluidos == 4:
                st.success("Tudo pronto! Seu currículo está revisado e otimizado para enviar na candidatura.")
            else:
                st.caption(f"Progresso da sua revisão: {concluidos} de 4 etapas concluídas.")
        with col_dl_fim:
            st.download_button(
                "↓ Baixar currículo e análise (.md)",
                resultado_para_markdown(r),
                file_name="analise-curriculo.md",
                mime="text/markdown",
                use_container_width=True,
                key="dl_bottom",
            )

st.write("")

# -------------------------------------------------------------------------
# SEÇÃO DE DÚVIDAS FREQUENTES (FAQ) NO RODAPÉ (ESTILO JOBSTEP)
# -------------------------------------------------------------------------
st.markdown(
    """<div style="margin: 24px 0 12px 0;">
<span class="js-category-pill">Dúvidas Frequentes</span>
<h2 style="font-size:1.55rem; font-weight:800; color:#0F172A; margin:10px 0 4px 0; letter-spacing:-0.025em;">
  Perguntas frequentes sobre a triagem de currículos
</h2>
</div>""",
    unsafe_allow_html=True,
)

with st.expander("1. O que é a triagem automática de currículos (ATS) e como a nota é calculada?"):
    st.write(
        "Sistemas de rastreamento de candidatos (ATS) são plataformas usadas por empresas para filtrar currículos "
        "antes da leitura humana. Aqui, a nota de 0 a 100 segue pesos fixos e transparentes: 50% para requisitos "
        "obrigatórios atendidos, 20% para requisitos desejáveis, 20% para compatibilidade de senioridade e 10% para "
        "clareza e estrutura do texto."
    )

with st.expander("2. Meus dados pessoais ou meu arquivo enviado ficam salvos no site?"):
    st.write(
        "Não. O arquivo enviado (PDF, Word .docx ou .txt) é lido apenas na memória durante a sua sessão. Além disso, "
        "a proteção LGPD oculta automaticamente CPF, e-mail e telefone antes de enviar o texto para análise da IA."
    )

with st.expander("3. Devo adicionar todas as palavras-chave ausentes no meu currículo?"):
    st.write(
        "Adicione apenas as ferramentas, tecnologias ou competências com as quais você realmente já teve contato "
        "(em trabalho, estágio, faculdade ou projetos práticos). A regra principal da ferramenta é nunca inventar "
        "fatos: o objetivo é ajudar você a lembrar de termos importantes que esqueceu de citar."
    )
