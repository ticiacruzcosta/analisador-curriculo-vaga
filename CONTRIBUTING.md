# Como contribuir

1. Crie o ambiente e instale as dependências de desenvolvimento:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows (Linux/macOS: source .venv/bin/activate)
   pip install -r requirements-dev.txt
   ```

2. Antes de abrir um pull request, rode as mesmas verificações da CI:

   ```bash
   ruff check . && ruff format --check .
   mypy src api
   pytest --cov-fail-under=75
   ```

3. Use mensagens de commit no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/)
   (`feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`).

4. Nunca inclua currículos reais, chaves de API ou o arquivo `.env` no repositório.
