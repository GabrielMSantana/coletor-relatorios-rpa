"""Ponto de entrada.

    python main.py demo            # roda sem portal, banco e rede (portal falso local)
    python main.py demo --ver      # idem, com o navegador visível
    python main.py fluxo           # produção: fluxo de parcelas
    python main.py acordos         # produção: acordos
    python main.py pagamentos      # produção: pagamentos
"""
import argparse
import sys

from src.utils.log_utils import configurar_log_execucao


def main() -> int:
    parser = argparse.ArgumentParser(description="Coletor de relatórios do portal do credor (RPA)")
    parser.add_argument("comando", choices=["demo", "fluxo", "acordos", "pagamentos"])
    parser.add_argument("--ver", action="store_true", help="demo: mostra o navegador")
    parser.add_argument("--saida", default="demo_saida", help="demo: pasta dos arquivos gerados")
    args = parser.parse_args()

    if args.comando == "demo":
        from src.demo import executar_demo

        configurar_log_execucao(None)
        resultado = executar_demo(args.saida, headless=not args.ver)
        return 0 if resultado["downloads_2a_rodada"] == 0 and resultado["csv_com_ponto_e_virgula"] else 1

    from src.fabrica import criar_executor_producao

    configurar_log_execucao(args.comando)
    criar_executor_producao(args.comando).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
