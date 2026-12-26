# Compartilhamentos SMB (produção)
import os

import smbclient

from src.config.settings import (
    CAMINHO_PRINCIPAL_ACORDOS,
    CAMINHO_PRINCIPAL_FLUXO,
    CAMINHO_PRINCIPAL_PAGAMENTOS,
    CAMINHO_SECUNDARIO_ACORDOS,
    CAMINHO_SECUNDARIO_FLUXO,
    CAMINHO_SECUNDARIO_PAGAMENTOS,
    SMB_LOGIN_PRINCIPAL,
    SMB_LOGIN_SECUNDARIO,
    SMB_SENHA_PRINCIPAL,
    SMB_SENHA_SECUNDARIO,
    SMB_SERVIDOR_PRINCIPAL,
    SMB_SERVIDOR_SECUNDARIO,
)
from src.interfaces.ismb_service import ISMBService
from src.utils.log_utils import obter_logger

log = obter_logger()


class SMBService(ISMBService):
    def __init__(self) -> None:
        self.servidor = SMB_SERVIDOR_PRINCIPAL
        self.usuario = SMB_LOGIN_PRINCIPAL
        self.senha = SMB_SENHA_PRINCIPAL
        self.servidor_secundario = SMB_SERVIDOR_SECUNDARIO
        self.usuario_secundario = SMB_LOGIN_SECUNDARIO
        self.senha_secundario = SMB_SENHA_SECUNDARIO
        self._registrar_sessao()

    def _registrar_sessao(self) -> None:
        if self.servidor and self.usuario and self.senha:
            smbclient.register_session(self.servidor, username=self.usuario, password=self.senha)
        if self.servidor_secundario and self.usuario_secundario and self.senha_secundario:
            smbclient.register_session(
                self.servidor_secundario, username=self.usuario_secundario, password=self.senha_secundario
            )

    def get_caminho_fluxo(self) -> str:
        return CAMINHO_PRINCIPAL_FLUXO

    def get_caminho_acordos(self) -> str:
        return CAMINHO_PRINCIPAL_ACORDOS

    def get_caminho_pagamentos(self) -> str:
        return CAMINHO_PRINCIPAL_PAGAMENTOS

    def get_caminho_fluxo_secundario(self) -> str:
        return CAMINHO_SECUNDARIO_FLUXO

    def get_caminho_acordos_secundario(self) -> str:
        return CAMINHO_SECUNDARIO_ACORDOS

    def get_caminho_pagamentos_secundario(self) -> str:
        return CAMINHO_SECUNDARIO_PAGAMENTOS

    def testar_conexao(self, caminho: str) -> bool:
        if not os.path.exists(caminho):
            log.error(f"Nao foi possivel acessar o caminho {caminho}.")
            return False
        return True

    def desconectar(self) -> None:
        if self.servidor:
            smbclient.unregister_session(self.servidor)
        if self.servidor_secundario:
            smbclient.unregister_session(self.servidor_secundario)
