"""Exemplos prontos (currículo, vaga e resultado) para testar sem chave de API."""

from src.analyzer import CriteriosNota, Melhoria, ResultadoAnalise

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
            criterios=CriteriosNota(
                requisitos_obrigatorios=84,
                requisitos_desejaveis=85,
                senioridade=92,
                estrutura_ats=92,
            ),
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
            criterios=CriteriosNota(
                requisitos_obrigatorios=80,
                requisitos_desejaveis=85,
                senioridade=90,
                estrutura_ats=90,
            ),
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
            criterios=CriteriosNota(
                requisitos_obrigatorios=88,
                requisitos_desejaveis=85,
                senioridade=95,
                estrutura_ats=90,
            ),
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
