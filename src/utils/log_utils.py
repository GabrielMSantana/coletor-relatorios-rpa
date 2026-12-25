"""Log da execução: um arquivo por rotina e por dia, e também no terminal.

Antes o robô usava print() e redirecionava stdout/stderr para o arquivo.
Agora usa logging, com o mesmo resultado (logs/<rotina>_AAAA-MM-DD.log) e com
nível (INFO/WARNING/ERROR) em cada linha.
"""
import logging
import os
from datetime import datetime

NOME_LOGGER = "coletor_relatorios"


def obter_logger() -> logging.Logger:
    return logging.getLogger(NOME_LOGGER)


def configurar_log_execucao(nome_rotina: str | None, pasta_logs: str | None = None) -> str | None:
    """Configura o logger uma vez. Com `nome_rotina=None`, loga só no terminal.
    Devolve o caminho do arquivo de log (ou None)."""
    logger = obter_logger()
    if getattr(logger, "_configurado", False):
        return getattr(logger, "_caminho_log", None)

    logger.setLevel(logging.INFO)
    logger.propagate = False
    formato = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

    caminho_log = None
    if nome_rotina:
        pasta = pasta_logs or os.path.join(os.getcwd(), "logs")
        os.makedirs(pasta, exist_ok=True)
        data_log = datetime.now().strftime("%Y-%m-%d")
        caminho_log = os.path.join(pasta, f"{nome_rotina}_{data_log}.log")
        arquivo = logging.FileHandler(caminho_log, mode="a", encoding="utf-8")
        arquivo.setFormatter(formato)
        logger.addHandler(arquivo)

    console = logging.StreamHandler()
    console.setFormatter(formato)
    logger.addHandler(console)

    logger._configurado = True  # type: ignore[attr-defined]
    logger._caminho_log = caminho_log  # type: ignore[attr-defined]
    return caminho_log
