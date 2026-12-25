"""Orquestração comum aos 3 produtos.

Para cada cedente:
1. busca no banco o login do portal;
2. consulta a tabela de controle e monta só as pendências da janela atual;
3. se não há pendência, encerra sem abrir o navegador;
4. abre o navegador, faz login e baixa cada pendência;
5. registra cada arquivo na tabela de controle assim que ele termina.

Falhas por cedente têm até 3 sessões. Credencial inválida pula o cedente na
hora (insistir poderia bloquear o usuário no portal).
"""
import os
import time
from abc import ABC, abstractmethod
from datetime import date
from typing import Any

from src.application.services.controle_execucao_service import ControleExecucaoService
from src.application.services.downloader import Downloader, SessaoNavegadorInvalidaError
from src.domain.relatorio import Destino, Periodo, StatusRegistro
from src.interfaces.ibanco_service import IBancoService
from src.interfaces.inavegador import CredenciaisInvalidasError, INavegador
from src.utils.log_utils import obter_logger

log = obter_logger()

TENTATIVAS_SESSAO = 3


class ExecutorBase(ABC):
    PRODUTO: str = ""

    def __init__(
        self,
        *,
        banco_service: IBancoService,
        navegador: INavegador,
        controle_execucao_service: ControleExecucaoService,
        downloader: Downloader,
        diretorio_download: str,
        cedentes: list[str],
        pausa_entre_sessoes_s: float = 5,
    ):
        self.banco_service = banco_service
        self.navegador = navegador
        self.controle_execucao_service = controle_execucao_service
        self.downloader = downloader
        self.diretorio_download = diretorio_download
        self.cedentes = cedentes
        self.pausa_entre_sessoes_s = pausa_entre_sessoes_s
        os.makedirs(self.diretorio_download, exist_ok=True)

    # ---------- pendências ----------

    def _montar_pendencias_secundario(self, conn: Any, data_referencia: date, cedente: str) -> list[dict[str, Any]]:
        if not self.controle_execucao_service.deve_processar_secundario():
            return []

        processados = self.controle_execucao_service.listar_arquivos_processados(
            conn,
            data_referencia,
            self.PRODUTO,
            Destino.SECUNDARIO,
            Periodo.MANHA,
            cedente,
        )

        arquivo_logico = f"{self.PRODUTO}_secundario"
        if arquivo_logico in processados:
            return []

        return [
            {
                "arquivo_logico": arquivo_logico,
                "destino": Destino.SECUNDARIO,
                "periodo_execucao": Periodo.MANHA,
            }
        ]

    def _registrar_sucesso(
        self, conn: Any, data_referencia: date, cedente: str, item: dict[str, Any], resultado: dict[str, Any] | None
    ) -> None:
        if not resultado:
            return

        self.controle_execucao_service.registrar_arquivo_processado(
            conn,
            data_referencia=data_referencia,
            produto=self.PRODUTO,
            destino=item["destino"],
            periodo_execucao=item["periodo_execucao"],
            cedente=cedente,
            arquivo_logico=item["arquivo_logico"],
            status_registro=resultado["status"],
            nome_arquivo=resultado.get("nome_arquivo", item["arquivo_logico"]),
            caminho_destino=resultado.get("caminho_destino"),
        )
        log.info(
            f"[{cedente}] Registro gravado na tabela de controle para {item['arquivo_logico']} com status {resultado['status']}."
        )

    @staticmethod
    def _foi_sucesso(resultado: dict[str, Any] | None) -> bool:
        return bool(resultado and resultado.get("status") == StatusRegistro.SUCESSO)

    # ---------- execução ----------

    @abstractmethod
    def processar_cedente(self, cedente: str) -> bool:
        """Processa as pendências do cedente. Devolve True se baixou algo com SUCESSO."""

    def _pos_processamento(self) -> None:  # noqa: B027  (hook opcional)
        """Hook executado no fim, só se algum arquivo novo foi entregue."""

    def run(self) -> bool:
        houve_processamento = False

        for cedente in self.cedentes:
            log.info(f"=== Iniciando {self.PRODUTO.upper()} para: {cedente} ===")
            for tentativa in range(1, TENTATIVAS_SESSAO + 1):
                try:
                    log.info(f"[{cedente}] Tentativa de sessao {tentativa}/{TENTATIVAS_SESSAO}")
                    houve_processamento = self.processar_cedente(cedente) or houve_processamento
                    break
                except CredenciaisInvalidasError as e:
                    log.error(str(e))
                    log.warning(f"[{cedente}] Pulando cedente por credenciais invalidas.")
                    break
                except SessaoNavegadorInvalidaError as e:
                    log.warning(str(e))
                    if tentativa == TENTATIVAS_SESSAO:
                        log.error(f"[{cedente}] Sessao falhou apos {TENTATIVAS_SESSAO} tentativas.")
                    else:
                        log.info(f"[{cedente}] Reiniciando navegador por sessao invalida...")
                        time.sleep(self.pausa_entre_sessoes_s)
                except KeyboardInterrupt:
                    log.warning(f"[{cedente}] Execucao interrompida pelo usuario.")
                    raise
                except Exception as e:
                    log.error(f"[{cedente}] Erro geral na sessao {tentativa}: {e}")
                    if tentativa == TENTATIVAS_SESSAO:
                        log.error(f"[{cedente}] Sessao falhou apos {TENTATIVAS_SESSAO} tentativas.")
                    else:
                        log.info(f"[{cedente}] Reiniciando navegador e tentando novamente...")
                        time.sleep(self.pausa_entre_sessoes_s)
                finally:
                    self.navegador.encerrar()

            log.info(f"=== Finalizado {self.PRODUTO.upper()} para: {cedente} ===")

        if houve_processamento:
            self._pos_processamento()
        return houve_processamento
