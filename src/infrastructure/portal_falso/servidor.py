"""Portal do credor falso, servido localmente para a demo e os testes.

Reproduz o que o robô precisa do portal real:
- tela de login (com a mensagem de "usuário ou senha inválidos");
- menu de relatórios que abre as telas de filtro;
- consulta por período que mostra o botão de exportar, ou nada se não houver dados;
- exportação de CSV separado por vírgula (o robô converte para ';').

Roda numa thread com `ThreadingHTTPServer`, numa porta livre de 127.0.0.1.
"""
import html
import random
import secrets
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from src.domain.relatorio import Produto


@dataclass
class UsuarioPortal:
    senha: str
    # produtos sem dados para este usuário (o robô deve registrar INDISPONIVEL)
    produtos_indisponiveis: set[str] = field(default_factory=set)


_PAGINA_LOGIN = """<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><title>Portal do Credor</title></head>
<body>
<h1>Portal do Credor (simulado)</h1>
<form method="post" action="/login">
  <input id="login:usuario" name="usuario" placeholder="Usuário">
  <input id="login:senha" name="senha" type="password" placeholder="Senha">
  <button id="login:entrar" type="submit"><span>></span><span>Entrar</span></button>
</form>
{erro}
</body></html>"""

_TELAS = {
    Produto.FLUXO: ("fluxo", "rel_fluxo_parcelas", "Fluxo de parcelas"),
    Produto.ACORDOS: ("acordos", "rel_acordos", "Acordos"),
    Produto.PAGAMENTOS: ("pagamentos", "rel_pagamentos", "Pagamentos"),
}


def _secao(produto: str, disponivel: bool) -> str:
    sufixo, _, titulo = _TELAS[produto]
    return f"""
<section id="secao_{sufixo}" class="tela" style="display:none">
  <h2>{titulo}</h2>
  <input id="filtro_{sufixo}:data_inicial" placeholder="dd/mm/aaaa">
  <input id="filtro_{sufixo}:data_final" placeholder="dd/mm/aaaa">
  <button id="filtro_{sufixo}:consultar" onclick="consultar('{produto}', '{sufixo}', {str(disponivel).lower()})">Consultar</button>
  <div id="resultado_{sufixo}"></div>
</section>"""


def _pagina_portal(usuario: str, indisponiveis: set[str]) -> str:
    itens_menu = "".join(
        f'<li><a href="#" id="menu:{menu}" onclick="abrir(\'{sufixo}\');return false;">{titulo}</a></li>'
        for sufixo, menu, titulo in _TELAS.values()
    )
    secoes = "".join(_secao(produto, produto not in indisponiveis) for produto in _TELAS)
    return f"""<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><title>Portal do Credor</title></head>
<body>
<p>Logado como {html.escape(usuario)}</p>
<nav id="menu">
  <a href="#" id="menu:relatorios" onclick="document.getElementById('submenu').style.display='block';return false;">Relatórios</a>
  <ul id="submenu" style="display:none">{itens_menu}</ul>
</nav>
{secoes}
<script>
function abrir(sufixo) {{
  document.querySelectorAll('.tela').forEach(function (s) {{ s.style.display = 'none'; }});
  document.getElementById('resultado_' + sufixo).innerHTML = '';
  document.getElementById('secao_' + sufixo).style.display = 'block';
}}
function consultar(produto, sufixo, disponivel) {{
  var inicio = document.getElementById('filtro_' + sufixo + ':data_inicial').value;
  var fim = document.getElementById('filtro_' + sufixo + ':data_final').value;
  var alvo = document.getElementById('resultado_' + sufixo);
  if (!disponivel) {{ alvo.innerHTML = '<p>Nenhum registro encontrado.</p>'; return; }}
  var url = '/exportar?' + new URLSearchParams({{produto: produto, inicio: inicio, fim: fim}}).toString();
  alvo.innerHTML = '<a id="tabela_' + sufixo + ':exportar" href="' + url + '">Exportar CSV</a>';
}}
</script>
</body></html>"""


