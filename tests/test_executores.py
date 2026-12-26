"""Regras de orquestração, com navegador e downloader falsos (sem browser)."""
from src.application.executors.acordos import ExecutorAcordos
from src.application.executors.fluxo import ExecutorFluxo
from src.application.services.downloader import SessaoNavegadorInvalidaError
from src.domain.relatorio import StatusRegistro
from tests.conftest import DownloaderFalso, NavegadorFalso, relogio_em


def test_fluxo_baixa_historico_proximo_mes_e_secundario(montar):
    downloader = DownloaderFalso()
    executor = montar(ExecutorFluxo, downloader=downloader)

    assert executor.run() is True
    descricoes = [descricao for _, descricao in downloader.chamadas]
    assert descricoes == [
        "historico_3_meses_parte_1_manha",
        "historico_3_meses_parte_2_manha",
        "historico_3_meses_parte_3_manha",
        "proximo_mes_manha",
        "fluxo_secundario",
    ]


def test_segunda_execucao_na_mesma_janela_nao_abre_navegador(montar):
    navegador = NavegadorFalso()
    executor = montar(ExecutorFluxo, navegador=navegador)

    executor.run()
    executor.run()

    assert navegador.sessoes == 1


def test_retoma_so_o_que_faltou_apos_falha_parcial(montar):
    # 1ª execução: a parte 2 falha nas 3 tentativas e a sessão cai em todas
    falha = RuntimeError("timeout no portal")
    downloader = DownloaderFalso(efeitos=[None] + [falha] * 9)
    montar(ExecutorFluxo, downloader=downloader).run()

    # 2ª execução: só o que não foi concluído
    downloader_2 = DownloaderFalso()
    montar(ExecutorFluxo, downloader=downloader_2).run()

    assert [d for _, d in downloader_2.chamadas] == [
        "historico_3_meses_parte_2_manha",
        "historico_3_meses_parte_3_manha",
        "proximo_mes_manha",
        "fluxo_secundario",
    ]


def test_tarde_gera_novos_arquivos_do_principal_mas_nao_repete_o_secundario(montar):
    montar(ExecutorFluxo, relogio=relogio_em(9)).run()

    downloader_tarde = DownloaderFalso()
    montar(ExecutorFluxo, downloader=downloader_tarde, relogio=relogio_em(15)).run()

    descricoes = [d for _, d in downloader_tarde.chamadas]
    assert all(d.endswith("_tarde") for d in descricoes)
    assert len(descricoes) == 4


def test_fora_da_janela_nao_faz_nada(montar):
    navegador = NavegadorFalso()
    assert montar(ExecutorFluxo, navegador=navegador, relogio=relogio_em(5)).run() is False
    assert navegador.sessoes == 0


def test_credencial_invalida_pula_o_cedente_sem_insistir(montar):
    navegador = NavegadorFalso()
    downloader = DownloaderFalso()
    executor = montar(ExecutorFluxo, navegador=navegador, downloader=downloader, cedentes=("CREDOR_B", "CREDOR_A"))

    executor.run()

    assert navegador.logins == 2  # 1 do CREDOR_B (recusado) + 1 do CREDOR_A
    assert {cedente for cedente, _ in downloader.chamadas} == {"CREDOR_A"}


def test_sessao_invalida_reabre_o_navegador_ate_3_vezes(montar):
    navegador = NavegadorFalso()
    downloader = DownloaderFalso(efeitos=[SessaoNavegadorInvalidaError("aba fechada")] * 3)
    montar(ExecutorFluxo, navegador=navegador, downloader=downloader).run()

    assert navegador.sessoes == 3
    assert navegador.encerramentos == 3


def test_cedente_sem_cadastro_e_ignorado(montar):
    navegador = NavegadorFalso()
    montar(ExecutorFluxo, navegador=navegador, cedentes=("NAO_CADASTRADO",)).run()
    assert navegador.sessoes == 0


def test_indisponivel_e_registrado_e_nao_dispara_pos_processamento(montar, banco):
    executor = montar(ExecutorAcordos, downloader=DownloaderFalso(status=StatusRegistro.INDISPONIVEL))

    assert executor.run() is False
    assert banco.procedures_executadas == []

    # e não tenta de novo na mesma janela
    downloader_2 = DownloaderFalso()
    montar(ExecutorAcordos, downloader=downloader_2).run()
    assert downloader_2.chamadas == []


def test_acordos_com_sucesso_roda_a_procedure_uma_vez(montar, banco):
    executor = montar(ExecutorAcordos)

    assert executor.run() is True
    assert banco.procedures_executadas == ["relatorios.PROCESSAR"]
