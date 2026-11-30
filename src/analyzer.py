import hashlib
import os
import re

from pydantic import BaseModel, Field, ValidationError, field_validator

from src.prompts import PROMPT_USUARIO, SYSTEM_PROMPT

DEFAULT_MODEL = "local-ats"
MAX_CHARS = 15_000
SCHEMA_VERSION = 2
_MODELO_REGEX = re.compile(r"^[a-zA-Z0-9._/-]{3,64}$")

_REGEX_CPF_FORMATADO = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_REGEX_CPF_ROTULADO = re.compile(r"(?i)(\bcpf\s*[:\-]?\s*)\d{11}\b")
_REGEX_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_REGEX_TELEFONE_BR = re.compile(
    r"(?:(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)(?:9\s*)?\d{4}\s*[-.\s]\s*\d{4})\b"
)

_STOPWORDS_PT = {
    "para", "como", "mais", "pelo", "pela", "pelos", "pelas", "este", "esta",
    "isso", "entre", "sobre", "após", "até", "desde", "sem", "com", "sob",
    "seu", "sua", "seus", "suas", "nosso", "nossa", "nossos", "nossas",
    "que", "quem", "qual", "quais", "onde", "quando", "como", "porque",
    "uma", "umas", "uns", "dos", "das", "nos", "nas", "aos", "por", "não",
    "sim", "ser", "ter", "estar", "fazer", "poder", "dever", "ir", "vir",
    "vaga", "empresa", "trabalho", "equipe", "time", "área", "áreas",
    "requisitos", "obrigatórios", "desejáveis", "diferenciais", "responsabilidades",
    "experiência", "conhecimento", "conhecimentos", "domínio", "noções",
    "buscamos", "procuramos", "profissional", "pessoa", "candidato", "candidata",
    "atuar", "atuação", "desenvolver", "manter", "garantir", "apoiar", "realizar",
    "criar", "criação", "boa", "bom", "boas", "bons", "grande", "grandes",
    "dia", "anos", "ano", "meses", "mês", "nível", "júnior", "pleno", "sênior",
    "junior", "senior", "completo", "completa", "superior", "cursando", "formação",
    "graduação", "ensino", "rotinas", "prática", "prático", "uso", "utilizando",
}

_CATALOGO_COMPETENCIAS = [
    "Python", "Java", "JavaScript", "TypeScript", "SQL", "PostgreSQL", "MySQL",
    "MongoDB", "Redis", "APIs REST", "API REST", "REST", "GraphQL", "FastAPI",
    "Django", "Flask", "Spring Boot", "Node.js", "React", "Next.js", "Vue.js",
    "Angular", "HTML", "CSS", "Tailwind", "Git", "GitHub", "GitLab", "Docker",
    "Kubernetes", "AWS", "Azure", "GCP", "Linux", "CI/CD", "Integração contínua",
    "pytest", "Testes automatizados", "Testes unitários", "TDD", "Scrum", "Kanban",
    "Agile", "Figma", "UI/UX", "Design System", "Sistema de Design", "Sistemas de Design",
    "Prototipação", "Protótipos navegáveis", "Pesquisa com usuários", "Testes de usabilidade",
    "Acessibilidade", "Fluxos de navegação", "Wireframes", "Excel", "Power BI",
    "Tableau", "Pandas", "NumPy", "Scikit-learn", "Machine Learning", "Dados",
    "ETL", "ERP", "Sistema ERP", "SAP", "TOTVS", "Salesforce", "CRM",
    "Atendimento ao cliente", "Notas fiscais", "Contas a pagar", "Contas a receber",
    "Faturamento", "Fluxo de caixa", "Relatórios", "Indicadores de desempenho",
    "KPIs", "Rotinas administrativas", "Gestão de estoque", "Compras",
    "Comunicação", "Inglês", "Espanhol", "Pacote Office", "Word",
]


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
        description="Mensagem curta de 3 a 4 linhas para enviar ao recrutador no LinkedIn ou na candidatura",
    )

    @field_validator("nota_compatibilidade")
    @classmethod
    def limitar_nota(cls, v: int) -> int:
        return max(0, min(100, v))


def criar_cliente(api_key: str | None = None):
    chave = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not chave or chave == "cole_sua_chave_aqui":
        return None
    try:
        from google import genai
        return genai.Client(api_key=chave)
    except Exception:
        return None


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


