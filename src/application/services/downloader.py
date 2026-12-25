# Downloads de relatorios no portal do credor
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from src.config.seletores_portal import MENU_RELATORIOS, TELAS, TelaRelatorio
from src.config.settings import PASTA_ARQUIVOS
from src.domain.relatorio import Produto, StatusRegistro
from src.interfaces.ismb_service import ISMBService
from src.utils.datas import get_periodo_mes_atual
from src.utils.file_utils import renomear_e_mover_arquivo
from src.utils.log_utils import obter_logger

log = obter_logger()


class SessaoNavegadorInvalidaError(Exception):
    pass


# Mensagens do Playwright que indicam que a aba/navegador morreu.
# Nesses casos não adianta tentar de novo na mesma sessão: o executor reabre o navegador.
SINAIS_SESSAO_INVALIDA = (
    "outside of the viewport",
    "target page, context or browser has been closed",
    "net::err_aborted",
    "frame was detached",
    "about:blank",
)


def renomear_e_mover_arquivo_com_retry(
    cedente: str,
    descricao: str,
    smb_service: ISMBService,
    tipo_relatorio: str,
    pasta_download: str,
    tentativas: int = 3,
    delay: float = 5,
    caminho_destino: str | None = None,
    nome_arquivo: str | None = None,
    arquivo_origem: str | None = None,
) -> dict[str, Any] | None:
    for i in range(tentativas):
        try:
            return renomear_e_mover_arquivo(
                cedente,
                descricao,
                smb_service,
                tipo_relatorio=tipo_relatorio,
                pasta_download=pasta_download,
                delay=delay,
                caminho_destino=caminho_destino,
                nome_arquivo=nome_arquivo,
                arquivo_origem=arquivo_origem,
            )
        except Exception as e:
            log.warning(f"[{cedente}] Tentativa {i+1} falhou ao mover/renomear arquivo ({tipo_relatorio}): {e}")
            time.sleep(delay)
    raise RuntimeError(f"[{cedente}] Falha ao mover/renomear arquivo ({tipo_relatorio}) apos {tentativas} tentativas.")


