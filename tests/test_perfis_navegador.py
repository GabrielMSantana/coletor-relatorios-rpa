import os
import time

from src.infrastructure.browser.navegador import IDADE_MINIMA_PERFIL_ORFAO_S, Navegador


def test_limpeza_preserva_perfil_de_execucao_em_andamento(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    navegador = Navegador.__new__(Navegador)  # sem __init__: não registra sinais nem atexit
    navegador._diretorio_perfis = str(tmp_path / "perfis")
    em_uso = tmp_path / "perfis" / "playwright_profile_em_uso"
    orfao = tmp_path / "perfis" / "playwright_profile_orfao"
    em_uso.mkdir(parents=True)
    orfao.mkdir()
    antigo = time.time() - IDADE_MINIMA_PERFIL_ORFAO_S - 60
    os.utime(orfao, (antigo, antigo))

    navegador._limpar_perfis_antigos()

    assert em_uso.exists()
    assert not orfao.exists()
