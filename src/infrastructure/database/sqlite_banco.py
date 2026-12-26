"""Banco local em SQLite para a demo e os testes.

Implementa os mesmos contratos do SQL Server: credenciais do portal por cedente,
tabela de controle e as procedures de pós-processamento (só registradas).
A idempotência do controle vem de um índice UNIQUE + INSERT OR IGNORE, o
equivalente local do IF NOT EXISTS com UPDLOCK/HOLDLOCK.
"""
import sqlite3
from datetime import date
from typing import Any

from src.domain.relatorio import STATUS_CONCLUIDOS
from src.interfaces.ibanco_service import IBancoService
from src.interfaces.icontrole_repository import IControleExecucaoRepository
from src.utils.log_utils import obter_logger

log = obter_logger()

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS credenciais_portal (
    nm_cedente TEXT PRIMARY KEY,
    ds_url     TEXT NOT NULL,
    nm_usuario TEXT NOT NULL,
    ds_senha   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS controle_arquivos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    dt_referencia       TEXT NOT NULL,
    nm_produto          TEXT NOT NULL,
    nm_destino          TEXT NOT NULL,
    nm_periodo_execucao TEXT NOT NULL,
    nm_cedente          TEXT NOT NULL,
    nm_arquivo_logico   TEXT NOT NULL,
    st_registro         TEXT NOT NULL,
    nm_arquivo          TEXT,
    ds_caminho_destino  TEXT,
    dt_inclusao         TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (dt_referencia, nm_produto, nm_destino, nm_periodo_execucao, nm_cedente, nm_arquivo_logico)
);
"""


class BancoSqlite(IBancoService):
    def __init__(self, caminho: str):
        self.caminho = caminho
        self.procedures_executadas: list[str] = []
        with sqlite3.connect(self.caminho) as conn:
            conn.executescript(_ESQUEMA)

    def cadastrar_credencial(self, cedente: str, url: str, usuario: str, senha: str) -> None:
        with sqlite3.connect(self.caminho) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO credenciais_portal VALUES (?, ?, ?, ?)",
                (cedente, url, usuario, senha),
            )

    def conectar(self) -> sqlite3.Connection:
        return sqlite3.connect(self.caminho)

    def conectar_banco(self, servidor: str | None, banco: str) -> sqlite3.Connection:
        return self.conectar()

    def obter_parametros_conexao(self, conn: Any, cedente: str) -> dict[str, str] | None:
        row = conn.execute(
            "SELECT ds_url, nm_usuario, ds_senha FROM credenciais_portal WHERE nm_cedente = ?",
            (cedente,),
        ).fetchone()
        if row:
            return {"url": row[0], "usuario": row[1], "senha": row[2]}
        return None

    def executar_proc(self, conn: Any, nome_proc: str) -> None:
        log.info(f"Executando procedure: {nome_proc}")
        self.procedures_executadas.append(nome_proc)

    def executar_proc_em_banco_externo(self, servidor: str | None, banco: str, nome_proc: str) -> None:
        self.executar_proc(None, nome_proc)


class ControleSqliteRepository(IControleExecucaoRepository):
    def listar_arquivos_processados(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
    ) -> set[str]:
        rows = conn.execute(
            """
            SELECT nm_arquivo_logico FROM controle_arquivos
            WHERE dt_referencia = ? AND nm_produto = ? AND nm_destino = ?
              AND nm_periodo_execucao = ? AND nm_cedente = ?
              AND st_registro IN (?, ?)
            """,
            (data_referencia.isoformat(), produto, destino, periodo_execucao, cedente, *STATUS_CONCLUIDOS),
        ).fetchall()
        return {row[0] for row in rows}

    def registrar_arquivo_processado(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
        arquivo_logico: str,
        status_registro: str,
        nome_arquivo: str,
        caminho_destino: str | None,
    ) -> None:
        conn.execute(
            """
            INSERT OR IGNORE INTO controle_arquivos (
                dt_referencia, nm_produto, nm_destino, nm_periodo_execucao, nm_cedente,
                nm_arquivo_logico, st_registro, nm_arquivo, ds_caminho_destino
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data_referencia.isoformat(),
                produto,
                destino,
                periodo_execucao,
                cedente,
                arquivo_logico,
                status_registro,
                nome_arquivo,
                caminho_destino,
            ),
        )
        conn.commit()


def contar_registros_por_status(caminho: str) -> dict[str, int]:
    with sqlite3.connect(caminho) as conn:
        rows = conn.execute("SELECT st_registro, COUNT(*) FROM controle_arquivos GROUP BY st_registro").fetchall()
    return {status: total for status, total in rows}
