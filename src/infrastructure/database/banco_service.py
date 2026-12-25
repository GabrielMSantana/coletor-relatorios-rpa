# Acesso ao SQL Server
from typing import Any

import pyodbc

from src.config.settings import DB_DRIVER, DB_NAME, DB_PASSWORD, DB_SERVER, DB_USER, TABELA_CREDENCIAIS
from src.interfaces.ibanco_service import IBancoService
from src.utils.log_utils import obter_logger

log = obter_logger()


class BancoService(IBancoService):

    def conectar(self) -> Any:
        return self.conectar_banco(servidor=DB_SERVER, banco=DB_NAME)

    def conectar_banco(self, servidor: str | None, banco: str) -> Any:
        return pyodbc.connect(
            f"DRIVER={{{DB_DRIVER}}};"
            f"SERVER={servidor};"
            f"DATABASE={banco};"
            f"UID={DB_USER};"
            f"PWD={DB_PASSWORD}",
            autocommit=True,
        )

    def obter_parametros_conexao(self, conn: Any, cedente: str) -> dict[str, str] | None:
        with conn.cursor() as cursor:
            cursor.execute(
                f"SELECT DS_URL, NM_USUARIO, DS_SENHA FROM {TABELA_CREDENCIAIS} WITH(NOLOCK) WHERE NM_CEDENTE = ?",
                (cedente,),
            )
            row = cursor.fetchone()
            if row:
                return {
                    "url": row[0],
                    "usuario": row[1],
                    "senha": row[2],
                }
        return None

    def executar_proc(self, conn: Any, nome_proc: str) -> None:
        with conn.cursor() as cursor:
            log.info(f"Executando procedure: {nome_proc}")
            cursor.execute(f"EXEC {nome_proc}")
            conn.commit()

    def executar_proc_em_banco_externo(self, servidor: str | None, banco: str, nome_proc: str) -> None:
        conn = self.conectar_banco(servidor, banco)
        try:
            self.executar_proc(conn, nome_proc)
        finally:
            conn.close()
