# Geracao de periodos e datas uteis
from calendar import monthrange
from datetime import date, datetime, timedelta

# O portal só aceita intervalos de até 31 dias por consulta
MAX_DIAS_POR_CONSULTA = 31


def formatar_data(data: date) -> str:
    return data.strftime("%d/%m/%Y")


def adicionar_meses(data: date, meses: int) -> date:
    mes = data.month - 1 + meses
    ano = data.year + mes // 12
    mes = mes % 12 + 1
    dia = min(data.day, monthrange(ano, mes)[1])
    return data.replace(year=ano, month=mes, day=dia)


def quebrar_periodo_em_blocos(
    data_inicio: date, data_fim: date, max_dias: int = MAX_DIAS_POR_CONSULTA
) -> list[tuple[str, str, str]]:
    periodos = []
    data_atual = data_inicio
    parte = 1

    while data_atual <= data_fim:
        fim_bloco = min(data_atual + timedelta(days=max_dias - 1), data_fim)
        periodos.append(
            (
                formatar_data(data_atual),
                formatar_data(fim_bloco),
                f"historico_3_meses_parte_{parte}",
            )
        )
        data_atual = fim_bloco + timedelta(days=1)
        parte += 1

    return periodos


def get_periodos_fluxo_principal(hoje: date | None = None) -> list[tuple[str, str, str]]:
    """Histórico de 3 meses até ontem (em blocos de 31 dias) + o próximo mês."""
    hoje = hoje or datetime.now().date()
    ontem = hoje - timedelta(days=1)
    inicio_historico = adicionar_meses(ontem, -3)
    periodos_historicos = quebrar_periodo_em_blocos(inicio_historico, ontem, max_dias=MAX_DIAS_POR_CONSULTA)

    return periodos_historicos + [
        (
            formatar_data(hoje),
            formatar_data(adicionar_meses(hoje, 1)),
            "proximo_mes",
        )
    ]


def get_periodo_mes_atual(hoje: date | None = None) -> tuple[str, str]:
    hoje = hoje or datetime.now().date()
    inicio_mes = hoje.replace(day=1)
    return formatar_data(inicio_mes), formatar_data(hoje)
