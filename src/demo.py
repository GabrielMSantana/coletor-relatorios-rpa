"""Modo demo: roda o robô de verdade, sem portal real, sem banco e sem rede.

- O portal é um servidor HTTP local com as mesmas telas que o robô navega.
- O navegador é o Chromium do Playwright (o mesmo código de login e download).
- O banco é um SQLite com as credenciais e a tabela de controle.
- O compartilhamento SMB é uma pasta local.

Cenário: 3 cedentes.
- CREDOR_ALFA: tudo disponível.
- CREDOR_BETA: o portal não tem acordos para ele (vira INDISPONIVEL).
- CREDOR_GAMA: senha errada no banco (o robô pula o cedente sem insistir).

O robô roda 2 vezes seguidas. A segunda rodada mostra a idempotência:
nada é baixado de novo, porque a tabela de controle já tem tudo da janela.
"""
import os
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from datetime import time as hora
from typing import Any

from src.application.executors.acordos import ExecutorAcordos
from src.application.executors.base import ExecutorBase
from src.application.executors.fluxo import ExecutorFluxo
from src.application.executors.pagamentos import ExecutorPagamentos
from src.application.services.controle_execucao_service import ControleExecucaoService
from src.application.services.downloader import Downloader
from src.domain.relatorio import Produto
from src.infrastructure.database.sqlite_banco import BancoSqlite, ControleSqliteRepository, contar_registros_por_status
from src.infrastructure.portal_falso.servidor import PortalFalso, UsuarioPortal
from src.infrastructure.storage.pasta_local_service import PastaLocalService
from src.interfaces.inavegador import INavegador
from src.utils.log_utils import obter_logger

log = obter_logger()

CEDENTES_DEMO = ["CREDOR_ALFA_GRUPO1", "CREDOR_BETA_GRUPO1", "CREDOR_GAMA_GRUPO1"]
NOMES_CURTOS_DEMO = {"ALFA": "Alfa", "BETA": "Beta", "GAMA": "Gama"}


@dataclass
class AmbienteLocal:
    banco: BancoSqlite
    compartilhamento: PastaLocalService
    pasta_download: str
    caminho_banco: str


def preparar_ambiente_local(pasta_saida: str) -> AmbienteLocal:
    for nome in ("arquivos", "compartilhamento", "controle.db"):
        caminho = os.path.join(pasta_saida, nome)
        if os.path.isdir(caminho):
            shutil.rmtree(caminho)
        elif os.path.exists(caminho):
            os.remove(caminho)
    os.makedirs(pasta_saida, exist_ok=True)

    caminho_banco = os.path.join(pasta_saida, "controle.db")
    return AmbienteLocal(
        banco=BancoSqlite(caminho_banco),
        compartilhamento=PastaLocalService(os.path.join(pasta_saida, "compartilhamento")),
        pasta_download=os.path.join(pasta_saida, "arquivos"),
        caminho_banco=caminho_banco,
    )


def montar_executores(
    ambiente: AmbienteLocal,
    navegador: INavegador,
    relogio: Callable[[], datetime],
    cedentes: list[str],
) -> list[ExecutorBase]:
    """Os mesmos executores da produção, com os adapters locais e sem pausas."""
    controle = ControleExecucaoService(ControleSqliteRepository(), relogio=relogio)
    downloader = Downloader(
        ambiente.compartilhamento,
        pasta_download=ambiente.pasta_download,
        nomes_curtos_cedentes=NOMES_CURTOS_DEMO,
        espera_menu_s=0,
        espera_pos_download_s=0,
        delay_retry_s=0,
    )
    dependencias: dict[str, Any] = dict(
        banco_service=ambiente.banco,
        navegador=navegador,
        controle_execucao_service=controle,
        downloader=downloader,
        diretorio_download=ambiente.pasta_download,
        cedentes=cedentes,
        pausa_entre_sessoes_s=0,
    )
    pos = dict(servidor_pos_processamento=None, banco_pos_processamento="PLANEJAMENTO")
    return [
        ExecutorFluxo(**dependencias),
        ExecutorAcordos(procedure_pos_processamento="relatorios.PROCESSAR_ACORDOS", **pos, **dependencias),
        ExecutorPagamentos(procedure_pos_processamento="relatorios.PROCESSAR_PAGAMENTOS", **pos, **dependencias),
    ]


