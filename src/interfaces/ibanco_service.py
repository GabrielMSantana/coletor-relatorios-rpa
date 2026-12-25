# Interface do banco
from abc import ABC, abstractmethod
from typing import Any


class IBancoService(ABC):

    @abstractmethod
    def conectar(self) -> Any:
        """Conecta ao banco padrão do robô (credenciais e tabela de controle)"""

    @abstractmethod
    def conectar_banco(self, servidor: str | None, banco: str) -> Any:
        """Conecta a um banco e servidor específicos"""

    @abstractmethod
    def obter_parametros_conexao(self, conn: Any, cedente: str) -> dict[str, str] | None:
        """Consulta URL, usuário e senha do portal para o cedente"""

    @abstractmethod
    def executar_proc(self, conn: Any, nome_proc: str) -> None:
        """Executa uma procedure no banco da conexão ativa"""

    @abstractmethod
    def executar_proc_em_banco_externo(self, servidor: str | None, banco: str, nome_proc: str) -> None:
        """Conecta ao banco/servidor informado e executa a procedure"""
