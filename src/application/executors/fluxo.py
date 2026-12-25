# Orquestrador de fluxo de parcelas
import time
from datetime import date
from typing import Any

from src.application.executors.base import ExecutorBase
from src.application.services.downloader import SessaoNavegadorInvalidaError
from src.domain.relatorio import Destino, Produto
from src.interfaces.inavegador import CredenciaisInvalidasError
from src.utils.datas import get_periodos_fluxo_principal
from src.utils.log_utils import obter_logger

log = obter_logger()


class ExecutorFluxo(ExecutorBase):
    """Fluxo de parcelas.

    Destino principal: histórico de 3 meses (quebrado em blocos de até 31 dias,
    o limite do portal) + o próximo mês, uma vez de manhã e outra à tarde.
    Destino secundário: mês atual, uma vez por dia.
    """

    PRODUTO = Produto.FLUXO

    def tentar_login(self, page: Any, parametros: dict[str, str], cedente: str, tentativas: int = 3) -> Any:
        for i in range(tentativas):
            try:
                log.info(f"[{cedente}] Tentando login... ({i+1}/{tentativas})")
                return self.navegador.realizar_login(page, parametros, cedente)
            except CredenciaisInvalidasError:
                # senha errada não melhora com retry e pode bloquear o usuário
                raise
            except Exception as e:
                log.warning(f"[{cedente}] Falha no login: {e}")
                time.sleep(self.pausa_entre_sessoes_s)
        raise RuntimeError(f"[{cedente}] Falha no login apos {tentativas} tentativas.")

    def tentar_download(
        self, page: Any, inicio: str, fim: str, cedente: str, descricao: str, tentativas: int = 3
    ) -> dict[str, Any] | None:
        for i in range(tentativas):
            try:
                log.info(f"[{cedente}] Tentando baixar periodo: {descricao} ({i+1}/{tentativas})")
                return self.downloader.baixar_fluxo(page, inicio, fim, cedente, descricao)
            except SessaoNavegadorInvalidaError:
                raise
            except Exception as e:
                log.warning(f"[{cedente}] Falha ao baixar periodo {descricao}: {e}")
                time.sleep(self.pausa_entre_sessoes_s)
        raise RuntimeError(f"[{cedente}] Falha no download apos {tentativas} tentativas para {descricao}.")

    def _montar_pendencias_principal(
        self, conn: Any, data_referencia: date, periodo_execucao: str | None, cedente: str
    ) -> list[dict[str, Any]]:
        if not periodo_execucao:
            return []

        processados = self.controle_execucao_service.listar_arquivos_processados(
            conn,
            data_referencia,
            self.PRODUTO,
            Destino.PRINCIPAL,
            periodo_execucao,
            cedente,
        )

        pendencias = []
        for inicio, fim, descricao_base in get_periodos_fluxo_principal(data_referencia):
            arquivo_logico = f"{descricao_base}_{periodo_execucao}"
            if arquivo_logico in processados:
                continue
            pendencias.append(
                {
                    "inicio": inicio,
                    "fim": fim,
                    "descricao_download": arquivo_logico,
                    "arquivo_logico": arquivo_logico,
                    "destino": Destino.PRINCIPAL,
                    "periodo_execucao": periodo_execucao,
                }
            )
        return pendencias

    def processar_cedente(self, cedente: str) -> bool:
        houve_processamento = False
        conn = self.banco_service.conectar()
        try:
            parametros = self.banco_service.obter_parametros_conexao(conn, cedente)
            if not parametros:
                log.warning(f"[{cedente}] Parametros nao encontrados.")
                return False

            data_referencia = self.controle_execucao_service.obter_data_referencia()
            periodo_execucao = self.controle_execucao_service.obter_periodo_principal_atual()
            pendencias_principal = self._montar_pendencias_principal(conn, data_referencia, periodo_execucao, cedente)
            pendencias_secundario = self._montar_pendencias_secundario(conn, data_referencia, cedente)

            if not pendencias_principal and not pendencias_secundario:
                log.info(f"[{cedente}] Nenhum arquivo pendente para a janela atual. Encerrando sem baixar.")
                return False

            page = self.navegador.iniciar(diretorio_download=self.diretorio_download)
            page = self.tentar_login(page, parametros, cedente)

            for item in pendencias_principal:
                resultado = self.tentar_download(
                    page,
                    item["inicio"],
                    item["fim"],
                    cedente,
                    item["descricao_download"],
                )
                self._registrar_sucesso(conn, data_referencia, cedente, item, resultado)
                houve_processamento = houve_processamento or self._foi_sucesso(resultado)

            for item in pendencias_secundario:
                log.info(f"[{cedente}] Processando pendencia: {item['arquivo_logico']}")
                resultado = self.downloader.baixar_secundario(page, cedente, self.PRODUTO)
                self._registrar_sucesso(conn, data_referencia, cedente, item, resultado)
                houve_processamento = houve_processamento or self._foi_sucesso(resultado)
            return houve_processamento
        finally:
            conn.close()
