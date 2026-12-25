"""Mapa de telas do portal do credor.

Os seletores ficam num lugar só: se o portal mudar um id, a correção é aqui,
e não espalhada pelos métodos de download.
"""
from dataclasses import dataclass

from src.domain.relatorio import Produto

LOGIN_USUARIO = "id=login:usuario"
LOGIN_SENHA = "id=login:senha"
LOGIN_ENTRAR = "id=login:entrar"
MENU = "id=menu"
MENU_RELATORIOS = "id=menu:relatorios"

MENSAGENS_CREDENCIAIS_INVALIDAS = (
    "text=Usuario ou senha invalidos",
    "text=Usuário ou senha inválidos",
    "text=Usuario ou senha inválidos",
    "text=Usuário ou senha invalidos",
)


@dataclass(frozen=True)
class TelaRelatorio:
    menu: str
    data_inicial: str
    data_final: str
    consultar: str
    exportar: str
    # Em algumas telas o filtro de data só é aceito depois de sair do campo (Tab)
    pressionar_tab: bool
    # Prefixo do nome fixo do arquivo no destino secundário
    prefixo_secundario: str


TELAS: dict[str, TelaRelatorio] = {
    Produto.FLUXO: TelaRelatorio(
        menu="id=menu:rel_fluxo_parcelas",
        data_inicial="id=filtro_fluxo:data_inicial",
        data_final="id=filtro_fluxo:data_final",
        consultar="id=filtro_fluxo:consultar",
        exportar="id=tabela_fluxo:exportar",
        pressionar_tab=False,
        prefixo_secundario="Fluxo_de_parcelas",
    ),
    Produto.ACORDOS: TelaRelatorio(
        menu="id=menu:rel_acordos",
        data_inicial="id=filtro_acordos:data_inicial",
        data_final="id=filtro_acordos:data_final",
        consultar="id=filtro_acordos:consultar",
        exportar="id=tabela_acordos:exportar",
        pressionar_tab=True,
        prefixo_secundario="Acordos",
    ),
    Produto.PAGAMENTOS: TelaRelatorio(
        menu="id=menu:rel_pagamentos",
        data_inicial="id=filtro_pagamentos:data_inicial",
        data_final="id=filtro_pagamentos:data_final",
        consultar="id=filtro_pagamentos:consultar",
        exportar="id=tabela_pagamentos:exportar",
        pressionar_tab=True,
        prefixo_secundario="Pagamentos",
    ),
}
