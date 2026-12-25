"""Configuração lida do .env.

Nada aqui quebra no import: se uma variável faltar, ela fica vazia e só faz
falta quando o recurso de produção (banco, SMB, Chrome) é usado de fato.
O modo demo e os testes não precisam de nenhuma variável.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _lista(nome: str) -> list[str]:
    bruto = os.getenv(nome, "")
    return [item.strip() for item in bruto.split(",") if item.strip()]


# Banco principal: credenciais do portal por cedente + tabela de controle
DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME", "AUTOMACOES")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
TABELA_CREDENCIAIS = os.getenv("TABELA_CREDENCIAIS", "portal.TB_CREDENCIAIS_PORTAL")
TABELA_CONTROLE = os.getenv("TABELA_CONTROLE", "relatorios.TB_CONTROLE_ARQUIVOS")

# Banco onde rodam as procedures de pós-processamento (carga dos CSVs)
DB_SERVER_POS_PROCESSAMENTO = os.getenv("DB_SERVER_POS_PROCESSAMENTO")
DB_NAME_POS_PROCESSAMENTO = os.getenv("DB_NAME_POS_PROCESSAMENTO", "PLANEJAMENTO")
PROC_POS_ACORDOS = os.getenv("PROC_POS_ACORDOS", "relatorios.PROCESSAR_ACORDOS")
PROC_POS_PAGAMENTOS = os.getenv("PROC_POS_PAGAMENTOS", "relatorios.PROCESSAR_PAGAMENTOS")

# Cedentes processados (o login de cada um fica no banco)
CEDENTES = _lista("CEDENTES")

# Compartilhamento SMB do destino principal
SMB_SERVIDOR_PRINCIPAL = os.getenv("SMB_SERVIDOR_PRINCIPAL")
SMB_LOGIN_PRINCIPAL = os.getenv("SMB_LOGIN_PRINCIPAL")
SMB_SENHA_PRINCIPAL = os.getenv("SMB_SENHA_PRINCIPAL")

# Compartilhamento SMB do destino secundário
SMB_SERVIDOR_SECUNDARIO = os.getenv("SMB_SERVIDOR_SECUNDARIO")
SMB_LOGIN_SECUNDARIO = os.getenv("SMB_LOGIN_SECUNDARIO")
SMB_SENHA_SECUNDARIO = os.getenv("SMB_SENHA_SECUNDARIO")

CAMINHO_PRINCIPAL_FLUXO = os.getenv("CAMINHO_PRINCIPAL_FLUXO", r"\\servidor-arquivos\relatorios\fluxo_parcelas")
CAMINHO_PRINCIPAL_ACORDOS = os.getenv("CAMINHO_PRINCIPAL_ACORDOS", r"\\servidor-arquivos\relatorios\acordos")
CAMINHO_PRINCIPAL_PAGAMENTOS = os.getenv("CAMINHO_PRINCIPAL_PAGAMENTOS", r"\\servidor-arquivos\relatorios\pagamentos")
CAMINHO_SECUNDARIO_FLUXO = os.getenv("CAMINHO_SECUNDARIO_FLUXO", r"\\servidor-consolidado\relatorios\fluxo_parcelas")
CAMINHO_SECUNDARIO_ACORDOS = os.getenv("CAMINHO_SECUNDARIO_ACORDOS", r"\\servidor-consolidado\relatorios\acordos")
CAMINHO_SECUNDARIO_PAGAMENTOS = os.getenv("CAMINHO_SECUNDARIO_PAGAMENTOS", r"\\servidor-consolidado\relatorios\pagamentos")

# Navegador
CHROME_PATH = os.getenv("CHROME_PATH")
HEADLESS = os.getenv("HEADLESS", "").strip().lower() in {"1", "true", "yes"}

PASTA_ARQUIVOS = os.path.join(os.getcwd(), "arquivos")
