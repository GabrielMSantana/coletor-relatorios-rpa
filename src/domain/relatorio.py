"""Vocabulário do robô: produtos, destinos, janelas e status de controle."""


class Produto:
    FLUXO = "fluxo"
    ACORDOS = "acordos"
    PAGAMENTOS = "pagamentos"


class Destino:
    # principal: recebe vários arquivos por dia (histórico + janelas manhã/tarde)
    PRINCIPAL = "principal"
    # secundario: recebe 1 arquivo por produto e cedente por dia, com nome fixo
    SECUNDARIO = "secundario"


class Periodo:
    MANHA = "manha"
    TARDE = "tarde"


class StatusRegistro:
    SUCESSO = "SUCESSO"
    # o portal não tinha o relatório naquele momento: registra para não insistir na mesma janela
    INDISPONIVEL = "INDISPONIVEL"


STATUS_CONCLUIDOS = (StatusRegistro.SUCESSO, StatusRegistro.INDISPONIVEL)
