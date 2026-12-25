# Interface do navegador (Chrome real via CDP em produção, Chromium do Playwright na demo)
from abc import ABC, abstractmethod
from typing import Any


class CredenciaisInvalidasError(Exception):
    pass


class INavegador(ABC):
    @abstractmethod
    def iniciar(self, diretorio_download: str) -> Any:
        """Abre o navegador e devolve a página (playwright Page)."""

    @abstractmethod
    def realizar_login(self, page: Any, parametros: dict[str, str], cedente: str) -> Any:
        """Faz login no portal. Lança CredenciaisInvalidasError se o portal recusar."""

    @abstractmethod
    def encerrar(self) -> None:
        """Fecha tudo. Precisa ser seguro chamar mais de uma vez."""
