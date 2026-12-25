# Funcoes de arquivo (renomear, padronizar CSV, mover para o destino)
import csv
import os
import shutil
import time
from datetime import datetime
from typing import Any

from src.domain.relatorio import Produto
from src.interfaces.ismb_service import ISMBService
from src.utils.log_utils import obter_logger

log = obter_logger()


def _resolver_destino_principal(smb_service: ISMBService, tipo_relatorio: str) -> str:
    if tipo_relatorio == Produto.FLUXO:
        return smb_service.get_caminho_fluxo()
    if tipo_relatorio == Produto.ACORDOS:
        return smb_service.get_caminho_acordos()
    if tipo_relatorio == Produto.PAGAMENTOS:
        return smb_service.get_caminho_pagamentos()
    raise ValueError(f"Tipo de relatorio desconhecido: {tipo_relatorio}")


def renomear_e_mover_arquivo(
    cedente: str,
    descricao_periodo: str,
    smb_service: ISMBService,
    tipo_relatorio: str,
    pasta_download: str | None,
    tentativas: int = 3,
    delay: float = 5,
    caminho_destino: str | None = None,
    nome_arquivo: str | None = None,
    arquivo_origem: str | None = None,
) -> dict[str, Any] | None:
    """Renomeia o CSV baixado, troca o delimitador para ';' e move para o destino.

    Cada etapa tem suas próprias tentativas. Devolve nome e caminho final, ou
    None se alguma etapa esgotar as tentativas (o item fica pendente e é
    retomado na próxima execução).
    """
    pasta = pasta_download or os.getcwd()
    if arquivo_origem:
        arquivo_csv = arquivo_origem
        if not os.path.exists(arquivo_csv):
            log.error(f"[{cedente}] Arquivo de origem nao encontrado: {arquivo_csv}")
            return None
    else:
        arquivos = [f for f in os.listdir(pasta) if f.endswith(".csv")]
        if not arquivos:
            log.warning(f"[{cedente}] Nenhum arquivo CSV encontrado para renomear.")
            return None
        arquivo_csv = max([os.path.join(pasta, f) for f in arquivos], key=os.path.getctime)

    data_atual = datetime.now().strftime("%d-%m-%Y")
    novo_nome = nome_arquivo or f"{cedente}_{descricao_periodo}_{data_atual}.csv".replace(" ", "_")
    novo_caminho_local = os.path.join(pasta, novo_nome)

    for i in range(tentativas):
        try:
            os.replace(arquivo_csv, novo_caminho_local)
            log.info(f"[{cedente}] Arquivo renomeado para: {novo_nome}")
            break
        except OSError as e:
            log.warning(f"[{cedente}] Tentativa {i+1} - Erro ao renomear o arquivo: {e}")
            time.sleep(delay)
    else:
        log.error(f"[{cedente}] Falha ao renomear o arquivo apos {tentativas} tentativas.")
        return None

    for i in range(tentativas):
        try:
            temp_path = novo_caminho_local + ".tmp"
            with open(novo_caminho_local, newline="", encoding="utf-8") as original_csv:
                reader = csv.reader(original_csv)
                with open(temp_path, mode="w", newline="", encoding="utf-8") as converted_csv:
                    writer = csv.writer(converted_csv, delimiter=";")
                    for row in reader:
                        writer.writerow(row)
            os.replace(temp_path, novo_caminho_local)
            log.info(f"[{cedente}] Arquivo convertido para delimitador ';'")
            break
        except (OSError, csv.Error, UnicodeDecodeError) as e:
            log.warning(f"[{cedente}] Tentativa {i+1} - Erro ao converter delimitador: {e}")
            time.sleep(delay)
    else:
        log.error(f"[{cedente}] Falha ao converter delimitador apos {tentativas} tentativas.")
        return None

    for i in range(tentativas):
        try:
            destino = caminho_destino or _resolver_destino_principal(smb_service, tipo_relatorio)

            if not smb_service.testar_conexao(destino):
                raise ConnectionError("Falha na conexao com o compartilhamento SMB.")

            if not os.path.exists(destino):
                os.makedirs(destino)

            destino_final = os.path.join(destino, novo_nome)
            shutil.move(novo_caminho_local, destino_final)
            log.info(f"[{cedente}] Arquivo movido para: {destino_final}")
            return {
                "nome_arquivo": novo_nome,
                "caminho_destino": destino_final,
            }
        except (OSError, ConnectionError) as e:
            log.warning(f"[{cedente}] Tentativa {i+1} - Erro ao mover o arquivo: {e}")
            time.sleep(delay)

    log.error(f"[{cedente}] Falha ao mover arquivo apos {tentativas} tentativas.")
    return None
