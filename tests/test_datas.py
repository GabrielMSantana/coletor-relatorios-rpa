from datetime import date, datetime, timedelta

import pytest

from src.utils.datas import (
    adicionar_meses,
    get_periodo_mes_atual,
    get_periodos_fluxo_principal,
    quebrar_periodo_em_blocos,
)


def _data(texto: str) -> date:
    return datetime.strptime(texto, "%d/%m/%Y").date()


@pytest.mark.parametrize(
    "origem, meses, esperado",
    [
        (date(2026, 1, 31), 1, date(2026, 2, 28)),  # fevereiro não tem dia 31
        (date(2024, 1, 31), 1, date(2024, 2, 29)),  # ano bissexto
        (date(2026, 3, 15), -3, date(2025, 12, 15)),  # volta o ano
        (date(2026, 12, 10), 1, date(2027, 1, 10)),
    ],
)
def test_adicionar_meses_respeita_fim_de_mes_e_virada_de_ano(origem, meses, esperado):
    assert adicionar_meses(origem, meses) == esperado


def test_blocos_cobrem_o_periodo_inteiro_sem_buraco_nem_sobreposicao():
    inicio, fim = date(2025, 12, 15), date(2026, 3, 15)
    blocos = quebrar_periodo_em_blocos(inicio, fim)

    assert _data(blocos[0][0]) == inicio
    assert _data(blocos[-1][1]) == fim
    for (_, fim_anterior, _), (inicio_seguinte, _, _) in zip(blocos, blocos[1:], strict=False):
        assert _data(inicio_seguinte) == _data(fim_anterior) + timedelta(days=1)


def test_nenhum_bloco_passa_do_limite_do_portal():
    blocos = quebrar_periodo_em_blocos(date(2025, 1, 1), date(2025, 12, 31))
    for inicio, fim, _ in blocos:
        assert (_data(fim) - _data(inicio)).days + 1 <= 31


def test_blocos_sao_numerados_em_ordem():
    blocos = quebrar_periodo_em_blocos(date(2026, 1, 1), date(2026, 3, 31))
    assert [descricao for _, _, descricao in blocos] == [
        "historico_3_meses_parte_1",
        "historico_3_meses_parte_2",
        "historico_3_meses_parte_3",
    ]


def test_periodos_do_fluxo_vao_ate_ontem_e_terminam_com_o_proximo_mes():
    hoje = date(2026, 3, 16)
    periodos = get_periodos_fluxo_principal(hoje)

    *historico, proximo = periodos
    assert _data(historico[0][0]) == date(2025, 12, 15)
    assert _data(historico[-1][1]) == date(2026, 3, 15)
    assert proximo == ("16/03/2026", "16/04/2026", "proximo_mes")


def test_periodo_mes_atual_vai_do_dia_01_ate_hoje():
    assert get_periodo_mes_atual(date(2026, 3, 16)) == ("01/03/2026", "16/03/2026")
