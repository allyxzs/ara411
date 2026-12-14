"""Interface web local do ARA 411 Cofre — só 127.0.0.1, sem rede externa.

Tema: cofre de banco antigo. Aço escovado, latão gasto, mostrador de
combinação com rebites e placa gravada. API JSON com 200/400/404/405.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from cofre import HOST, NOME, PORTA, SLOGAN, escanear, relatorio_demo

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 411 Cofre — auditoria local de segredos</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; color: #e6e1d3;
    font-family: Georgia, "Times New Roman", serif;
    background:
      repeating-linear-gradient(90deg, rgba(255,255,255,.025) 0 1px,
        transparent 1px 3px),
      linear-gradient(160deg, #33373d 0%, #23262b 55%, #1b1e22 100%);
  }
  .porta {
    max-width: 1060px; margin: 26px auto; padding: 30px 34px 36px;
    border: 3px solid #555b62; border-radius: 14px; position: relative;
    background:
      repeating-linear-gradient(0deg, rgba(255,255,255,.02) 0 1px,
        transparent 1px 4px),
      linear-gradient(150deg, #3b4047, #262a2f 60%, #202329);
    box-shadow: inset 0 0 0 2px #17191d, inset 0 1px 0 #6a7078,
      0 18px 50px rgba(0,0,0,.55);
  }
  .rebite { position: absolute; width: 15px; height: 15px; border-radius: 50%;
    background: radial-gradient(circle at 35% 30%, #c9ced4, #6d7278 55%, #33373c);
    box-shadow: inset 0 -2px 3px rgba(0,0,0,.6); }
  .rebite.tl { top: 14px; left: 14px; } .rebite.tr { top: 14px; right: 14px; }
  .rebite.bl { bottom: 14px; left: 14px; } .rebite.br { bottom: 14px; right: 14px; }
  .placa {
    text-align: center; margin: 0 auto 8px; max-width: 620px;
    padding: 14px 20px 12px; border: 2px solid #8a6d3b; border-radius: 6px;
    background: linear-gradient(180deg, #4a3f28, #372e1d);
    box-shadow: inset 0 1px 0 rgba(216,198,144,.5), 0 3px 8px rgba(0,0,0,.5);
  }
  .placa h1 { margin: 0; font-size: 34px; letter-spacing: 6px; color: #e3cf96;
    text-shadow: 0 1px 0 #000, 0 -1px 0 rgba(255,240,200,.35); font-weight: normal; }
  .placa p { margin: 5px 0 0; font-style: italic; color: #cdbd8d; font-size: 16px; }
  .sub { text-align: center; color: #aeb4bb; font-size: 15px; margin: 12px auto 22px;
    max-width: 760px; line-height: 1.55; }
  .miolo { display: grid; grid-template-columns: 300px 1fr; gap: 30px; align-items: start; }
  @media (max-width: 760px) { .miolo { grid-template-columns: 1fr; } }
  .mostrador-wrap { text-align: center; }
  .mostrador {
    width: 252px; height: 252px; margin: 6px auto; border-radius: 50%;
    position: relative; transition: transform 1.1s cubic-bezier(.2,.8,.25,1);
    background:
      repeating-conic-gradient(from 0deg, #565c63 0deg 1.2deg, transparent 1.2deg 6deg),
      radial-gradient(circle, #2c3036 58%, #454b52 59%, #22252a 72%, #4d535a 100%);
    border: 6px solid #17191d;
    box-shadow: inset 0 0 0 3px #6a7078, inset 0 8px 22px rgba(0,0,0,.7),
      0 10px 26px rgba(0,0,0,.55);
  }
  .mostrador .numero { position: absolute; font-size: 15px; color: #d8c690;
    transform: translate(-50%, -50%); font-family: "Courier New", monospace; }
  .eixo {
    position: absolute; left: 50%; top: 50%; width: 86px; height: 86px;
    transform: translate(-50%, -50%); border-radius: 50%;
    background: radial-gradient(circle at 38% 32%, #e8d9a8, #a9853f 58%, #6d5527);
    border: 3px solid #3a2f18; box-shadow: 0 4px 12px rgba(0,0,0,.6);
  }
  .eixo::after { content: ""; position: absolute; left: 50%; top: 7px;
    width: 5px; height: 26px; margin-left: -2.5px; background: #2c2412;
    border-radius: 3px; }
  .marcador { width: 0; height: 0; margin: 0 auto;
    border-left: 9px solid transparent; border-right: 9px solid transparent;
    border-top: 14px solid #d8c690; }
  .veredito { font-size: 19px; letter-spacing: 2px; color: #e3cf96; margin-top: 10px;
    text-transform: uppercase; }
  .risco { color: #aeb4bb; font-size: 14px; margin-top: 3px; }
  .painel {
    border: 2px solid #4a4f55; border-radius: 8px; padding: 18px 20px;
    background: linear-gradient(180deg, rgba(0,0,0,.28), rgba(0,0,0,.16));
    box-shadow: inset 0 1px 0 rgba(255,255,255,.07);
  }
  .painel h2 { margin: 0 0 12px; font-size: 18px; letter-spacing: 3px;
    color: #d8c690; font-weight: normal; text-transform: uppercase; }
  label { display: block; font-size: 14px; color: #c6cbd1; margin-bottom: 6px; }
  input[type="text"] {
    width: 100%; padding: 11px 12px; font-size: 15px; color: #f0ead8;
    font-family: "Courier New", monospace; background: #141619;
    border: 1px solid #5a6067; border-radius: 5px;
    box-shadow: inset 0 2px 6px rgba(0,0,0,.7);
  }
  input[type="text"]:focus { outline: 2px solid #b08d4f; outline-offset: 1px; }
  .botoes { display: flex; gap: 12px; margin-top: 14px; flex-wrap: wrap; }
  button {
    font-family: Georgia, serif; font-size: 15px; letter-spacing: 1px;
    padding: 11px 20px; border-radius: 5px; cursor: pointer; color: #241d0e;
    border: 1px solid #6d5527;
    background: linear-gradient(180deg, #e3cf96, #b08d4f 55%, #8a6d3b);
    box-shadow: 0 3px 0 #54401d, 0 6px 12px rgba(0,0,0,.45);
  }
  button:active { transform: translateY(2px); box-shadow: 0 1px 0 #54401d; }
  button.secundario { color: #e6e1d3; border-color: #5a6067;
    background: linear-gradient(180deg, #4d535a, #33373d 60%, #262a2f);
    box-shadow: 0 3px 0 #141619, 0 6px 12px rgba(0,0,0,.45); }
  .contadores { display: flex; gap: 12px; margin: 18px 0 6px; flex-wrap: wrap; }
  .contador { flex: 1; min-width: 104px; text-align: center; padding: 10px 6px;
    border: 1px solid #4a4f55; border-radius: 6px; background: rgba(0,0,0,.3); }
  .contador b { display: block; font-size: 26px; color: #e3cf96; font-weight: normal; }
  .contador span { font-size: 12px; letter-spacing: 2px; color: #9aa0a7;
    text-transform: uppercase; }
  .contador.alta b { color: #e08a6d; } .contador.media b { color: #e3cf96; }
  .contador.baixa b { color: #9fc2a8; }
  table { width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 13.5px; }
  th { text-align: left; letter-spacing: 2px; font-size: 11.5px; color: #9aa0a7;
    text-transform: uppercase; padding: 8px 8px; border-bottom: 2px solid #8a6d3b; }
  td { padding: 8px; border-bottom: 1px solid #3c4148; vertical-align: top;
    color: #dde1e5; }
  td.mono, .mono { font-family: "Courier New", monospace; }
  .selo { display: inline-block; padding: 2px 9px; border-radius: 10px;
    font-size: 11.5px; letter-spacing: 1px; text-transform: uppercase;
    border: 1px solid; }
  .selo.alta { color: #f0b49d; border-color: #a3552f; background: rgba(163,85,47,.18); }
  .selo.media { color: #e3cf96; border-color: #8a6d3b; background: rgba(138,109,59,.18); }
  .selo.baixa { color: #b7d8c0; border-color: #4d7a5c; background: rgba(77,122,92,.18); }
  .aviso { color: #aeb4bb; font-size: 14px; line-height: 1.55; }
  .erro { color: #f0b49d; }
  footer { text-align: center; color: #848b93; font-size: 13px; margin-top: 26px;
    line-height: 1.6; }
  footer .mono { color: #aeb4bb; }
</style>
</head>
<body>
<main class="porta">
  <span class="rebite tl"></span><span class="rebite tr"></span>
  <span class="rebite bl"></span><span class="rebite br"></span>
  <div class="placa">
    <h1>ARA 411 · COFRE</h1>
    <p>Segredo em repouso, trancado de verdade.</p>
  </div>
  <p class="sub">Auditoria local de configuração e segredos: <span class="mono">.env</span>
  versionável, chaves e tokens em texto puro, permissões frouxas, backups esquecidos
  e <span class="mono">.gitignore</span> que não cobre o que devia. O valor do segredo
  <strong>nunca</strong> aparece — só arquivo:linha, tipo e máscara.</p>

  <div class="miolo">
    <div class="mostrador-wrap">
      <div class="marcador"></div>
      <div class="mostrador" id="mostrador"><div class="eixo"></div></div>
      <div class="veredito" id="veredito">aguardando</div>
      <div class="risco" id="risco">gire o mostrador para auditar</div>
    </div>

    <section class="painel">
      <h2>Livro de registro</h2>
      <label for="pasta">Pasta local para auditar (caminho nesta máquina)</label>
      <input type="text" id="pasta" placeholder="/home/voce/projeto" autocomplete="off">
      <div class="botoes">
        <button id="auditar" type="button">Girar e auditar</button>
        <button id="demo" type="button" class="secundario">Demonstração (segredos falsos)</button>
      </div>
      <div class="contadores">
        <div class="contador alta"><b id="c-alta">–</b><span>alta</span></div>
        <div class="contador media"><b id="c-media">–</b><span>média</span></div>
        <div class="contador baixa"><b id="c-baixa">–</b><span>baixa</span></div>
        <div class="contador"><b id="c-arquivos">–</b><span>arquivos</span></div>
      </div>
      <div id="resultado"><p class="aviso">Nada auditado ainda. A demonstração usa
      uma árvore embutida com segredos falsos e óbvios; nenhuma pasta sua é lida
      até você pedir.</p></div>
    </section>
  </div>

  <footer>Servidor local em <span class="mono">127.0.0.1:4110</span> · sem rede externa ·
  nenhum valor de segredo é impresso, guardado ou enviado.<br>
  API: <span class="mono">GET /api/saude</span> · <span class="mono">GET /api/demo</span> ·
  <span class="mono">POST /api/scan {"pasta": "..."}</span></footer>
</main>
<script>
(function () {
  var mostrador = document.getElementById("mostrador");
  // Números do mostrador de combinação, como num cofre antigo.
  for (var i = 0; i < 12; i++) {
    var ang = (i * 30 - 90) * Math.PI / 180;
    var n = document.createElement("span");
    n.className = "numero";
    n.textContent = String(i * 5);
    n.style.left = (50 + 41 * Math.cos(ang)) + "%";
    n.style.top = (50 + 41 * Math.sin(ang)) + "%";
    mostrador.appendChild(n);
  }
  var giros = 0;
  function girar(risco) {
    giros += 1;
    var alvo = giros * 360 + Math.round(risco * 3.6);
    mostrador.style.transform = "rotate(" + alvo + "deg)";
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
    });
  }
  function mostrar(dados) {
    document.getElementById("c-alta").textContent = dados.por_severidade.alta;
    document.getElementById("c-media").textContent = dados.por_severidade.media;
    document.getElementById("c-baixa").textContent = dados.por_severidade.baixa;
    document.getElementById("c-arquivos").textContent = dados.arquivos_analisados;
    document.getElementById("veredito").textContent = dados.veredito;
    document.getElementById("risco").textContent =
      "risco " + dados.risco + "/100 · " + dados.total + " achado(s) em " + dados.pasta;
    girar(dados.risco);
    var caixa = document.getElementById("resultado");
    if (!dados.achados.length) {
      caixa.innerHTML = '<p class="aviso">Nenhum segredo mal guardado. Cofre fechado.</p>';
      return;
    }
    var linhas = dados.achados.map(function (a) {
      var local = a.arquivo + (a.linha ? ":" + a.linha : "");
      return "<tr><td><span class='selo " + esc(a.severidade) + "'>" +
        esc(a.severidade) + "</span></td><td class='mono'>" + esc(local) +
        "</td><td class='mono'>" + esc(a.tipo) + "</td><td class='mono'>" +
        esc(a.mascara) + "</td><td>" + esc(a.detalhe) + "</td></tr>";
    }).join("");
    caixa.innerHTML = "<table><thead><tr><th>Severidade</th><th>Onde</th>" +
      "<th>Tipo</th><th>Máscara</th><th>Detalhe</th></tr></thead><tbody>" +
      linhas + "</tbody></table>";
  }
  function falhar(mensagem) {
    document.getElementById("resultado").innerHTML =
      '<p class="aviso erro">' + esc(mensagem) + "</p>";
    document.getElementById("veredito").textContent = "não abriu";
  }
  function pedir(url, opcoes) {
    fetch(url, opcoes).then(function (resp) {
      return resp.json().then(function (dados) {
        if (!resp.ok) { falhar(dados.erro || ("erro " + resp.status)); return; }
        mostrar(dados);
      });
    }).catch(function () { falhar("servidor local não respondeu."); });
  }
  document.getElementById("demo").addEventListener("click", function () {
    pedir("/api/demo");
  });
  document.getElementById("auditar").addEventListener("click", function () {
    var pasta = document.getElementById("pasta").value.trim();
    if (!pasta) { falhar("informe o caminho da pasta, ou use a demonstração."); return; }
    pedir("/api/scan", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({pasta: pasta})
    });
  });
  document.getElementById("pasta").addEventListener("keydown", function (ev) {
    if (ev.key === "Enter") { document.getElementById("auditar").click(); }
  });
})();
</script>
</body>
</html>
"""


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA411Cofre/1.0"

    # -- utilidades -----------------------------------------------------
    def _json(self, codigo: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _erro(self, codigo: int, mensagem: str) -> None:
        self._json(codigo, {"erro": mensagem})

    def log_message(self, formato, *args):  # silêncio: nada de log com caminho
        pass

    # -- rotas ----------------------------------------------------------
    def do_GET(self):
        rota = urlparse(self.path).path
        if rota == "/":
            corpo = PAGINA.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "servico": NOME, "slogan": SLOGAN,
                             "host": HOST, "porta": PORTA})
        elif rota == "/api/demo":
            self._json(200, relatorio_demo().para_dict())
        elif rota == "/api/scan":
            self._erro(405, "use POST /api/scan com {\"pasta\": \"...\"}")
        else:
            self._erro(404, f"rota não encontrada: {rota}")

    def do_POST(self):
        rota = urlparse(self.path).path
        if rota != "/api/scan":
            self._erro(404, f"rota não encontrada: {rota}")
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0 or tamanho > 65_536:
            self._erro(400, "corpo JSON ausente ou grande demais")
            return
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._erro(400, "JSON inválido")
            return
        pasta = dados.get("pasta") if isinstance(dados, dict) else None
        if not isinstance(pasta, str) or not pasta.strip():
            self._erro(400, "campo \"pasta\" (texto) é obrigatório")
            return
        caminho = Path(pasta.strip()).expanduser()
        if not caminho.exists():
            self._erro(400, f"pasta não encontrada: {pasta.strip()}")
            return
        if not caminho.is_dir():
            self._erro(400, f"não é uma pasta: {pasta.strip()}")
            return
        try:
            relatorio = escanear(caminho)
        except OSError as exc:
            self._erro(400, str(exc))
            return
        self._json(200, relatorio.para_dict())

    def _metodo_nao_permitido(self):
        self._erro(405, f"método {self.command} não permitido")

    do_PUT = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido


def criar_servidor(porta: int = PORTA) -> ThreadingHTTPServer:
    """Servidor preso ao 127.0.0.1 — nunca exposto à rede."""
    return ThreadingHTTPServer((HOST, porta), Manipulador)


def servir(porta: int = PORTA) -> None:
    servidor = criar_servidor(porta)
    print(f"{NOME} em http://{HOST}:{porta}  (Ctrl+C para fechar o cofre)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\ncofre fechado.")
    finally:
        servidor.server_close()
