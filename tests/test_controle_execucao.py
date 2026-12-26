from datetime import date, datetime, time

import pytest

from src.application.services.controle_execucao_service import ControleExecucaoService
from src.domain.relatorio import Destino, Periodo, Produto, StatusRegistro
from src.infrastructure.database.sqlite_banco import ControleSqliteRepository

HOJE = date(2026, 3, 16)


def _as(hh: int, mm: int) -> datetime:
    return datetime.combine(HOJE, time(hh, mm))


@pytest.fixture
def servico() -> ControleExecucaoService:
    return ControleExecucaoService(ControleSqliteRepository())


@pytest.mark.parametrize(
    "hh, mm, esperado",
    [
        (8, 29, None),
        (8, 30, Periodo.MANHA),
        (13, 59, Periodo.MANHA),
        (14, 0, Periodo.TARDE),
        (18, 0, Periodo.TARDE),
        (18, 1, None),
    ],
)
def test_janela_do_destino_principal(servico, hh, mm, esperado):
    assert servico.obter_periodo_principal_atual(_as(hh, mm)) == esperado


@pytest.mark.parametrize("hh, mm, esperado", [(6, 29, False), (6, 30, True), (18, 0, True), (18, 1, False)])
def test_janela_do_destino_secundario(servico, hh, mm, esperado):
    assert servico.deve_processar_secundario(_as(hh, mm)) is esperado


def test_relogio_injetado_e_usado_quando_nao_passa_horario():
    servico = ControleExecucaoService(ControleSqliteRepository(), relogio=lambda: _as(15, 0))
    assert servico.obter_periodo_principal_atual() == Periodo.TARDE
    assert servico.obter_data_referencia() == HOJE


def _registrar(repo, conn, arquivo_logico, status=StatusRegistro.SUCESSO, periodo=Periodo.MANHA):
    repo.registrar_arquivo_processado(
        conn, HOJE, Produto.FLUXO, Destino.PRINCIPAL, periodo, "CREDOR_A",
        arquivo_logico, status, f"{arquivo_logico}.csv", "/destino",
    )


def test_registro_e_idempotente(banco):
    repo = ControleSqliteRepository()
    conn = banco.conectar()
    _registrar(repo, conn, "proximo_mes_manha")
    _registrar(repo, conn, "proximo_mes_manha")  # segunda execução terminando o mesmo arquivo

    total = conn.execute("SELECT COUNT(*) FROM controle_arquivos").fetchone()[0]
    assert total == 1


def test_lista_so_o_que_foi_concluido_na_chave_pedida(banco):
    repo = ControleSqliteRepository()
    conn = banco.conectar()
    _registrar(repo, conn, "parte_1_manha", StatusRegistro.SUCESSO)
    _registrar(repo, conn, "parte_2_manha", StatusRegistro.INDISPONIVEL)
    _registrar(repo, conn, "parte_3_manha", "ERRO")
    _registrar(repo, conn, "parte_1_tarde", StatusRegistro.SUCESSO, periodo=Periodo.TARDE)

    processados = repo.listar_arquivos_processados(conn, HOJE, Produto.FLUXO, Destino.PRINCIPAL, Periodo.MANHA, "CREDOR_A")
    assert processados == {"parte_1_manha", "parte_2_manha"}
