# ADR 0003 — Defesa Anti-SSRF e Limites Defensivos no Parsing de Arquivos

- **Status:** Aceito
- **Data:** 2026-12-12

## Contexto
A aplicação aceita uploads de PDF/DOCX/TXT e URLs externas para importação de vagas. Entradas não confiáveis podem causar ataques de SSRF (acesso a serviços internos/metadados de nuvem), esgotamento de memória (ZIP bombs em `.docx`) ou travamento do servidor.

## Decisão
1. **Importação por URL (`src/vaga_url.py`):** aceitar apenas `http`/`https`, resolver o DNS previamente e exigir `ip.is_global` para todos os endereços resolvidos, desabilitar redirecionamentos automáticos, validar `Content-Type` (`text/html`/`text/plain`) e limitar o download a 1 MB com timeout de 10s.
2. **Parsing de arquivos (`src/pdf_utils.py`):** limitar uploads a 5 MB e 15 páginas em PDF, rejeitar PDFs criptografados e verificar o tamanho descomprimido (`file_size <= 10 MB`) de `word/document.xml` antes de carregar `.docx` em memória.

## Consequências
- **Positivas:** mitiga vetores clássicos de SSRF e negação de serviço (DoS) sem dependências pesadas.
- **Trade-offs:** páginas de vagas que dependem de renderização JavaScript ou autenticação (como LinkedIn) não são importadas automaticamente; o usuário recebe orientação clara para colar o texto.
