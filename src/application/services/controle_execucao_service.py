"""Regras de janela de execução e controle do que já foi processado.

O robô roda várias vezes ao dia (agendado), mas só baixa quando está dentro da
janela certa e quando o arquivo daquela janela ainda não foi concluído.
"""
from collections.abc import Callable
from datetime import date, datetime, time
from typing import Any

from src.domain.relatorio import Periodo
from src.interfaces.icontrole_repository import IControleExecucaoRepository

# Destino principal: 2 entregas por dia
INICIO_MANHA = time(8, 30)
INICIO_TARDE = time(14, 0)
FIM_TARDE = time(18, 0)

# Destino secundário: 1 entrega por dia
INICIO_SECUNDARIO = time(6, 30)
FIM_SECUNDARIO = time(18, 0)


class ControleExecucaoService:
    def __init__(self, repositorio: IControleExecucaoRepository, relogio: Callable[[], datetime] = datetime.now):
        self.repositorio = repositorio
        self.relogio = relogio

    def obter_data_referencia(self, agora: datetime | None = None) -> date:
        instante = agora or self.relogio()
        return instante.date()

    def obter_periodo_principal_atual(self, agora: datetime | None = None) -> str | None:
        instante = agora or self.relogio()
        horario = instante.time()

        if INICIO_TARDE <= horario <= FIM_TARDE:
            return Periodo.TARDE
        if INICIO_MANHA <= horario < INICIO_TARDE:
            return Periodo.MANHA
        return None

    def deve_processar_secundario(self, agora: datetime | None = None) -> bool:
        instante = agora or self.relogio()
        return INICIO_SECUNDARIO <= instante.time() <= FIM_SECUNDARIO

    def listar_arquivos_processados(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
    ) -> set[str]:
        return self.repositorio.listar_arquivos_processados(
            conn, data_referencia, produto, destino, periodo_execucao, cedente
        )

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
        self.repositorio.registrar_arquivo_processado(
            conn,
            data_referencia,
            produto,
            destino,
            periodo_execucao,
            cedente,
            arquivo_logico,
            status_registro,
            nome_arquivo,
            caminho_destino,
        )
