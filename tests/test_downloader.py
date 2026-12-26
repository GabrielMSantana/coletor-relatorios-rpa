import pytest

from src.application.services.downloader import Downloader
from src.infrastructure.storage.pasta_local_service import PastaLocalService


@pytest.fixture
def downloader(tmp_path) -> Downloader:
    return Downloader(
        PastaLocalService(str(tmp_path)),
        pasta_download=str(tmp_path / "arquivos"),
        nomes_curtos_cedentes={"ALFA": "Alfa"},
    )


@pytest.mark.parametrize(
    "mensagem",
    [
        "Target page, context or browser has been closed",
        "page.goto: net::ERR_ABORTED at https://portal.example.com",
        "Frame was detached",
        "Element is outside of the viewport",
    ],
)
def test_reconhece_erros_de_sessao_morta(downloader, mensagem):
    assert downloader._erro_indica_sessao_invalida(Exception(mensagem)) is True


def test_timeout_comum_nao_e_sessao_invalida(downloader):
    assert downloader._erro_indica_sessao_invalida(Exception("Timeout 30000ms exceeded")) is False


def test_nome_curto_do_cedente_no_arquivo_secundario(downloader):
    assert downloader._get_nome_cedente_secundario("CREDOR_ALFA_GRUPO1") == "Alfa"
    assert downloader._get_nome_cedente_secundario("OUTRO_CREDOR") == "OUTRO_CREDOR"
