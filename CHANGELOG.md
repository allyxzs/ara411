# Changelog — ARA 411 Cofre

## 1.1.0 — 2026-12-14 (redesenho de interface)

- A página vira um objeto só: porta circular de cofre de banco antigo na
  parede de pedra, com rebites, ferrolhos radiais, placa gravada em arco,
  mostrador de combinação e volante de cinco raios com maçanetas de latão.
- Girar o volante com arrasto, clique ou teclado (Enter/Espaço) — ou usar
  os botões do console de latão — audita, recolhe os ferrolhos e abre a
  porta na dobradiça, revelando a câmara iluminada com a folha do livro de
  registro (achados mascarados e carimbo do veredito). Erro faz a porta
  tremer sem abrir; há botão para fechar e `prefers-reduced-motion` é
  respeitado.
- Núcleo, CLI, API JSON e valores intactos; segredos continuam nunca
  impressos. `demo.gif`/`print.png` regenerados (820×460) com a porta
  abrindo, logo novo com o volante e `grafico.svg` com a porta circular
  atrás das barras, conferido byte a byte.

## 1.0.0 — 2026-12-14

- Primeira versão: auditoria local de configuração e segredos em repouso,
  em Python 3.12 só com a biblioteca padrão, sem rede.
- CLI `bin/ara411` com `demo`, `scan <pasta> [--json]`, `serve`,
  `grafico` e `help`.
- Detecta `.env` versionável, chaves AWS, cabeçalho de chave privada,
  JWT, `Bearer`, `token=`/`password=` e afins, permissões frouxas em
  arquivos sensíveis, `.gitignore` ausente/incompleto e backups de
  configuração esquecidos.
- Valores nunca são impressos: só arquivo:linha, tipo e máscara.
- Interface web local em `127.0.0.1:4110` (cofre de banco antigo, aço
  escovado e mostrador de combinação) com API JSON 200/400/404/405.
- Demonstração embutida com segredos falsos e óbvios; gráfico SVG
  determinístico gerado a partir dela.
