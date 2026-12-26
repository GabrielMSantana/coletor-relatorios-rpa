"""Ponta a ponta: o robô real (Playwright + Chromium) contra o portal falso local."""
import os

import pytest

from src.demo import executar_demo


def _chromium_instalado() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            return os.path.exists(p.chromium.executable_path)
    except Exception:
        return False


pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not _chromium_instalado(), reason="rode: python -m playwright install chromium"),
]


@pytest.fixture(scope="module")
def resultado(tmp_path_factory):
    return executar_demo(str(tmp_path_factory.mktemp("demo")))


def test_entrega_os_arquivos_esperados(resultado):
    # 2 cedentes válidos: fluxo (3 partes de histórico + próximo mês + secundário) = 5 cada
    # acordos só do ALFA (2) e pagamentos dos dois (2 + 2)
    assert resultado["arquivos_entregues"] == 16
    assert resultado["controle_por_status"] == {"SUCESSO": 16, "INDISPONIVEL": 2}


def test_csv_padronizado_com_ponto_e_virgula(resultado):
    assert resultado["csv_com_ponto_e_virgula"] is True


def test_segunda_rodada_nao_baixa_nada(resultado):
    assert resultado["downloads_2a_rodada"] == 0


def test_credencial_invalida_tenta_uma_vez_por_produto(resultado):
    # 3 produtos x 2 rodadas, sem retry
    assert resultado["logins_recusados"] == 6


def test_pos_processamento_so_quando_houve_arquivo_novo(resultado):
    assert resultado["procedures_pos_processamento"] == [
        "relatorios.PROCESSAR_ACORDOS",
        "relatorios.PROCESSAR_PAGAMENTOS",
    ]