def gerar_hash_analise(curriculo: str, vaga: str, modelo: str = DEFAULT_MODEL) -> str:
    payload = f"{SCHEMA_VERSION}||{modelo.strip()}||{curriculo.strip()[:MAX_CHARS]}||{vaga.strip()[:MAX_CHARS]}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def traduzir_erro_api(erro: Exception) -> str:
    bruto = str(erro)
    baixo = bruto.lower()

    if "api_key_invalid" in baixo or "api key not valid" in baixo or "401" in baixo or "403" in baixo:
        return "A chave configurada é inválida ou não tem permissão."
    if "resource_exhausted" in baixo or "quota" in baixo or "429" in baixo:
        return "Limite de requisições atingido (cota excedida). Aguarde alguns instantes e tente novamente."
    if "not_found" in baixo or "404" in baixo or "is not found for api version" in baixo:
        return "O modelo configurado não foi encontrado."
    if "timed out" in baixo or "timeout" in baixo or "connection" in baixo:
        return "Falha de conexão. Verifique sua internet e tente novamente."

    if "{" in bruto or "traceback" in baixo or "http" in baixo:
        return "Não foi possível concluir a análise externa no momento. Tente novamente em instantes."

    return f"Falha ao processar: {bruto}"


def parse_resposta(texto: str) -> ResultadoAnalise:
    limpo = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texto or "").strip())
    try:
        return ResultadoAnalise.model_validate_json(limpo)
    except (ValidationError, ValueError) as e:
        raise AnaliseError(
            "A resposta recebida está fora do formato esperado. Tente novamente."
        ) from e


def _extrair_termos_vaga(vaga: str) -> list[str]:
    encontrados_catalogo: list[str] = []
    vaga_lower = vaga.lower()

    for termo in _CATALOGO_COMPETENCIAS:
        padrao = re.compile(rf"(?<![\w/]){re.escape(termo.lower())}(?![\w/])")
        if padrao.search(vaga_lower):
            if not any(termo.lower() in existente.lower() and termo.lower() != existente.lower() for existente in encontrados_catalogo):
                encontrados_catalogo.append(termo)

    if len(encontrados_catalogo) >= 4:
        return encontrados_catalogo[:14]

    palavras = re.findall(r"\b[A-Za-zÀ-ÿ0-9+#./-]{3,24}\b", vaga)
    extras: list[str] = []
    for p in palavras:
        p_limpa = p.strip(".,;:()-/")
        p_low = p_limpa.lower()
        if (
            len(p_limpa) >= 3
            and p_low not in _STOPWORDS_PT
            and not p_limpa.isdigit()
            and p_low not in {t.lower() for t in encontrados_catalogo + extras}
        ):
            extras.append(p_limpa)
        if len(encontrados_catalogo) + len(extras) >= 12:
            break

    return encontrados_catalogo + extras


