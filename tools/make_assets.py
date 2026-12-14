"""Gera assets/print.png e assets/demo.gif (820x460) com Pillow.

Ferramenta de manutenção: o ARA 411 em si usa só a biblioteca padrão.
A cena imita a interface web — cofre de banco antigo, aço escovado,
mostrador de combinação e o livro de registro com achados mascarados.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
LARGURA, ALTURA = 820, 460

ACO_ESCURO = (35, 38, 43)
ACO = (59, 64, 71)
ACO_CLARO = (106, 112, 120)
LATAO = (176, 141, 79)
LATAO_CLARO = (216, 198, 144)
CREME = (230, 225, 211)
CINZA = (174, 180, 187)
COBRE = (224, 138, 109)
VERDE = (159, 194, 168)
FUNDO_PAINEL = (24, 26, 30)

FONTES = "/usr/share/fonts/truetype/dejavu/"


def fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTES + nome, tamanho)


SERIF = lambda t: fonte("DejaVuSerif-Bold.ttf", t)  # noqa: E731
SERIF_IT = lambda t: fonte("DejaVuSerif-Italic.ttf", t)  # noqa: E731
MONO = lambda t: fonte("DejaVuSansMono.ttf", t)  # noqa: E731
MONO_B = lambda t: fonte("DejaVuSansMono-Bold.ttf", t)  # noqa: E731
SANS = lambda t: fonte("DejaVuSans.ttf", t)  # noqa: E731


def fundo() -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), ACO_ESCURO)
    d = ImageDraw.Draw(img, "RGBA")
    # aço escovado: linhas horizontais finas com brilho irregular
    rng = random.Random(411)
    for y in range(ALTURA):
        tom = rng.randint(-7, 7)
        base = tuple(max(0, min(255, c + tom)) for c in ACO_ESCURO)
        d.line([(0, y), (LARGURA, y)], fill=base)
    # porta do cofre
    d.rounded_rectangle([18, 18, LARGURA - 18, ALTURA - 18], radius=14,
                        outline=ACO_CLARO, width=3)
    d.rounded_rectangle([26, 26, LARGURA - 26, ALTURA - 26], radius=11,
                        outline=(23, 25, 29), width=2)
    for x, y in [(44, 44), (LARGURA - 44, 44), (44, ALTURA - 44),
                 (LARGURA - 44, ALTURA - 44)]:
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=ACO_CLARO,
                  outline=(30, 33, 38), width=2)
        d.ellipse([x - 4, y - 5, x + 1, y], fill=(205, 211, 218))
    return img


def placa(d: ImageDraw.ImageDraw) -> None:
    d.rounded_rectangle([235, 36, 585, 104], radius=6,
                        fill=(62, 52, 34), outline=(138, 109, 59), width=2)
    d.line([(240, 40), (580, 40)], fill=LATAO_CLARO, width=1)
    titulo = "ARA 411 · COFRE"
    f = SERIF(27)
    d.text(((LARGURA - d.textlength(titulo, font=f)) / 2, 44), titulo,
           font=f, fill=LATAO_CLARO)
    slogan = "Segredo em repouso, trancado de verdade."
    f2 = SERIF_IT(14)
    d.text(((LARGURA - d.textlength(slogan, font=f2)) / 2, 78), slogan,
           font=f2, fill=(205, 189, 141))


def mostrador(d: ImageDraw.ImageDraw, cx: int, cy: int, raio: int,
              angulo: float) -> None:
    d.ellipse([cx - raio, cy - raio, cx + raio, cy + raio],
              fill=(44, 48, 54), outline=(20, 22, 26), width=5)
    d.ellipse([cx - raio + 7, cy - raio + 7, cx + raio - 7, cy + raio - 7],
              outline=ACO_CLARO, width=2)
    for i in range(60):
        a = math.radians(i * 6 + angulo)
        r1 = raio - (16 if i % 5 == 0 else 10)
        d.line([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + (raio - 4) * math.cos(a), cy + (raio - 4) * math.sin(a))],
               fill=ACO_CLARO, width=2 if i % 5 == 0 else 1)
    f = MONO(13)
    for i in range(12):
        a = math.radians(i * 30 - 90 + angulo)
        texto = str(i * 5)
        x = cx + (raio - 32) * math.cos(a)
        y = cy + (raio - 32) * math.sin(a)
        d.text((x - d.textlength(texto, font=f) / 2, y - 8), texto,
               font=f, fill=LATAO_CLARO)
    # eixo de latão com entalhe
    r = 34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LATAO,
              outline=(58, 47, 24), width=3)
    d.ellipse([cx - r + 8, cy - r + 7, cx - 6, cy - 12],
              fill=(232, 217, 168))
    a = math.radians(angulo - 90)
    d.line([(cx, cy), (cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a))],
           fill=(44, 36, 18), width=5)
    # marcador fixo no topo
    d.polygon([(cx - 8, cy - raio - 14), (cx + 8, cy - raio - 14),
               (cx, cy - raio - 2)], fill=LATAO_CLARO)


ACHADOS = [
    ("ALTA", ".env", "env-versionavel", "—"),
    ("ALTA", ".env:2", "chave-aws", "AKIA…****"),
    ("ALTA", ".env:3", "token", "toke…****"),
    ("ALTA", ".env.bak", "backup-de-config", "—"),
    ("ALTA", "chaves/id_rsa", "permissao-frouxa", "644"),
    ("ALTA", "config/settings.ini:3", "senha", "senh…****"),
    ("ALTA", "config/app.json:2", "jwt", "eyJh…****"),
    ("MEDIA", ".gitignore", "gitignore-incompleto", "—"),
]


def painel(d: ImageDraw.ImageDraw, quantos: int) -> None:
    x0, y0, x1, y1 = 348, 126, 778, 418
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=FUNDO_PAINEL,
                        outline=(74, 79, 85), width=2)
    d.text((x0 + 18, y0 + 12), "LIVRO DE REGISTRO", font=SERIF(15),
           fill=LATAO_CLARO)
    d.text((x1 - 18 - d.textlength("risco 100/100", font=MONO_B(14)),
            y0 + 13), "risco 100/100", font=MONO_B(14), fill=COBRE)
    d.line([(x0 + 18, y0 + 38), (x1 - 18, y0 + 38)], fill=(138, 109, 59),
           width=2)
    y = y0 + 46
    for sev, onde, tipo, mascara in ACHADOS[:quantos]:
        cor = COBRE if sev == "ALTA" else LATAO_CLARO
        d.rounded_rectangle([x0 + 16, y, x0 + 72, y + 19], radius=9,
                            outline=cor, width=1)
        f = SANS(10)
        d.text((x0 + 44 - d.textlength(sev, font=f) / 2, y + 4), sev,
               font=f, fill=cor)
        d.text((x0 + 84, y + 3), onde, font=MONO(12), fill=CREME)
        d.text((x0 + 262, y + 3), tipo, font=MONO(11.5), fill=CINZA)
        d.text((x1 - 18 - d.textlength(mascara, font=MONO(12.5)), y + 3),
               mascara, font=MONO(12.5), fill=LATAO_CLARO)
        y += 26
    if quantos >= len(ACHADOS):
        d.text((x0 + 18, y1 - 30),
               "13 achados · alta 12 · média 1 · valores mascarados",
               font=SANS(13), fill=CINZA)


def cena(angulo: float, quantos: int, veredito: str) -> Image.Image:
    img = fundo()
    d = ImageDraw.Draw(img, "RGBA")
    placa(d)
    mostrador(d, 188, 258, 104, angulo)
    f = SERIF(17)
    d.text((188 - d.textlength(veredito, font=f) / 2, 384), veredito,
           font=f, fill=LATAO_CLARO)
    painel(d, quantos)
    return img


def main() -> None:
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)

    print_img = cena(angulo=140, quantos=len(ACHADOS),
                     veredito="COFRE ABERTO")
    print_img.save(assets / "print.png")

    quadros = []
    total = 18
    for i in range(total):
        progresso = i / (total - 1)
        # o mostrador gira e assenta; os achados entram um a um
        angulo = 360 * (1 - (1 - progresso) ** 3) + 140 * progresso
        quantos = min(len(ACHADOS), int(progresso * (len(ACHADOS) + 2)))
        veredito = "COFRE ABERTO" if quantos >= len(ACHADOS) else "AUDITANDO…"
        quadros.append(cena(angulo, quantos, veredito))
    quadros += [quadros[-1]] * 6  # pausa no resultado
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=170, loop=0)
    print(f"print.png e demo.gif ({len(quadros)} quadros) em {assets}")


if __name__ == "__main__":
    main()
