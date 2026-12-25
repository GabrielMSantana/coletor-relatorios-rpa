"""Executor dos relatórios do mês atual (acordos e pagamentos).

Os dois produtos seguem exatamente o mesmo fluxo; muda só o relatório baixado e
a procedure que carrega os arquivos no fim.
"""
from datetime import date
from typing import Any

from src.application.executors.base import ExecutorBase
from src.domain.relatorio import Destino
from src.utils.log_utils import obter_logger

log = obter_logger()


class ExecutorRelatorioMensal(ExecutorBase):
    def __init__(
        self,
        *,
        servidor_pos_processamento: str | None,
        banco_pos_processamento: str,
        procedure_pos_processamento: str,
        **dependencias: Any,
    ):
        super().__init__(**dependencias)
        self.servidor_pos_processamento = servidor_pos_processamento
        self.banco_pos_processamento = banco_pos_processamento
        self.procedure_pos_processamento = procedure_pos_processamento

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

        arquivo_logico = f"{self.PRODUTO}_mes_atual_{periodo_execucao}"
        if arquivo_logico in processados:
            return []

        return [
            {
                "arquivo_logico": arquivo_logico,
                "descricao_arquivo": arquivo_logico,
                "destino": Destino.PRINCIPAL,
                "periodo_execucao": periodo_execucao,
            }
        ]

    def processar_cedente(self, cedente: str) -> bool:
        houve_processamento = False
        conn = None
        try:
            conn = self.banco_service.conectar()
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
            page = self.navegador.realizar_login(page, parametros, cedente)

            for item in pendencias_principal:
                resultado = self.downloader.baixar_mes_atual(
                    page, cedente, self.PRODUTO, descricao_arquivo=item["descricao_arquivo"]
                )
                self._registrar_sucesso(conn, data_referencia, cedente, item, resultado)
                houve_processamento = houve_processamento or self._foi_sucesso(resultado)

            for item in pendencias_secundario:
                resultado = self.downloader.baixar_secundario(page, cedente, self.PRODUTO)
                self._registrar_sucesso(conn, data_referencia, cedente, item, resultado)
                houve_processamento = houve_processamento or self._foi_sucesso(resultado)
            return houve_processamento
        finally:
            if conn:
                conn.close()

    def _pos_processamento(self) -> None:
        try:
            self.banco_service.executar_proc_em_banco_externo(
                servidor=self.servidor_pos_processamento,
                banco=self.banco_pos_processamento,
                nome_proc=self.procedure_pos_processamento,
            )
        except Exception as e:
            log.error(f"Erro ao executar procedure final: {e}")
