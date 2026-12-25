"""Tabela de controle no SQL Server.

O registro usa IF NOT EXISTS com UPDLOCK + HOLDLOCK: a leitura já trava a faixa
da chave até o fim da transação. Assim, se duas execuções do robô terminarem o
mesmo arquivo ao mesmo tempo, só uma insere (sem duplicar e sem erro de chave).
"""
from datetime import date
from typing import Any

from src.config.settings import TABELA_CONTROLE
from src.domain.relatorio import STATUS_CONCLUIDOS
from src.interfaces.icontrole_repository import IControleExecucaoRepository


class ControleSqlServerRepository(IControleExecucaoRepository):
    def __init__(self, nome_tabela: str = TABELA_CONTROLE):
        self.nome_tabela = nome_tabela

    def listar_arquivos_processados(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
    ) -> set[str]:
        with conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT NM_ARQUIVO_LOGICO
                FROM {self.nome_tabela} WITH(NOLOCK)
                WHERE DT_REFERENCIA = ?
                  AND NM_PRODUTO = ?
                  AND NM_DESTINO = ?
                  AND NM_PERIODO_EXECUCAO = ?
                  AND NM_CEDENTE = ?
                  AND ST_REGISTRO IN (?, ?)
                """,
                (
                    data_referencia,
                    produto,
                    destino,
                    periodo_execucao,
                    cedente,
                    *STATUS_CONCLUIDOS,
                ),
            )
            return {row[0] for row in cursor.fetchall()}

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
        with conn.cursor() as cursor:
            cursor.execute(
                f"""
                IF NOT EXISTS (
                    SELECT 1
                    FROM {self.nome_tabela} WITH(UPDLOCK, HOLDLOCK)
                    WHERE DT_REFERENCIA = ?
                      AND NM_PRODUTO = ?
                      AND NM_DESTINO = ?
                      AND NM_PERIODO_EXECUCAO = ?
                      AND NM_CEDENTE = ?
                      AND NM_ARQUIVO_LOGICO = ?
                )
                BEGIN
                    INSERT INTO {self.nome_tabela} (
                        DT_REFERENCIA,
                        NM_PRODUTO,
                        NM_DESTINO,
                        NM_PERIODO_EXECUCAO,
                        NM_CEDENTE,
                        NM_ARQUIVO_LOGICO,
                        ST_REGISTRO,
                        NM_ARQUIVO,
                        DS_CAMINHO_DESTINO
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                END
                """,
                (
                    data_referencia,
                    produto,
                    destino,
                    periodo_execucao,
                    cedente,
                    arquivo_logico,
                    data_referencia,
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
