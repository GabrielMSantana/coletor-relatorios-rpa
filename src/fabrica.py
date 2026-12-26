"""Monta os executores com as dependências de produção.

É o único lugar que conhece as classes concretas (SQL Server, SMB, Chrome).
A demo e os testes montam os mesmos executores com adapters locais.
"""
import json
import os

from src.application.executors.acordos import ExecutorAcordos
from src.application.executors.base import ExecutorBase
from src.application.executors.fluxo import ExecutorFluxo
from src.application.executors.pagamentos import ExecutorPagamentos
from src.application.services.controle_execucao_service import ControleExecucaoService
from src.application.services.downloader import Downloader
from src.config import settings
from src.domain.relatorio import Produto


def criar_executor_producao(produto: str) -> ExecutorBase:
    # imports aqui para que demo e testes não precisem de pyodbc/smbprotocol/Chrome
    from src.infrastructure.browser.navegador import Navegador
    from src.infrastructure.database.banco_service import BancoService
    from src.infrastructure.database.controle_sql_server_repository import ControleSqlServerRepository
    from src.infrastructure.storage.smb_service import SMBService

    if not settings.CEDENTES:
        raise ValueError("Defina CEDENTES no .env (ex.: CEDENTES=CREDOR_A_GRUPO1,CREDOR_B_GRUPO1).")

    smb_service = SMBService()
    os.makedirs(settings.PASTA_ARQUIVOS, exist_ok=True)
    dependencias = dict(
        banco_service=BancoService(),
        navegador=Navegador(),
        controle_execucao_service=ControleExecucaoService(ControleSqlServerRepository()),
        downloader=Downloader(
            smb_service,
            pasta_download=settings.PASTA_ARQUIVOS,
            nomes_curtos_cedentes=json.loads(os.getenv("NOMES_CURTOS_CEDENTES", "{}")),
        ),
        diretorio_download=settings.PASTA_ARQUIVOS,
        cedentes=settings.CEDENTES,
    )

    if produto == Produto.FLUXO:
        return ExecutorFluxo(**dependencias)

    classe, procedure = {
        Produto.ACORDOS: (ExecutorAcordos, settings.PROC_POS_ACORDOS),
        Produto.PAGAMENTOS: (ExecutorPagamentos, settings.PROC_POS_PAGAMENTOS),
    }[produto]
    return classe(
        servidor_pos_processamento=settings.DB_SERVER_POS_PROCESSAMENTO,
        banco_pos_processamento=settings.DB_NAME_POS_PROCESSAMENTO,
        procedure_pos_processamento=procedure,
        **dependencias,
    )
