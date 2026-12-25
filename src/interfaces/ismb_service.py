# Interface do compartilhamento de arquivos (SMB em produção, pasta local na demo)
from abc import ABC, abstractmethod


class ISMBService(ABC):
    @abstractmethod
    def get_caminho_fluxo(self) -> str: ...

    @abstractmethod
    def get_caminho_acordos(self) -> str: ...

    @abstractmethod
    def get_caminho_pagamentos(self) -> str: ...

    @abstractmethod
    def get_caminho_fluxo_secundario(self) -> str: ...

    @abstractmethod
    def get_caminho_acordos_secundario(self) -> str: ...

    @abstractmethod
    def get_caminho_pagamentos_secundario(self) -> str: ...

    @abstractmethod
    def testar_conexao(self, caminho: str) -> bool: ...

    def desconectar(self) -> None:  # noqa: B027  (opcional)
        """Opcional: libera sessões abertas."""
