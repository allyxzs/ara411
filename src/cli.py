"""Linha de comando do ARA 411 Cofre: demo, scan, serve, grafico, help."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from cofre import (HOST, NOME, PORTA, SLOGAN, demo_texto, escanear,
                   formatar_relatorio)
from grafico import escrever_grafico
from web import servir

RAIZ = Path(__file__).resolve().parent.parent

AJUDA = f"""{NOME} — {SLOGAN}
Auditoria local de configuração e segredos em repouso. Sem rede.
O valor de um segredo nunca é impresso: só arquivo:linha, tipo e máscara.

Uso:
  bin/ara411 demo              demonstração com segredos falsos embutidos
  bin/ara411 scan <pasta>      audita uma pasta local
  bin/ara411 scan <pasta> --json   mesmo relatório em JSON (mascarado)
  bin/ara411 serve [--port N]  interface web em http://{HOST}:{PORTA}
  bin/ara411 grafico [saida]   gera assets/grafico.svg (ou a saída dada)
  bin/ara411 help              esta ajuda

Códigos de saída do scan: 0 sem achado de severidade alta,
1 com achado alto, 2 erro de uso ou pasta inválida.
"""


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("help", "--help", "-h"):
        print(AJUDA)
        return 0

    comando, resto = args[0], args[1:]

    if comando == "demo":
        if resto:
            print("demo não recebe argumentos", file=sys.stderr)
            return 2
        print(demo_texto())
        return 0

    if comando == "scan":
        quer_json = "--json" in resto
        alvos = [a for a in resto if a != "--json"]
        if len(alvos) != 1:
            print("uso: bin/ara411 scan <pasta> [--json]", file=sys.stderr)
            return 2
        try:
            relatorio = escanear(alvos[0])
        except (FileNotFoundError, NotADirectoryError) as exc:
            print(f"erro: {exc}", file=sys.stderr)
            return 2
        if quer_json:
            print(json.dumps(relatorio.para_dict(),
                             ensure_ascii=False, indent=2))
        else:
            print(formatar_relatorio(relatorio))
        return 1 if relatorio.por_severidade()["alta"] else 0

    if comando == "serve":
        porta = PORTA
        if resto:
            if len(resto) == 2 and resto[0] == "--port" and resto[1].isdigit():
                porta = int(resto[1])
            else:
                print("uso: bin/ara411 serve [--port N]", file=sys.stderr)
                return 2
        servir(porta)
        return 0

    if comando == "grafico":
        if len(resto) > 1:
            print("uso: bin/ara411 grafico [saida]", file=sys.stderr)
            return 2
        destino = Path(resto[0]) if resto else RAIZ / "assets" / "grafico.svg"
        escrever_grafico(destino)
        print(f"gráfico escrito em {destino}")
        return 0

    print(f"comando desconhecido: {comando}\n", file=sys.stderr)
    print(AJUDA, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
