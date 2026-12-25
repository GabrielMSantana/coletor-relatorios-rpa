"""Login no portal do credor, comum aos dois navegadores."""
from typing import Any

from src.config.seletores_portal import (
    LOGIN_ENTRAR,
    LOGIN_SENHA,
    LOGIN_USUARIO,
    MENSAGENS_CREDENCIAIS_INVALIDAS,
    MENU,
    MENU_RELATORIOS,
)
from src.interfaces.inavegador import CredenciaisInvalidasError, INavegador
from src.utils.log_utils import obter_logger

log = obter_logger()


class NavegadorComLoginPortal(INavegador):
    # Quanto esperar o menu aparecer depois do login
    timeout_menu_ms: int = 60000

    def realizar_login(self, page: Any, parametros: dict[str, str], cedente: str) -> Any:
        log.info(f"[{cedente}] Acessando a URL...")
        page.goto(parametros["url"])
        page.bring_to_front()

        log.info(f"[{cedente}] Fazendo login...")
        page.locator(LOGIN_USUARIO).fill(parametros["usuario"])
        page.locator(LOGIN_SENHA).fill(parametros["senha"])
        page.locator(LOGIN_ENTRAR).click()
        page.bring_to_front()

        log.info(f"[{cedente}] Aguardando o menu carregar...")
        if self._credenciais_invalidas(page):
            raise CredenciaisInvalidasError(f"[{cedente}] Usuario ou senha invalidos.")
        try:
            page.wait_for_selector(MENU_RELATORIOS, state="visible", timeout=self.timeout_menu_ms)
        except Exception as erro:
            if self._credenciais_invalidas(page):
                raise CredenciaisInvalidasError(f"[{cedente}] Usuario ou senha invalidos.") from erro
            page.wait_for_selector(MENU, state="attached", timeout=self.timeout_menu_ms)
            if self._credenciais_invalidas(page):
                raise CredenciaisInvalidasError(f"[{cedente}] Usuario ou senha invalidos.") from erro

        return page

    def _credenciais_invalidas(self, page: Any) -> bool:
        for seletor in MENSAGENS_CREDENCIAIS_INVALIDAS:
            try:
                mensagem = page.locator(seletor).first
                if mensagem.count() > 0 and mensagem.is_visible():
                    return True
            except Exception:
                continue
        return False
