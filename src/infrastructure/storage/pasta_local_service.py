"""Destino em pasta local, no lugar do SMB (demo e testes).

Mesma estrutura de pastas da produção: principal/<produto> e secundario/<produto>.
"""
import os

from src.domain.relatorio import Destino, Produto
from src.interfaces.ismb_service import ISMBService


class PastaLocalService(ISMBService):
    def __init__(self, raiz: str, *, disponivel: bool = True):
        self.raiz = raiz
        # disponivel=False simula o compartilhamento fora do ar
        self.disponivel = disponivel

    def caminho(self, destino: str, produto: str) -> str:
        return os.path.join(self.raiz, destino, produto)

    def get_caminho_fluxo(self) -> str:
        return self.caminho(Destino.PRINCIPAL, Produto.FLUXO)

    def get_caminho_acordos(self) -> str:
        return self.caminho(Destino.PRINCIPAL, Produto.ACORDOS)

    def get_caminho_pagamentos(self) -> str:
        return self.caminho(Destino.PRINCIPAL, Produto.PAGAMENTOS)

    def get_caminho_fluxo_secundario(self) -> str:
        return self.caminho(Destino.SECUNDARIO, Produto.FLUXO)

    def get_caminho_acordos_secundario(self) -> str:
        return self.caminho(Destino.SECUNDARIO, Produto.ACORDOS)

    def get_caminho_pagamentos_secundario(self) -> str:
        return self.caminho(Destino.SECUNDARIO, Produto.PAGAMENTOS)

    def testar_conexao(self, caminho: str) -> bool:
        if not self.disponivel:
            return False
        os.makedirs(caminho, exist_ok=True)
        return True
