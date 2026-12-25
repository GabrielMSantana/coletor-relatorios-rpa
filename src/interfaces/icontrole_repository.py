# Interface da tabela de controle de arquivos processados
from abc import ABC, abstractmethod
from datetime import date
from typing import Any


class IControleExecucaoRepository(ABC):
    @abstractmethod
    def listar_arquivos_processados(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
    ) -> set[str]:
        """Arquivos lógicos já concluídos (SUCESSO ou INDISPONIVEL) para a chave."""

    @abstractmethod
    def registrar_arquivo_processado(
        self,
        conn: Any,
        data_referencia: date,
        produto: str,
        destino: str,
        periodo_execucao: str,
        cedente: str,
        arquivo_logico: str,
        status_registro: str,
        nome_arquivo: str,
        caminho_destino: str | None,
    ) -> None:
        """Insere o registro só se ainda não existir (idempotente, seguro com execuções simultâneas)."""
