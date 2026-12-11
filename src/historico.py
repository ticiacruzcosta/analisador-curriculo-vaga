"""Histórico local de análises em SQLite.

Guarda apenas metadados e o resultado (nunca o texto bruto do currículo), para
permitir acompanhar a evolução da nota entre versões do currículo.
"""

import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.analyzer import ResultadoAnalise

CAMINHO_PADRAO = Path("data") / "historico.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS analises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    criado_em TEXT NOT NULL,
    rotulo TEXT NOT NULL,
    nota INTEGER NOT NULL,
    encontradas INTEGER NOT NULL,
    ausentes INTEGER NOT NULL,
    resultado_json TEXT NOT NULL
)
"""


@dataclass(frozen=True)
class RegistroHistorico:
    id: int
    criado_em: datetime
    rotulo: str
    nota: int
    encontradas: int
    ausentes: int

    def resultado(self, caminho: Path | str = CAMINHO_PADRAO) -> ResultadoAnalise:
        with closing(_conectar(caminho)) as con:
            linha = con.execute("SELECT resultado_json FROM analises WHERE id = ?", (self.id,)).fetchone()
        return ResultadoAnalise.model_validate_json(linha[0])


def _conectar(caminho: Path | str) -> sqlite3.Connection:
    destino = Path(caminho)
    if str(caminho) != ":memory:":
        destino.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(caminho))
    con.execute(_SCHEMA)
    return con


def salvar_analise(resultado: ResultadoAnalise, rotulo: str, caminho: Path | str = CAMINHO_PADRAO) -> int:
    rotulo_limpo = (rotulo or "").strip()[:80] or "Sem rótulo"
    with closing(_conectar(caminho)) as con, con:
        cursor = con.execute(
            "INSERT INTO analises (criado_em, rotulo, nota, encontradas, ausentes, resultado_json) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                rotulo_limpo,
                resultado.nota_compatibilidade,
                len(resultado.palavras_chave_encontradas),
                len(resultado.palavras_chave_ausentes),
                resultado.model_dump_json(),
            ),
        )
        return int(cursor.lastrowid or 0)


def listar_analises(limite: int = 50, caminho: Path | str = CAMINHO_PADRAO) -> list[RegistroHistorico]:
    with closing(_conectar(caminho)) as con:
        linhas = con.execute(
            "SELECT id, criado_em, rotulo, nota, encontradas, ausentes FROM analises ORDER BY id DESC LIMIT ?",
            (limite,),
        ).fetchall()
    return [
        RegistroHistorico(id=i, criado_em=datetime.fromisoformat(c), rotulo=r, nota=n, encontradas=e, ausentes=a)
        for i, c, r, n, e, a in linhas
    ]


def limpar_historico(caminho: Path | str = CAMINHO_PADRAO) -> None:
    with closing(_conectar(caminho)) as con, con:
        con.execute("DELETE FROM analises")


def historico_ativo() -> bool:
    """Histórico é opt-in (HISTORICO_LOCAL=1): em servidor compartilhado ficaria visível a todos."""
    return os.getenv("HISTORICO_LOCAL", "").strip() == "1"
