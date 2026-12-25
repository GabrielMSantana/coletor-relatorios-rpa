# Pagamentos do mês atual: destino principal (manhã e tarde) e secundário (1x ao dia)
from src.application.executors.relatorio_mensal import ExecutorRelatorioMensal
from src.domain.relatorio import Produto


class ExecutorPagamentos(ExecutorRelatorioMensal):
    PRODUTO = Produto.PAGAMENTOS
