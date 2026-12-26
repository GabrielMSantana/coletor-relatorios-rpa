from datetime import date, datetime, time
from typing import Any

import pytest

from src.application.executors.fluxo import ExecutorFluxo
from src.application.services.controle_execucao_service import ControleExecucaoService
from src.domain.relatorio import StatusRegistro
from src.infrastructure.database.sqlite_banco import BancoSqlite, ControleSqliteRepository
from src.interfaces.inavegador import CredenciaisInvalidasError, INavegador

HOJE = date(2026, 3, 16)


def relogio_em(hh: int, mm: int = 0):
    return lambda: datetime.combine(HOJE, time(hh, mm))


class NavegadorFalso(INavegador):
    """Não abre navegador: só conta sessões e valida a senha."""

    def __init__(self, senha_valida: str = "ok"):
        self.senha_valida = senha_valida
        self.sessoes = 0
        self.logins = 0
        self.encerramentos = 0

    def iniciar(self, diretorio_download: str) -> Any:
        self.sessoes += 1
        return object()

    def realizar_login(self, page: Any, parametros: dict[str, str], cedente: str) -> Any:
        self.logins += 1
        if parametros["senha"] != self.senha_valida:
            raise CredenciaisInvalidasError(f"[{cedente}] Usuario ou senha invalidos.")
        return page

    def encerrar(self) -> None:
        self.encerramentos += 1


class DownloaderFalso:
    """Devolve SUCESSO, ou a sequência de efeitos configurada (exceção, resultado, ou None = SUCESSO)."""

    def __init__(self, efeitos: list[Any] | None = None, status: str = StatusRegistro.SUCESSO):
        self.efeitos = list(efeitos or [])
        self.status = status
        self.chamadas: list[tuple[str, str]] = []

    def _proximo(self, cedente: str, descricao: str) -> dict[str, Any]:
        self.chamadas.append((cedente, descricao))
        if self.efeitos:
            efeito = self.efeitos.pop(0)
            if isinstance(efeito, Exception):
                raise efeito
            if efeito is not None:
                return efeito
        return {"status": self.status, "nome_arquivo": f"{descricao}.csv", "caminho_destino": f"/destino/{descricao}.csv"}

    def baixar_fluxo(self, page, inicio, fim, cedente, descricao):
        return self._proximo(cedente, descricao)

    def baixar_mes_atual(self, page, cedente, produto, descricao_arquivo=None):
        return self._proximo(cedente, descricao_arquivo or produto)

    def baixar_secundario(self, page, cedente, produto):
        return self._proximo(cedente, f"{produto}_secundario")


@pytest.fixture
def banco(tmp_path) -> BancoSqlite:
    banco = BancoSqlite(str(tmp_path / "controle.db"))
    banco.cadastrar_credencial("CREDOR_A", "http://portal.example.com", "usuario_a", "ok")
    banco.cadastrar_credencial("CREDOR_B", "http://portal.example.com", "usuario_b", "senha-errada")
    return banco


@pytest.fixture
def montar(banco, tmp_path):
    """Monta um executor com fakes. Uso: montar(ExecutorFluxo, downloader=..., relogio=...)."""

    def _montar(classe=ExecutorFluxo, *, downloader=None, navegador=None, relogio=None, cedentes=("CREDOR_A",)):
        dependencias = dict(
            banco_service=banco,
            navegador=navegador or NavegadorFalso(),
            controle_execucao_service=ControleExecucaoService(ControleSqliteRepository(), relogio=relogio or relogio_em(9)),
            downloader=downloader or DownloaderFalso(),
            diretorio_download=str(tmp_path / "arquivos"),
            cedentes=list(cedentes),
            pausa_entre_sessoes_s=0,
        )
        if classe is ExecutorFluxo:
            return classe(**dependencias)
        return classe(
            servidor_pos_processamento=None,
            banco_pos_processamento="PLANEJAMENTO",
            procedure_pos_processamento="relatorios.PROCESSAR",
            **dependencias,
        )

    return _montar
