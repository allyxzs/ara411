"""Interface web local do ARA 411 Cofre — só 127.0.0.1, sem rede externa.

Tema: porta circular de cofre de banco antigo ocupando a cena — volante
giratório arrastável, ferrolhos, rebites, placa gravada em arco e câmara
iluminada que se revela quando a porta abre com o relatório. API 200/400/404/405.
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
  :root {
    --latao: #b08d4f; --latao-claro: #e3cf96; --latao-escuro: #6d5527;
    --aco: #3b4047; --aco-escuro: #1d2024; --creme: #ece4cf;
  }
  body {
    margin: 0; min-height: 100vh; color: var(--creme); padding: 20px 14px 26px;
    font-family: Georgia, "Times New Roman", serif;
    /* parede de pedra do banco: blocos grandes, junta escura, vinheta */
    background:
      radial-gradient(ellipse 90% 70% at 50% 38%, transparent 55%, rgba(0,0,0,.62) 100%),
      repeating-linear-gradient(0deg, rgba(0,0,0,.5) 0 3px, transparent 3px 92px),
      repeating-linear-gradient(90deg, rgba(0,0,0,.42) 0 3px, transparent 3px 196px),
      repeating-linear-gradient(90deg, rgba(255,255,255,.03) 0 1px, transparent 1px 5px),
      linear-gradient(165deg, #43464a 0%, #31343a 48%, #23262b 100%);
  }
  .cena { max-width: 1080px; margin: 0 auto; }

  /* ===== o vão do cofre: moldura de aço na pedra ===== */
  .cofre {
    position: relative; height: min(80vh, 700px); min-height: 548px;
    border: 10px solid #2a2e33; border-radius: 10px; overflow: hidden;
    background: #141518;
    box-shadow: inset 0 0 0 3px #565c63, inset 0 0 90px rgba(0,0,0,.9),
      0 26px 70px rgba(0,0,0,.65);
    perspective: 1500px;
  }
  .rebite-moldura { position: absolute; width: 17px; height: 17px; z-index: 6;
    border-radius: 50%; pointer-events: none;
    background: radial-gradient(circle at 35% 30%, #d4d9de, #6d7278 55%, #2c3036);
    box-shadow: inset 0 -2px 3px rgba(0,0,0,.65), 0 1px 2px rgba(0,0,0,.6); }

  /* ===== interior iluminado (atrás da porta) ===== */
  .interior {
    position: absolute; inset: 0; opacity: .25; transition: opacity .9s ease;
    background:
      radial-gradient(ellipse 75% 62% at 50% 30%, rgba(255,214,140,.5), transparent 62%),
      linear-gradient(180deg, #57452a 0%, #3d2f1c 52%, #241a0f 100%);
  }
  .cofre.aberto .interior { opacity: 1; }
  .interior::before, .interior::after { /* prateleiras com caixas de arquivo */
    content: ""; position: absolute; top: 6%; bottom: 6%; width: 92px;
    background:
      repeating-linear-gradient(0deg, rgba(0,0,0,.55) 0 5px, transparent 5px 74px),
      repeating-linear-gradient(90deg, #6b5433 0 26px, #54401f 26px 30px,
        #7a6238 30px 56px, #46351b 56px 60px, #63502e 60px 88px, #3a2c16 88px 92px);
    box-shadow: inset 0 0 34px rgba(0,0,0,.75);
  }
  .interior::before { left: 0; } .interior::after { right: 0; }
  .lampada { position: absolute; left: 50%; top: 0; width: 340px; height: 150px;
    transform: translateX(-50%); pointer-events: none;
    background: radial-gradient(ellipse 50% 100% at 50% 0,
      rgba(255,226,160,.85), rgba(255,214,140,.18) 55%, transparent 75%); }

  /* folha do livro de registro, pendurada dentro da câmara */
  .folha {
    position: absolute; inset: 30px 118px 26px; overflow-y: auto;
    padding: 22px 30px 26px; color: #2b2118; border-radius: 3px;
    background:
      repeating-linear-gradient(0deg, transparent 0 27px, rgba(120,90,50,.16) 27px 28px),
      linear-gradient(175deg, #f6ecd4, #ecdcba 70%, #e2cfa4);
    box-shadow: 0 14px 44px rgba(0,0,0,.65), inset 0 0 60px rgba(150,110,55,.28);
    transform: rotate(-.4deg);
  }
  @media (max-width: 760px) { .folha { inset: 22px 14px 18px; padding: 18px; } }
  .folha .cabeca { display: flex; align-items: baseline; gap: 16px; flex-wrap: wrap;
    border-bottom: 3px double #8a6d3b; padding-bottom: 10px; }
  .folha h2 { margin: 0; font-size: 21px; letter-spacing: 3px; font-weight: normal;
    text-transform: uppercase; color: #4a3820; }
  .carimbo { display: inline-block; padding: 3px 12px; border: 2.5px solid #8c3b22;
    border-radius: 4px; color: #8c3b22; font-size: 16px; letter-spacing: 2px;
    text-transform: uppercase; transform: rotate(-3deg); opacity: .88;
    font-family: "Courier New", monospace; font-weight: bold; }
  .carimbo.calmo { border-color: #3d6b4c; color: #3d6b4c; }
  .talhe { font-family: "Courier New", monospace; font-size: 13.5px; color: #57452a;
    margin: 10px 0 4px; line-height: 1.6; word-break: break-all; }
  .lancamento { display: flex; gap: 12px; align-items: baseline; padding: 7px 2px;
    border-bottom: 1px dotted rgba(120,90,50,.45); font-size: 14px; line-height: 1.45; }
  .lancamento .sev { flex: 0 0 62px; text-align: center; padding: 1px 0;
    font-family: "Courier New", monospace; font-size: 11.5px; font-weight: bold;
    letter-spacing: 1px; text-transform: uppercase; border: 1.6px solid; border-radius: 3px;
    transform: rotate(-1.6deg); }
  .sev.alta { color: #8c3b22; border-color: #8c3b22; }
  .sev.media { color: #7a5a17; border-color: #7a5a17; }
  .sev.baixa { color: #3d6b4c; border-color: #3d6b4c; }
  .lancamento .onde { font-family: "Courier New", monospace; font-weight: bold;
    color: #33270f; word-break: break-all; }
  .lancamento .tipo { font-family: "Courier New", monospace; color: #6d5527; }
  .lancamento .mascara { font-family: "Courier New", monospace; color: #8c3b22; }
  .lancamento .detalhe { color: #4d3d24; }
  .folha .vazio { font-style: italic; color: #57452a; font-size: 16px; line-height: 1.6; }
  .fechar {
    position: absolute; right: 14px; top: 12px; z-index: 5;
    font-family: Georgia, serif; font-size: 14px; letter-spacing: 1px;
    padding: 9px 16px; border-radius: 4px; cursor: pointer; color: #241d0e;
    border: 1px solid var(--latao-escuro);
    background: linear-gradient(180deg, var(--latao-claro), var(--latao) 60%, #8a6d3b);
    box-shadow: 0 3px 0 #54401d, 0 6px 14px rgba(0,0,0,.5);
    opacity: 0; pointer-events: none; transition: opacity .5s ease .35s;
  }
  .cofre.aberto .fechar { opacity: 1; pointer-events: auto; }

  /* ===== a porta circular ===== */
  .porta {
    position: absolute; left: 50%; top: 50%; z-index: 4;
    width: min(648px, 94vw, 76vh); aspect-ratio: 1;
    transform: translate(-50%, -50%) rotateY(0deg);
    transform-origin: 2% 50%;
    transition: transform 1.5s cubic-bezier(.55,.06,.25,1);
    border-radius: 50%;
    background:
      repeating-conic-gradient(from 8deg, rgba(255,255,255,.028) 0deg 1.4deg,
        transparent 1.4deg 5deg),
      radial-gradient(circle at 38% 32%, #4d535a 0%, #363b41 42%,
        #262a2f 72%, #1b1e22 100%);
    border: 7px solid #141619;
    box-shadow: inset 0 0 0 5px #565c63, inset 0 0 0 26px rgba(0,0,0,.28),
      inset 0 0 0 31px #454b52, inset 0 14px 44px rgba(0,0,0,.75),
      inset 0 -18px 40px rgba(0,0,0,.6), 0 24px 60px rgba(0,0,0,.7);
  }
  .cofre.aberto .porta {
    transform: translate(-96%, -50%) rotateY(-76deg);
    pointer-events: none;
  }
  .cofre.treme .porta { animation: treme .45s ease; }
  @keyframes treme {
    0%,100% { margin-left: 0; } 25% { margin-left: -7px; }
    55% { margin-left: 6px; } 80% { margin-left: -3px; }
  }
  .anel { position: absolute; border-radius: 50%; pointer-events: none;
    border: 2px solid rgba(190,198,206,.22);
    box-shadow: inset 0 2px 5px rgba(0,0,0,.55), 0 1px 0 rgba(255,255,255,.07); }
  .anel.a1 { inset: 9.5%; } .anel.a2 { inset: 21%; }
  .ferrolho { position: absolute; width: 15%; height: 4.6%; border-radius: 5px;
    background: linear-gradient(180deg, #9aa1a9, #565c63 55%, #2e3238);
    border: 1.5px solid #141619; box-shadow: 0 3px 7px rgba(0,0,0,.6);
    transition: transform .7s cubic-bezier(.5,0,.3,1); pointer-events: none; }
  .rebite { position: absolute; width: 3.4%; aspect-ratio: 1; border-radius: 50%;
    transform: translate(-50%, -50%); pointer-events: none;
    background: radial-gradient(circle at 35% 30%, #d4d9de, #6d7278 55%, #2c3036);
    box-shadow: inset 0 -2px 3px rgba(0,0,0,.65); }
  .placa-gravada { position: absolute; inset: 0; pointer-events: none; }
  .placa-gravada text { fill: var(--latao-claro);
    font-family: Georgia, serif; text-shadow: none; }
  .dobradica { position: absolute; left: -3.2%; width: 7%; height: 13%;
    border-radius: 6px; background: linear-gradient(90deg, #22252a, #4d535a 60%, #2c3036);
    border: 2px solid #141619; box-shadow: 0 4px 10px rgba(0,0,0,.6); }
  .dobradica.d1 { top: 17%; } .dobradica.d2 { bottom: 17%; }

  /* mostrador de combinação, acima do volante */
  .mostrador {
    position: absolute; left: 50%; top: 27.5%; width: 19%; aspect-ratio: 1;
    transform: translate(-50%, -50%); border-radius: 50%; pointer-events: none;
    background:
      repeating-conic-gradient(from 0deg, #8f959c 0deg 1.6deg, transparent 1.6deg 12deg),
      radial-gradient(circle, #2c3036 56%, #454b52 58%, #1f2226 74%, #4d535a 100%);
    border: 4px solid #141619;
    box-shadow: inset 0 0 0 2px #6a7078, 0 6px 16px rgba(0,0,0,.6);
    transition: transform 1.2s cubic-bezier(.2,.8,.25,1);
  }
  .mostrador::after { content: ""; position: absolute; left: 50%; top: 50%;
    width: 34%; aspect-ratio: 1; transform: translate(-50%, -50%); border-radius: 50%;
    background: radial-gradient(circle at 38% 32%, #e8d9a8, #a9853f 58%, #6d5527);
    border: 2px solid #3a2f18; }
  .mostrador .risco { position: absolute; left: 50%; top: 4%; width: 5%; height: 22%;
    margin-left: -2.5%; background: var(--latao-claro); border-radius: 3px; }

  /* ===== o volante: gira com arrasto, clique ou teclado ===== */
  .volante {
    position: absolute; left: 50%; top: 58%; width: 52%; aspect-ratio: 1;
    transform: translate(-50%, -50%); padding: 0; border: 0; border-radius: 50%;
    background: transparent; cursor: grab; touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
  .volante:active { cursor: grabbing; }
  .volante:focus-visible { outline: 3px solid var(--latao-claro); outline-offset: 5px; }
  .volante svg { display: block; width: 100%; height: 100%;
    filter: drop-shadow(0 12px 20px rgba(0,0,0,.65));
    transition: transform 1.25s cubic-bezier(.25,.75,.25,1); }
  .volante.arrastando svg { transition: none; }
  .dica-volante { position: absolute; left: 50%; bottom: 5.5%; transform: translateX(-50%);
    width: 86%; text-align: center; font-style: italic; font-size: 15px;
    color: #cdbd8d; text-shadow: 0 1px 3px #000; pointer-events: none; }

  /* ===== console de latão sob o vão ===== */
  .console {
    margin-top: 16px; padding: 16px 20px 14px; border-radius: 8px;
    border: 2px solid #8a6d3b;
    background: linear-gradient(180deg, #4a3f28, #332a19 70%, #2a2214);
    box-shadow: inset 0 1px 0 rgba(216,198,144,.55), 0 12px 30px rgba(0,0,0,.55);
  }
  .console .linha { display: flex; gap: 14px; align-items: end; flex-wrap: wrap; }
  .console label { display: block; font-size: 13.5px; letter-spacing: 1px;
    color: #d8c690; margin-bottom: 6px; text-transform: uppercase; }
  .console .campo { flex: 1 1 300px; }
  input[type="text"] {
    width: 100%; padding: 11px 12px; font-size: 15px; color: #f4ecd6;
    font-family: "Courier New", monospace; background: #171410;
    border: 1px solid #8a6d3b; border-radius: 4px;
    box-shadow: inset 0 3px 8px rgba(0,0,0,.8);
  }
  input[type="text"]:focus-visible { outline: 3px solid var(--latao-claro);
    outline-offset: 1px; }
  button.acao {
    font-family: Georgia, serif; font-size: 15px; letter-spacing: 1px;
    padding: 11px 20px; border-radius: 4px; cursor: pointer; color: #241d0e;
    border: 1px solid var(--latao-escuro);
    background: linear-gradient(180deg, var(--latao-claro), var(--latao) 55%, #8a6d3b);
    box-shadow: 0 3px 0 #54401d, 0 6px 12px rgba(0,0,0,.45);
  }
  button.acao:active { transform: translateY(2px); box-shadow: 0 1px 0 #54401d; }
  button.acao:focus-visible, .fechar:focus-visible {
    outline: 3px solid #fff3cf; outline-offset: 2px; }
  button.acao.secundaria { color: var(--creme); border-color: #5a6067;
    background: linear-gradient(180deg, #4d535a, #33373d 60%, #262a2f);
    box-shadow: 0 3px 0 #141619, 0 6px 12px rgba(0,0,0,.45); }
  .status { margin: 12px 0 0; font-size: 14.5px; color: #e0d3ab; line-height: 1.55; }
  .status.erro { color: #f0b49d; }
  .status .mono, footer .mono { font-family: "Courier New", monospace; }
  footer { text-align: center; color: #a9a294; font-size: 13px; margin-top: 16px;
    line-height: 1.65; text-shadow: 0 1px 2px #000; }

  @media (prefers-reduced-motion: reduce) {
    .porta, .volante svg, .mostrador, .ferrolho, .interior, .fechar {
      transition: none !important; }
    .cofre.treme .porta { animation: none; }
  }
</style>
</head>
<body>
<main class="cena">
  <section class="cofre" id="cofre" aria-label="Porta circular do cofre ARA 411">
    <div class="interior" aria-hidden="true"><div class="lampada"></div></div>

    <article class="folha" id="folha" aria-live="polite">
      <div class="cabeca"><h2>Livro de registro</h2></div>
      <p class="vazio">A câmara está vazia por enquanto. Gire o volante da porta
      para auditar: os achados entram aqui dentro, sempre mascarados — o valor
      do segredo nunca é impresso.</p>
    </article>
    <button class="fechar" id="fechar" type="button">Fechar a porta</button>

    <div class="porta" id="porta">
      <span class="dobradica d1"></span><span class="dobradica d2"></span>
      <span class="anel a1"></span><span class="anel a2"></span>
      <svg class="placa-gravada" viewBox="0 0 400 400" aria-hidden="true">
        <defs>
          <path id="arco-topo" d="M 52,200 A 148,148 0 0 1 348,200" fill="none"/>
          <path id="arco-base" d="M 66,200 A 134,134 0 0 0 334,200" fill="none"/>
        </defs>
        <text font-size="27" letter-spacing="7">
          <textPath href="#arco-topo" startOffset="50%" text-anchor="middle">ARA 411 · COFRE</textPath>
        </text>
        <text font-size="14.5" font-style="italic" letter-spacing="1.5">
          <textPath href="#arco-base" startOffset="50%" text-anchor="middle">segredo em repouso, trancado de verdade</textPath>
        </text>
      </svg>
      <div class="mostrador" id="mostrador" aria-hidden="true"><span class="risco"></span></div>
      <button class="volante" id="volante" type="button"
        aria-label="Volante do cofre: gire com arrasto, clique ou Enter para auditar e abrir a porta">
        <svg viewBox="0 0 220 220" aria-hidden="true">
          <defs>
            <radialGradient id="latao" cx="38%" cy="32%" r="80%">
              <stop offset="0%" stop-color="#e8d9a8"/><stop offset="55%" stop-color="#a9853f"/>
              <stop offset="100%" stop-color="#5f4a20"/>
            </radialGradient>
            <radialGradient id="aco-volante" cx="38%" cy="32%" r="80%">
              <stop offset="0%" stop-color="#7d848d"/><stop offset="55%" stop-color="#454b52"/>
              <stop offset="100%" stop-color="#22252a"/>
            </radialGradient>
          </defs>
          <g id="volante-giro">
            <circle cx="110" cy="110" r="88" fill="none" stroke="url(#aco-volante)" stroke-width="15"/>
            <circle cx="110" cy="110" r="88" fill="none" stroke="rgba(227,207,150,.35)" stroke-width="2"/>
            <g stroke="url(#aco-volante)" stroke-width="13" stroke-linecap="round">
              <line x1="110" y1="110" x2="110" y2="16"/>
              <line x1="110" y1="110" x2="199" y2="81"/>
              <line x1="110" y1="110" x2="165" y2="186"/>
              <line x1="110" y1="110" x2="55" y2="186"/>
              <line x1="110" y1="110" x2="21" y2="81"/>
            </g>
            <g fill="url(#latao)" stroke="#3a2f18" stroke-width="2.5">
              <circle cx="110" cy="14" r="13"/><circle cx="201" cy="80" r="13"/>
              <circle cx="166" cy="188" r="13"/><circle cx="54" cy="188" r="13"/>
              <circle cx="19" cy="80" r="13"/>
            </g>
            <circle cx="110" cy="110" r="30" fill="url(#latao)" stroke="#3a2f18" stroke-width="3"/>
            <circle cx="110" cy="110" r="11" fill="#2c2412"/>
            <ellipse cx="99" cy="99" rx="11" ry="7" fill="rgba(255,244,205,.75)"/>
          </g>
        </svg>
      </button>
      <p class="dica-volante">arraste o volante, clique nele ou aperte Enter — a porta abre com o relatório</p>
    </div>
  </section>

  <section class="console">
    <div class="linha">
      <div class="campo">
        <label for="pasta">Pasta local para auditar</label>
        <input type="text" id="pasta" placeholder="/home/voce/projeto" autocomplete="off">
      </div>
      <button class="acao" id="auditar" type="button">Auditar pasta e abrir</button>
      <button class="acao secundaria" id="demo" type="button">Demonstração e abrir</button>
    </div>
    <p class="status" id="status" aria-live="polite">Auditoria local de
    <span class="mono">.env</span> versionável, chaves e tokens em texto puro, permissões
    frouxas, backups esquecidos e <span class="mono">.gitignore</span> incompleto.
    Sem pasta informada, o volante roda a demonstração com segredos falsos.</p>
  </section>

  <footer>Servidor local em <span class="mono">127.0.0.1:4110</span> · sem rede externa ·
  nenhum valor de segredo é impresso, guardado ou enviado.<br>
  API: <span class="mono">GET /api/saude</span> · <span class="mono">GET /api/demo</span> ·
  <span class="mono">POST /api/scan {"pasta": "..."}</span></footer>
</main>
<script>
(function () {
  var cofre = document.getElementById("cofre");
  var porta = document.getElementById("porta");
  var volante = document.getElementById("volante");
  var giroSvg = volante.querySelector("svg");
  var mostrador = document.getElementById("mostrador");
  var status = document.getElementById("status");
  var folha = document.getElementById("folha");
  var semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var pausa = semMovimento ? 0 : 1;

  // Rebites da moldura e da porta; ferrolhos radiais que recolhem ao destrancar.
  [[16,16],["calc(100% - 16px)",16],[16,"calc(100% - 16px)"],["calc(100% - 16px)","calc(100% - 16px)"]]
  .forEach(function (pos) {
    var r = document.createElement("span");
    r.className = "rebite-moldura";
    r.style.left = typeof pos[0] === "number" ? pos[0] + "px" : pos[0];
    r.style.top = typeof pos[1] === "number" ? pos[1] + "px" : pos[1];
    r.style.transform = "translate(-50%,-50%)";
    cofre.appendChild(r);
  });
  for (var i = 0; i < 24; i++) {
    var a = i * 15 * Math.PI / 180;
    var rebite = document.createElement("span");
    rebite.className = "rebite";
    rebite.style.left = (50 + 46.2 * Math.cos(a)) + "%";
    rebite.style.top = (50 + 46.2 * Math.sin(a)) + "%";
    porta.appendChild(rebite);
  }
  var ferrolhos = [];
  for (var j = 0; j < 10; j++) {
    var f = document.createElement("span");
    f.className = "ferrolho";
    porta.appendChild(f);
    ferrolhos.push(f);
  }
  function posicionarFerrolhos(recuo) { // recuo 0 = travado, 1 = recolhido
    ferrolhos.forEach(function (f, k) {
      var ang = k * 36 + 18;
      var rad = ang * Math.PI / 180;
      var dist = 43.5 - recuo * 7;
      f.style.left = (50 + dist * Math.cos(rad)) + "%";
      f.style.top = (50 + dist * Math.sin(rad)) + "%";
      f.style.transform = "translate(-50%,-50%) rotate(" + ang + "deg)";
    });
  }
  posicionarFerrolhos(0);

  var anguloVolante = 0;
  function girarVolante(angulo) {
    anguloVolante = angulo;
    giroSvg.style.transform = "rotate(" + angulo + "deg)";
    mostrador.style.transform =
      "translate(-50%,-50%) rotate(" + Math.round(-angulo / 3) + "deg)";
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
    });
  }
  function preencherFolha(dados) {
    var calmo = dados.risco < 25 ? " calmo" : "";
    var html = '<div class="cabeca"><h2>Livro de registro</h2>' +
      '<span class="carimbo' + calmo + '">' + esc(dados.veredito) + "</span></div>" +
      '<p class="talhe">risco ' + dados.risco + "/100 · " + dados.total +
      " achado(s) · alta " + dados.por_severidade.alta + " · média " +
      dados.por_severidade.media + " · baixa " + dados.por_severidade.baixa +
      " · " + dados.arquivos_analisados + " arquivo(s)<br>" + esc(dados.pasta) + "</p>";
    if (!dados.achados.length) {
      html += '<p class="vazio">Nenhum segredo mal guardado. Cofre fechado.</p>';
    } else {
      html += dados.achados.map(function (a) {
        var local = a.arquivo + (a.linha ? ":" + a.linha : "");
        return '<div class="lancamento"><span class="sev ' + esc(a.severidade) + '">' +
          esc(a.severidade) + '</span><span><span class="onde">' + esc(local) +
          '</span> · <span class="tipo">' + esc(a.tipo) + '</span> · ' +
          '<span class="mascara">' + esc(a.mascara) + '</span><br>' +
          '<span class="detalhe">' + esc(a.detalhe) + "</span></span></div>";
      }).join("");
    }
    folha.innerHTML = html;
    folha.scrollTop = 0;
  }
  function dizer(texto, erro) {
    status.textContent = texto;
    status.className = "status" + (erro ? " erro" : "");
  }

  var ocupado = false;
  function auditar(modo) {
    if (ocupado) return;
    var pasta = document.getElementById("pasta").value.trim();
    if (modo === "pasta" && !pasta) {
      dizer("Informe o caminho da pasta, ou use a demonstração.", true);
      document.getElementById("pasta").focus();
      return;
    }
    ocupado = true;
    var estavaAberto = cofre.classList.contains("aberto");
    cofre.classList.remove("aberto");
    posicionarFerrolhos(0);
    dizer("Girando o volante e auditando…");
    girarVolante(anguloVolante + 540);
    var pedido = (modo === "demo" || !pasta)
      ? fetch("/api/demo")
      : fetch("/api/scan", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({pasta: pasta})
        });
    var espera = new Promise(function (res) {
      setTimeout(res, (estavaAberto ? 950 : 650) * pausa);
    });
    Promise.all([pedido.then(function (r) {
      return r.json().then(function (d) { return {ok: r.ok, dados: d, status: r.status}; });
    }), espera]).then(function (res) {
      var resp = res[0];
      if (!resp.ok) throw new Error(resp.dados.erro || ("erro " + resp.status));
      preencherFolha(resp.dados);
      girarVolante(anguloVolante + 360 + Math.round(resp.dados.risco * 3.6));
      posicionarFerrolhos(1);
      dizer("Ferrolhos recolhidos. " + resp.dados.veredito + " — risco " +
        resp.dados.risco + "/100, " + resp.dados.total +
        " achado(s), valores sempre mascarados.");
      setTimeout(function () {
        cofre.classList.add("aberto");
        ocupado = false;
      }, 780 * pausa);
    }).catch(function (e) {
      posicionarFerrolhos(0);
      cofre.classList.add("treme");
      setTimeout(function () { cofre.classList.remove("treme"); }, 500);
      dizer("A porta não abriu: " + (e.message || "servidor local não respondeu."), true);
      ocupado = false;
    });
  }

  // Arrasto circular no volante; clique simples e teclado também abrem.
  var arrasto = null, suprimirClique = false;
  function anguloDoPonteiro(ev) {
    var r = volante.getBoundingClientRect();
    return Math.atan2(ev.clientY - (r.top + r.height / 2),
                      ev.clientX - (r.left + r.width / 2)) * 180 / Math.PI;
  }
  volante.addEventListener("pointerdown", function (ev) {
    if (ocupado) return;
    arrasto = {ultimo: anguloDoPonteiro(ev), acumulado: 0, inicio: Date.now()};
    volante.classList.add("arrastando");
    volante.setPointerCapture(ev.pointerId);
  });
  volante.addEventListener("pointermove", function (ev) {
    if (!arrasto) return;
    var atual = anguloDoPonteiro(ev);
    var delta = atual - arrasto.ultimo;
    if (delta > 180) delta -= 360;
    if (delta < -180) delta += 360;
    arrasto.ultimo = atual;
    arrasto.acumulado += delta;
    girarVolante(anguloVolante + delta);
  });
  volante.addEventListener("pointerup", function () {
    if (!arrasto) return;
    var girou = Math.abs(arrasto.acumulado);
    var rapido = Date.now() - arrasto.inicio < 450;
    arrasto = null;
    volante.classList.remove("arrastando");
    suprimirClique = true;
    setTimeout(function () { suprimirClique = false; }, 60);
    if (girou >= 110 || (girou < 8 && rapido)) auditar("auto");
    else dizer("Gire um pouco mais o volante — ou clique nele — para destrancar.");
  });
  volante.addEventListener("pointercancel", function () {
    arrasto = null;
    volante.classList.remove("arrastando");
  });
  volante.addEventListener("click", function (ev) {
    if (suprimirClique) return;
    if (ev.detail === 0) auditar("auto"); // Enter/Espaço no botão
  });

  document.getElementById("demo").addEventListener("click", function () { auditar("demo"); });
  document.getElementById("auditar").addEventListener("click", function () { auditar("pasta"); });
  document.getElementById("fechar").addEventListener("click", function () {
    cofre.classList.remove("aberto");
    setTimeout(function () {
      posicionarFerrolhos(0);
      girarVolante(anguloVolante - 360);
      dizer("Porta fechada e ferrolhos no lugar.");
    }, 900 * pausa);
  });
  document.getElementById("pasta").addEventListener("keydown", function (ev) {
    if (ev.key === "Enter") auditar("pasta");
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
