"""Navegador com o Chromium que vem com o Playwright (demo, testes e CI).

Não precisa de Chrome instalado: `python -m playwright install chromium` basta.
O login e todo o resto do robô são os mesmos da produção.
"""
from typing import Any

from playwright.sync_api import sync_playwright

from src.infrastructure.browser.login_portal import NavegadorComLoginPortal
from src.utils.log_utils import obter_logger

log = obter_logger()


class NavegadorPlaywright(NavegadorComLoginPortal):
    def __init__(self, *, headless: bool = True, timeout_menu_ms: int = 3000):
        self.headless = headless
        self.timeout_menu_ms = timeout_menu_ms
        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.sessoes_abertas = 0

    def iniciar(self, diretorio_download: str) -> Any:
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        self.context = self.browser.new_context(accept_downloads=True)
        self.sessoes_abertas += 1
        return self.context.new_page()

    def encerrar(self) -> None:
        try:
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            log.error(f"Erro ao encerrar navegador: {e}")
        finally:
            self.playwright = None
            self.browser = None
            self.context = None
