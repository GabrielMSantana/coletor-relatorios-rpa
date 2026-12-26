import os
import time

from src.domain.relatorio import Produto
from src.infrastructure.storage.pasta_local_service import PastaLocalService
from src.utils.file_utils import renomear_e_mover_arquivo


def _csv_baixado(pasta, nome="relatorio.csv"):
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, nome)
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        arquivo.write('contrato,cliente,valor\n123,"Silva, Maria",10.50\n')
    return caminho


def test_padroniza_o_csv_e_move_para_o_destino_principal(tmp_path):
    downloads = str(tmp_path / "arquivos")
    origem = _csv_baixado(downloads)
    destino = PastaLocalService(str(tmp_path / "compartilhamento"))

    resultado = renomear_e_mover_arquivo(
        "CREDOR_A", "proximo_mes_manha", destino, Produto.FLUXO, downloads, delay=0, arquivo_origem=origem
    )

    assert resultado["nome_arquivo"].startswith("CREDOR_A_proximo_mes_manha_")
    assert os.path.dirname(resultado["caminho_destino"]) == destino.get_caminho_fluxo()
    with open(resultado["caminho_destino"], encoding="utf-8") as arquivo:
        linhas = arquivo.read().splitlines()
    # vírgula dentro do campo é preservada; o separador vira ';'
    assert linhas == ["contrato;cliente;valor", "123;Silva, Maria;10.50"]
    assert not os.listdir(downloads)


def test_destino_secundario_usa_nome_fixo(tmp_path):
    downloads = str(tmp_path / "arquivos")
    origem = _csv_baixado(downloads)
    destino = PastaLocalService(str(tmp_path / "compartilhamento"))

    resultado = renomear_e_mover_arquivo(
        "CREDOR_A", "acordos_secundario", destino, Produto.ACORDOS, downloads, delay=0,
        caminho_destino=destino.get_caminho_acordos_secundario(), nome_arquivo="Acordos_A.csv", arquivo_origem=origem,
    )

    assert resultado["caminho_destino"] == os.path.join(destino.get_caminho_acordos_secundario(), "Acordos_A.csv")


def test_sem_arquivo_de_origem_usa_o_csv_mais_recente_da_pasta(tmp_path):
    downloads = str(tmp_path / "arquivos")
    _csv_baixado(downloads, "antigo.csv")
    time.sleep(0.05)
    _csv_baixado(downloads, "novo.csv")
    destino = PastaLocalService(str(tmp_path / "compartilhamento"))

    resultado = renomear_e_mover_arquivo("CREDOR_A", "x", destino, Produto.PAGAMENTOS, downloads, delay=0)

    assert resultado is not None
    assert os.listdir(downloads) == ["antigo.csv"]


def test_compartilhamento_fora_do_ar_devolve_none_e_mantem_o_arquivo_local(tmp_path):
    downloads = str(tmp_path / "arquivos")
    origem = _csv_baixado(downloads)
    destino = PastaLocalService(str(tmp_path / "compartilhamento"), disponivel=False)

    resultado = renomear_e_mover_arquivo(
        "CREDOR_A", "x", destino, Produto.FLUXO, downloads, tentativas=2, delay=0, arquivo_origem=origem
    )

    assert resultado is None
    assert len(os.listdir(downloads)) == 1  # nada se perde: fica para a próxima execução


def test_arquivo_de_origem_inexistente_devolve_none(tmp_path):
    destino = PastaLocalService(str(tmp_path / "compartilhamento"))
    resultado = renomear_e_mover_arquivo(
        "CREDOR_A", "x", destino, Produto.FLUXO, str(tmp_path), delay=0, arquivo_origem=str(tmp_path / "nao_existe.csv")
    )
    assert resultado is None