def _gerar_csv(produto: str, inicio: str, fim: str) -> str:
    aleatorio = random.Random(f"{produto}{inicio}{fim}")
    linhas = ["contrato,cliente,vencimento,valor,situacao"]
    for i in range(aleatorio.randint(5, 25)):
        valor = f"{aleatorio.uniform(80, 2500):.2f}"
        situacao = aleatorio.choice(["ABERTO", "PAGO", "ACORDO"])
        linhas.append(f"{aleatorio.randint(100000, 999999)},Cliente {i + 1},{fim},{valor},{situacao}")
    return "\n".join(linhas) + "\n"


class PortalFalso:
    def __init__(self, usuarios: dict[str, UsuarioPortal]):
        self.usuarios = usuarios
        self.sessoes: dict[str, str] = {}
        self.downloads: list[dict[str, str]] = []
        self.logins_recusados = 0
        self._lock = threading.Lock()
        self._servidor = ThreadingHTTPServer(("127.0.0.1", 0), self._criar_handler())
        self._thread = threading.Thread(target=self._servidor.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, porta = self._servidor.server_address[:2]
        return f"http://{host}:{porta}/"

    def __enter__(self) -> "PortalFalso":
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._servidor.shutdown()
        self._servidor.server_close()

    def _criar_handler(self) -> type[BaseHTTPRequestHandler]:
        portal = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_: object) -> None:  # silencia o log padrão do http.server
                pass

            def _responder(self, status: int, corpo: str, tipo: str = "text/html; charset=utf-8", extras: dict[str, str] | None = None) -> None:
                dados = corpo.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(dados)))
                for chave, valor in (extras or {}).items():
                    self.send_header(chave, valor)
                self.end_headers()
                self.wfile.write(dados)

            def _usuario_logado(self) -> str | None:
                for parte in self.headers.get("Cookie", "").split(";"):
                    chave, _, valor = parte.strip().partition("=")
                    if chave == "sessao":
                        return portal.sessoes.get(valor)
                return None

            def do_GET(self) -> None:  # noqa: N802
                rota = urlparse(self.path)
                if rota.path == "/":
                    self._responder(200, _PAGINA_LOGIN.format(erro=""))
                    return

                usuario = self._usuario_logado()
                if not usuario:
                    self._responder(302, "", extras={"Location": "/"})
                    return

                if rota.path == "/portal":
                    indisponiveis = portal.usuarios[usuario].produtos_indisponiveis
                    self._responder(200, _pagina_portal(usuario, indisponiveis))
                elif rota.path == "/exportar":
                    filtro = {k: v[0] for k, v in parse_qs(rota.query).items()}
                    produto = filtro.get("produto", "")
                    with portal._lock:
                        portal.downloads.append({"usuario": usuario, **filtro})
                    csv_texto = _gerar_csv(produto, filtro.get("inicio", ""), filtro.get("fim", ""))
                    self._responder(
                        200,
                        csv_texto,
                        tipo="text/csv; charset=utf-8",
                        extras={"Content-Disposition": f'attachment; filename="relatorio_{produto}.csv"'},
                    )
                else:
                    self._responder(404, "nao encontrado")

            def do_POST(self) -> None:  # noqa: N802
                if urlparse(self.path).path != "/login":
                    self._responder(404, "nao encontrado")
                    return
                tamanho = int(self.headers.get("Content-Length", "0"))
                campos = {k: v[0] for k, v in parse_qs(self.rfile.read(tamanho).decode("utf-8")).items()}
                usuario = campos.get("usuario", "")
                cadastro = portal.usuarios.get(usuario)
                if not cadastro or cadastro.senha != campos.get("senha"):
                    with portal._lock:
                        portal.logins_recusados += 1
                    erro = '<p class="erro">Usuário ou senha inválidos</p>'
                    self._responder(200, _PAGINA_LOGIN.format(erro=erro))
                    return
                token = secrets.token_hex(16)
                portal.sessoes[token] = usuario
                self._responder(303, "", extras={"Location": "/portal", "Set-Cookie": f"sessao={token}; Path=/"})

        return Handler
