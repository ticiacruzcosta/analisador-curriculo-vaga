# ADR 0002 — Privacidade por Padrão (LGPD) e Histórico Local Opt-in

- **Status:** Aceito
- **Data:** 2026-12-12

## Contexto
Currículos contêm dados pessoais sensíveis (CPF, e-mail, telefone) e a aplicação é executada tanto localmente quanto em hospedagem compartilhada (Streamlit Community Cloud).

## Decisão
1. Ativar por padrão o mascaramento de CPF, e-mail e telefone antes do envio à API de IA, tanto na análise individual quanto no ranking de vagas e na API REST.
2. Nunca persistir o arquivo enviado nem o texto bruto do currículo em disco ou banco de dados.
3. Manter o histórico em SQLite como **opt-in** (`HISTORICO_LOCAL=1`), armazenando apenas metadados e o JSON do resultado.

## Consequências
- **Positivas:** reduz drasticamente o risco de exposição acidental de dados pessoais em ambientes compartilhados e facilita conformidade com princípios da LGPD (minimização de dados).
- **Trade-offs:** na versão hospedada pública, usuários não mantêm histórico entre sessões sem autenticação.