class Downloader:
    def __init__(
        self,
        smb_service: ISMBService,
        pasta_download: str | None = None,
        *,
        nomes_curtos_cedentes: dict[str, str] | None = None,
        espera_menu_s: float = 1,
        espera_pos_download_s: float = 5,
        delay_retry_s: float = 5,
    ):
        self.smb_service = smb_service
        self.pasta_download = pasta_download or PASTA_ARQUIVOS
        self.nomes_curtos_cedentes = nomes_curtos_cedentes or {}
        self.espera_menu_s = espera_menu_s
        self.espera_pos_download_s = espera_pos_download_s
        self.delay_retry_s = delay_retry_s

    @contextmanager
    def _salvar_download(self, page: Any, pasta_download: str) -> Iterator[dict[str, str]]:
        os.makedirs(pasta_download, exist_ok=True)
        with page.expect_download(timeout=60000) as download_info:
            resultado: dict[str, str] = {}
            yield resultado
        download = download_info.value
        destino = os.path.join(pasta_download, download.suggested_filename)
        download.save_as(destino)
        resultado["arquivo_salvo"] = destino

    def _aguardar_botao_exportar(self, page: Any, selector: str, cedente: str, descricao: str, timeout: int = 5000) -> bool:
        try:
            page.locator(selector).first.wait_for(state="visible", timeout=timeout)
            return True
        except Exception:
            log.info(f"[{cedente}] Nenhum arquivo disponivel para {descricao}, pulando.")
            return False

    def _get_nome_cedente_secundario(self, cedente: str) -> str:
        for trecho, nome_curto in self.nomes_curtos_cedentes.items():
            if trecho in cedente:
                return nome_curto
        return cedente

    def _erro_indica_sessao_invalida(self, erro: Exception) -> bool:
        mensagem = str(erro).lower()
        return any(sinal in mensagem for sinal in SINAIS_SESSAO_INVALIDA)

    def _caminho_secundario(self, produto: str) -> str:
        if produto == Produto.FLUXO:
            return self.smb_service.get_caminho_fluxo_secundario()
        if produto == Produto.ACORDOS:
            return self.smb_service.get_caminho_acordos_secundario()
        return self.smb_service.get_caminho_pagamentos_secundario()

    def _preencher_data(self, page: Any, seletor: str, valor: str, pressionar_tab: bool) -> None:
        campo = page.locator(seletor)
        campo.fill(valor)
        if pressionar_tab:
            campo.press("Tab")

    def _baixar_relatorio(
        self,
        page: Any,
        cedente: str,
        produto: str,
        data_inicio: str,
        data_fim: str,
        descricao_log: str,
        descricao_arquivo: str,
        caminho_destino: str | None = None,
        nome_arquivo: str | None = None,
    ) -> dict[str, Any] | None:
        """Passo a passo comum a todos os relatórios: menu → filtro de datas →
        consultar → exportar → padronizar e mover o CSV."""
        tela: TelaRelatorio = TELAS[produto]
        try:
            page.bring_to_front()
            page.locator(MENU_RELATORIOS).scroll_into_view_if_needed()
            page.locator(MENU_RELATORIOS).click()
            time.sleep(self.espera_menu_s)
            page.locator(tela.menu).click()

            self._preencher_data(page, tela.data_inicial, data_inicio, tela.pressionar_tab)
            self._preencher_data(page, tela.data_final, data_fim, tela.pressionar_tab)

            page.locator(tela.consultar).click()
            if not self._aguardar_botao_exportar(page, tela.exportar, cedente, descricao_log):
                return {"status": StatusRegistro.INDISPONIVEL}
            with self._salvar_download(page, self.pasta_download) as download_resultado:
                page.locator(tela.exportar).first.click()

            log.info(f"[{cedente}] Aguardando o download completar...")
            time.sleep(self.espera_pos_download_s)

            resultado = renomear_e_mover_arquivo_com_retry(
                cedente,
                descricao_arquivo,
                self.smb_service,
                tipo_relatorio=produto,
                pasta_download=self.pasta_download,
                delay=self.delay_retry_s,
                caminho_destino=caminho_destino,
                nome_arquivo=nome_arquivo,
                arquivo_origem=download_resultado.get("arquivo_salvo"),
            )
            if resultado:
                resultado["status"] = StatusRegistro.SUCESSO
            return resultado
        except Exception as e:
            log.error(f"[{cedente}] Erro durante o download de {descricao_log}: {e}")
            if self._erro_indica_sessao_invalida(e):
                raise SessaoNavegadorInvalidaError(f"[{cedente}] Sessao do navegador ficou invalida durante o download.") from e
            raise

    def baixar_fluxo(self, page: Any, data_inicio: str, data_fim: str, cedente: str, descricao_periodo: str) -> dict[str, Any] | None:
        log.info(f"[{cedente}] Iniciando download para o periodo: {descricao_periodo} ({data_inicio} ate {data_fim})")
        return self._baixar_relatorio(
            page,
            cedente,
            Produto.FLUXO,
            data_inicio,
            data_fim,
            descricao_log=f"fluxo {descricao_periodo}",
            descricao_arquivo=descricao_periodo,
        )

    def baixar_mes_atual(self, page: Any, cedente: str, produto: str, descricao_arquivo: str | None = None) -> dict[str, Any] | None:
        """Acordos ou pagamentos do dia 01 até hoje, para o destino principal."""
        data_inicio, data_fim = get_periodo_mes_atual()
        log.info(f"[{cedente}] Iniciando download do relatorio de {produto.upper()}.")
        return self._baixar_relatorio(
            page,
            cedente,
            produto,
            data_inicio,
            data_fim,
            descricao_log=f"{produto} {data_inicio}",
            descricao_arquivo=descricao_arquivo or f"{produto}_{data_inicio.replace('/', '-')}",
        )

    def baixar_secundario(self, page: Any, cedente: str, produto: str) -> dict[str, Any] | None:
        """Mês atual com nome fixo por produto e cedente, para o destino secundário."""
        data_inicio, data_fim = get_periodo_mes_atual()
        tela = TELAS[produto]
        nome_arquivo = f"{tela.prefixo_secundario}_{self._get_nome_cedente_secundario(cedente)}.csv"
        log.info(f"[{cedente}] Iniciando download de {produto.upper()} para o destino secundario ({data_inicio} ate {data_fim})")
        return self._baixar_relatorio(
            page,
            cedente,
            produto,
            data_inicio,
            data_fim,
            descricao_log=f"{produto} secundario",
            descricao_arquivo=f"{produto}_secundario",
            caminho_destino=self._caminho_secundario(produto),
            nome_arquivo=nome_arquivo,
        )

    # Atalhos com os nomes usados pelos executores
    def baixar_acordos(self, page: Any, cedente: str, descricao_arquivo: str | None = None) -> dict[str, Any] | None:
        return self.baixar_mes_atual(page, cedente, Produto.ACORDOS, descricao_arquivo)

    def baixar_pagamentos(self, page: Any, cedente: str, descricao_arquivo: str | None = None) -> dict[str, Any] | None:
        return self.baixar_mes_atual(page, cedente, Produto.PAGAMENTOS, descricao_arquivo)