def _arquivos_entregues(raiz: str) -> list[str]:
    encontrados = []
    for pasta, _, arquivos in os.walk(raiz):
        encontrados.extend(os.path.join(pasta, nome) for nome in arquivos if nome.endswith(".csv"))
    return sorted(encontrados)


def _todos_com_ponto_e_virgula(arquivos: list[str]) -> bool:
    for caminho in arquivos:
        with open(caminho, encoding="utf-8") as arquivo:
            cabecalho = arquivo.readline()
        if ";" not in cabecalho or "," in cabecalho:
            return False
    return True


def executar_demo(pasta_saida: str = "demo_saida", *, headless: bool = True) -> dict[str, Any]:
    from src.infrastructure.browser.navegador_playwright import NavegadorPlaywright

    ambiente = preparar_ambiente_local(os.path.abspath(pasta_saida))
    usuarios = {
        "usuario_alfa": UsuarioPortal(senha="senha-demo-alfa"),
        "usuario_beta": UsuarioPortal(senha="senha-demo-beta", produtos_indisponiveis={Produto.ACORDOS}),
        "usuario_gama": UsuarioPortal(senha="senha-demo-gama"),
    }
    # 09:00 de hoje: dentro da janela da manhã do destino principal e da janela do secundário
    relogio = lambda: datetime.combine(date.today(), hora(9, 0))  # noqa: E731

    with PortalFalso(usuarios) as portal:
        ambiente.banco.cadastrar_credencial("CREDOR_ALFA_GRUPO1", portal.url, "usuario_alfa", "senha-demo-alfa")
        ambiente.banco.cadastrar_credencial("CREDOR_BETA_GRUPO1", portal.url, "usuario_beta", "senha-demo-beta")
        ambiente.banco.cadastrar_credencial("CREDOR_GAMA_GRUPO1", portal.url, "usuario_gama", "senha-que-expirou")

        navegador = NavegadorPlaywright(headless=headless)
        executores = montar_executores(ambiente, navegador, relogio, CEDENTES_DEMO)

        inicio = time.perf_counter()
        log.info(">>> 1ª rodada")
        for executor in executores:
            executor.run()
        downloads_rodada_1 = len(portal.downloads)
        sessoes_rodada_1 = navegador.sessoes_abertas
        duracao_1 = time.perf_counter() - inicio

        log.info(">>> 2ª rodada (mesma janela: não deve baixar nada)")
        for executor in executores:
            executor.run()
        downloads_rodada_2 = len(portal.downloads) - downloads_rodada_1
        sessoes_rodada_2 = navegador.sessoes_abertas - sessoes_rodada_1
        logins_recusados = portal.logins_recusados

    arquivos = _arquivos_entregues(ambiente.compartilhamento.raiz)
    resultado = {
        "cedentes": len(CEDENTES_DEMO),
        "duracao_1a_rodada_s": round(duracao_1, 1),
        "downloads_1a_rodada": downloads_rodada_1,
        "downloads_2a_rodada": downloads_rodada_2,
        "navegadores_abertos_1a_rodada": sessoes_rodada_1,
        "navegadores_abertos_2a_rodada": sessoes_rodada_2,
        "logins_recusados": logins_recusados,
        "controle_por_status": contar_registros_por_status(ambiente.caminho_banco),
        "arquivos_entregues": len(arquivos),
        "csv_com_ponto_e_virgula": _todos_com_ponto_e_virgula(arquivos),
        "procedures_pos_processamento": ambiente.banco.procedures_executadas,
        "pasta_saida": ambiente.compartilhamento.raiz,
    }

    print("\n===== RESULTADO DA DEMO =====")
    for chave, valor in resultado.items():
        print(f"{chave}: {valor}")
    print("arquivos:")
    for caminho in arquivos:
        print(f"  {os.path.relpath(caminho, ambiente.compartilhamento.raiz)}")
    print("=============================\n")
    return resultado
