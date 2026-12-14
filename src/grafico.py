"""Gráfico SVG determinístico: achados da demonstração, por tipo."""

from __future__ import annotations

from pathlib import Path

from cofre import NOME, SLOGAN, relatorio_demo

LARGURA = 820
ALTURA = 460


def _esc(texto: str) -> str:
    return (texto.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def gerar_svg() -> str:
    relatorio = relatorio_demo()
    por_tipo = relatorio.por_tipo()
    # Ordena por contagem (desc) e nome, para saída estável.
    itens = sorted(por_tipo.items(), key=lambda kv: (-kv[1], kv[0]))
    maior = max((v for _, v in itens), default=1)

    margem_esq, margem_dir, topo = 230, 90, 104
    largura_barra_max = LARGURA - margem_esq - margem_dir
    altura_barra, espaco = 19, 6

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" '
        f'height="{ALTURA}" viewBox="0 0 {LARGURA} {ALTURA}" '
        f'font-family="Georgia, serif">',
        f'<rect width="{LARGURA}" height="{ALTURA}" fill="#23262a"/>',
        f'<rect x="14" y="14" width="{LARGURA - 28}" height="{ALTURA - 28}" '
        'fill="none" stroke="#8a6d3b" stroke-width="2"/>',
        f'<rect x="22" y="22" width="{LARGURA - 44}" height="{ALTURA - 44}" '
        'fill="none" stroke="#4a4f55" stroke-width="1"/>',
        f'<text x="{LARGURA // 2}" y="58" text-anchor="middle" '
        f'font-size="27" fill="#d8c690" letter-spacing="3">{_esc(NOME.upper())}</text>',
        f'<text x="{LARGURA // 2}" y="84" text-anchor="middle" '
        f'font-size="15" font-style="italic" fill="#b9bec4">{_esc(SLOGAN)}</text>',
        f'<text x="{LARGURA // 2}" y="106" text-anchor="middle" '
        'font-size="13" fill="#8f959c">achados da demonstração '
        '(segredos falsos), por tipo</text>',
    ]
    y = topo + 8
    for tipo, valor in itens:
        largura = max(6, round(largura_barra_max * valor / maior))
        partes.append(
            f'<text x="{margem_esq - 12}" y="{y + 15}" text-anchor="end" '
            f'font-size="14" fill="#d7dade" font-family="monospace">'
            f'{_esc(tipo)}</text>')
        partes.append(
            f'<rect x="{margem_esq}" y="{y}" width="{largura}" '
            f'height="{altura_barra}" fill="#b08d4f"/>')
        partes.append(
            f'<rect x="{margem_esq}" y="{y}" width="{largura}" height="7" '
            'fill="#d8c690"/>')
        partes.append(
            f'<text x="{margem_esq + largura + 10}" y="{y + 15}" '
            f'font-size="15" fill="#e8e2d2">{valor}</text>')
        y += altura_barra + espaco
    sev = relatorio.por_severidade()
    partes.append(
        f'<text x="{LARGURA // 2}" y="{ALTURA - 34}" text-anchor="middle" '
        f'font-size="14" fill="#b9bec4">total {relatorio.total} achados · '
        f'alta {sev["alta"]} · média {sev["media"]} · baixa {sev["baixa"]} · '
        f'risco {relatorio.risco}/100 · valores sempre mascarados</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def escrever_grafico(destino: str | Path) -> Path:
    caminho = Path(destino)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(gerar_svg(), encoding="utf-8")
    return caminho