def analisar_local(curriculo: str, vaga: str) -> ResultadoAnalise:
    termos_vaga = _extrair_termos_vaga(vaga)
    cv_lower = curriculo.lower()

    encontradas: list[str] = []
    ausentes: list[str] = []

    for termo in termos_vaga:
        padrao = re.compile(rf"(?<![\w/]){re.escape(termo.lower())}(?![\w/])")
        if padrao.search(cv_lower):
            encontradas.append(termo)
        else:
            ausentes.append(termo)

    total = max(1, len(encontradas) + len(ausentes))
    proporcao = len(encontradas) / total

    linhas_cv = [ln.strip(" -•\t") for ln in curriculo.splitlines() if len(ln.strip(" -•\t")) >= 25]
    tem_estrutura = 10 if len(linhas_cv) >= 4 else 6
    tem_numeros = 10 if re.search(r"\b\d+\s*(?:%|anos?|meses|projetos?|clientes?|usuários?)\b", cv_lower) else 5
    nota = round((proporcao * 80) + tem_estrutura + tem_numeros)
    nota = max(18, min(96, nota))

    if encontradas:
        principais_ok = ", ".join(encontradas[:5])
        pontos_fortes = [
            f"Comprova alinhamento direto com os termos exigidos na vaga: {principais_ok}.",
        ]
        if len(linhas_cv) >= 3:
            pontos_fortes.append("Estrutura do currículo organizada em blocos fáceis de ler pelos filtros de triagem.")
        if re.search(r"\b\d+\s*(?:anos?|meses)\b", cv_lower):
            pontos_fortes.append("Tempo de experiência explícito no texto, facilitando a validação de senioridade.")
    else:
        pontos_fortes = [
            "O currículo possui histórico descrito, mas utiliza termos diferentes dos que aparecem no anúncio da vaga."
        ]

    if ausentes:
        lacunas = [
            f"O currículo não menciona explicitamente: {', '.join(ausentes[:4])}."
        ]
        if len(ausentes) > 4:
            lacunas.append(f"Termos complementares do anúncio também ausentes: {', '.join(ausentes[4:8])}.")
    else:
        lacunas = [
            "Todos os termos principais identificados na vaga já constam no currículo. Foque em detalhar resultados numéricos."
        ]

    melhorias: list[Melhoria] = []
    candidatos_reescrita = [
        ln for ln in linhas_cv
        if not ln.lower().startswith(("formação", "graduação", "habilidades", "competências", "resumo:"))
    ] or linhas_cv

    for idx, trecho in enumerate(candidatos_reescrita[:3]):
        termo_foco = ausentes[idx] if idx < len(ausentes) else (encontradas[idx] if idx < len(encontradas) else "requisitos da vaga")
        trecho_sem_ponto = trecho.rstrip(".")
        sugestao = (
            f"{trecho_sem_ponto}, aplicando {termo_foco} e alcançando [inclua o resultado ou número atingido]."
        )
        motivo = (
            f"Conecta sua experiência real ao termo '{termo_foco}' buscado na triagem e abre espaço para um dado concreto."
        )
        melhorias.append(
            Melhoria(
                trecho_original=trecho,
                sugestao=sugestao,
                motivo=motivo,
            )
        )

    if not melhorias:
        melhorias.append(
            Melhoria(
                trecho_original=curriculo.strip()[:120],
                sugestao=f"Atuação prática com {', '.join((encontradas or termos_vaga)[:3])}, entregando [inclua o resultado obtido].",
                motivo="Destaca logo no início os termos principais cobrados no anúncio da vaga.",
            )
        )

    primeira_linha_vaga = next((ln.strip() for ln in vaga.splitlines() if len(ln.strip()) >= 5), "a vaga anunciada")
    termos_resumo = ", ".join((encontradas or termos_vaga)[:5]) or "as competências exigidas"

    if encontradas and ausentes:
        resumo = (
            f"O currículo apresenta compatibilidade de {nota}/100 com a descrição da vaga, confirmando termos como "
            f"{', '.join(encontradas[:4])}. Para subir na triagem, inclua referências a {', '.join(ausentes[:3])} "
            f"caso você já tenha experiência prática com esses itens."
        )
    elif encontradas:
        resumo = (
            f"Excelente aderência ({nota}/100): o currículo contempla os termos centrais da vaga ({', '.join(encontradas[:5])}). "
            f"Recomenda-se apenas reforçar indicadores e resultados numéricos em cada experiência."
        )
    else:
        resumo = (
            f"Baixa aderência textual ({nota}/100): os termos principais do anúncio ({', '.join(ausentes[:4])}) "
            f"não foram localizados no currículo enviado. Adapte o vocabulário das suas experiências ao anúncio."
        )

    resumo_profissional = (
        f"Profissional com experiência prática em {termos_resumo} e histórico voltado para {primeira_linha_vaga}. "
        f"Foco em entregas organizadas, resolução de problemas e aplicação direta dos requisitos técnicos da área."
    )

    mensagem_recrutador = (
        f"Olá! Me candidatei à oportunidade de {primeira_linha_vaga} e gostaria de destacar minha experiência prática "
        f"com {termos_resumo}. Fico à disposição para conversarmos sobre como posso contribuir com a equipe!"
    )

    return ResultadoAnalise(
        nota_compatibilidade=nota,
        resumo=resumo,
        pontos_fortes=pontos_fortes,
        palavras_chave_encontradas=encontradas,
        palavras_chave_ausentes=ausentes,
        lacunas=lacunas,
        melhorias=melhorias,
        resumo_profissional_sugerido=resumo_profissional,
        mensagem_recrutador=mensagem_recrutador,
    )


def analisar(curriculo: str, vaga: str, cliente=None, modelo: str | None = None) -> ResultadoAnalise:
    if len(curriculo.strip()) < 50:
        raise AnaliseError("O currículo está muito curto. Envie o arquivo ou cole o texto completo.")
    if len(vaga.strip()) < 30:
        raise AnaliseError("A descrição da vaga está muito curta. Cole o texto completo da vaga.")

    modelo_escolhido = (modelo or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)).strip()
    if not _MODELO_REGEX.match(modelo_escolhido):
        raise ConfigError("Identificador de configuração inválido.")

    if cliente is None:
        return analisar_local(curriculo, vaga)

    try:
        from google.genai import types
        resposta = cliente.models.generate_content(
            model=modelo_escolhido,
            contents=montar_prompt(curriculo, vaga),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=ResultadoAnalise,
                temperature=0.2,
            ),
        )
    except Exception as e:
        raise AnaliseError(traduzir_erro_api(e)) from e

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
        + (f"\n## Mensagem para o recrutador\n{r.mensagem_recrutador}\n" if r.mensagem_recrutador else "")
    )
