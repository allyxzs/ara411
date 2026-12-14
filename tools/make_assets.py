"""Gera assets/print.png e assets/demo.gif (820x460) com Pillow.

Ferramenta de manutenção: o ARA 411 em si usa só a biblioteca padrão.
A cena imita a interface web redesenhada — porta circular de cofre de
banco antigo na parede de pedra, volante de cinco raios que gira, os
ferrolhos recolhem e a porta abre revelando a câmara iluminada com a
folha do livro de registro (achados reais da demonstração, mascarados).
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
LARGURA, ALTURA = 820, 460

PEDRA = (49, 52, 58)
ACO_ESCURO = (35, 38, 43)
ACO = (59, 64, 71)
ACO_CLARO = (125, 132, 141)
LATAO = (176, 141, 79)
LATAO_CLARO = (227, 207, 150)
CREME = (236, 228, 207)
PERGAMINHO = (243, 233, 210)
TINTA = (43, 33, 24)
COBRE = (140, 59, 34)
OLIVA = (122, 90, 23)

FONTES = "/usr/share/fonts/truetype/dejavu/"


def fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTES + nome, max(8, int(tamanho)))


SERIF = lambda t: fonte("DejaVuSerif-Bold.ttf", t)  # noqa: E731
SERIF_IT = lambda t: fonte("DejaVuSerif-Italic.ttf", t)  # noqa: E731
MONO = lambda t: fonte("DejaVuSansMono.ttf", t)  # noqa: E731
MONO_B = lambda t: fonte("DejaVuSansMono-Bold.ttf", t)  # noqa: E731
SANS = lambda t: fonte("DejaVuSans.ttf", t)  # noqa: E731

# Achados reais da demonstração (bin/ara411 demo), só máscaras.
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


def parede(d: ImageDraw.ImageDraw) -> None:
    rng = random.Random(411)
    for y in range(ALTURA):
        tom = rng.randint(-6, 6)
        d.line([(0, y), (LARGURA, y)],
               fill=tuple(max(0, min(255, c + tom)) for c in PEDRA))
    for y in range(0, ALTURA, 92):  # juntas dos blocos de pedra
        d.line([(0, y), (LARGURA, y)], fill=(24, 26, 30), width=3)
    for linha, y in enumerate(range(0, ALTURA, 92)):
        desloc = 98 if linha % 2 else 0
        for x in range(desloc, LARGURA, 196):
            d.line([(x, y), (x, y + 92)], fill=(28, 30, 35), width=3)


def interior(d: ImageDraw.ImageDraw, luz: float, quantos: int) -> None:
    """Câmara atrás da porta: prateleiras, luz quente e a folha do livro."""
    x0, y0, x1, y1 = 30, 22, LARGURA - 30, ALTURA - 22
    base = tuple(int(a + (b - a) * luz)
                 for a, b in zip((26, 22, 17), (87, 69, 42)))
    d.rectangle([x0, y0, x1, y1], fill=base)
    for lado in (x0, x1 - 74):  # prateleiras com caixas de arquivo
        for yy in range(y0 + 14, y1 - 40, 74):
            for i, cor in enumerate([(107, 84, 51), (122, 98, 56),
                                     (84, 64, 31)]):
                cor = tuple(int(c * (0.35 + 0.65 * luz)) for c in cor)
                d.rectangle([lado + 4 + i * 24, yy, lado + 24 + i * 24,
                             yy + 56], fill=cor)
            d.line([(lado, yy + 60), (lado + 74, yy + 60)],
                   fill=(20, 15, 9), width=5)
    if luz > 0.05:  # clarão da lâmpada da câmara
        for r, alfa in [(230, 46), (160, 60), (95, 80)]:
            d.ellipse([LARGURA / 2 - r, -r * 0.72, LARGURA / 2 + r, r * 0.72],
                      fill=(255, 222, 150, int(alfa * luz)))
    # folha do livro de registro
    fx0, fy0, fx1, fy1 = 196, 48, 712, 416
    tom = 0.10 + 0.90 * luz  # folha escura até a câmara acender
    d.rectangle([fx0 + 7, fy0 + 9, fx1 + 7, fy1 + 9], fill=(12, 9, 6))
    d.rectangle([fx0, fy0, fx1, fy1],
                fill=tuple(int(c * tom) for c in PERGAMINHO))
    if luz < 0.35:
        return
    d.text((fx0 + 22, fy0 + 16), "LIVRO DE REGISTRO", font=SERIF(17),
           fill=(74, 56, 32))
    carimbo = "COFRE ABERTO · 100/100"
    f = MONO_B(13)
    largura = d.textlength(carimbo, font=f)
    d.rounded_rectangle([fx1 - largura - 34, fy0 + 12, fx1 - 16, fy0 + 40],
                        radius=4, outline=COBRE, width=2)
    d.text((fx1 - largura - 25, fy0 + 18), carimbo, font=f, fill=COBRE)
    d.line([(fx0 + 22, fy0 + 50), (fx1 - 22, fy0 + 50)],
           fill=(138, 109, 59), width=2)
    d.text((fx0 + 22, fy0 + 58),
           "13 achados · alta 12 · média 1 · 7 arquivos · valores mascarados",
           font=MONO(12), fill=(87, 69, 42))
    y = fy0 + 88
    for sev, onde, tipo, mascara in ACHADOS[:quantos]:
        cor = COBRE if sev == "ALTA" else OLIVA
        d.rounded_rectangle([fx0 + 20, y, fx0 + 78, y + 20], radius=3,
                            outline=cor, width=2)
        f = MONO_B(10.5)
        d.text((fx0 + 49 - d.textlength(sev, font=f) / 2, y + 4), sev,
               font=f, fill=cor)
        d.text((fx0 + 92, y + 3), onde, font=MONO_B(12.5), fill=TINTA)
        d.text((fx0 + 300, y + 3), tipo, font=MONO(11.5), fill=(109, 85, 39))
        d.text((fx1 - 22 - d.textlength(mascara, font=MONO(12.5)), y + 3),
               mascara, font=MONO(12.5), fill=COBRE)
        d.line([(fx0 + 20, y + 27), (fx1 - 20, y + 27)],
               fill=(190, 165, 120), width=1)
        y += 33


def porta(d: ImageDraw.ImageDraw, abertura: float, angulo: float,
          recuo: float) -> None:
    """Porta circular que gira na dobradiça: elipse cada vez mais fina."""
    raio = 196
    cx = 410 - 292 * abertura
    cy = ALTURA / 2
    rx = max(26.0, raio * math.cos(math.radians(76 * abertura)))
    escala = rx / raio
    # corpo da porta com anéis concêntricos
    for r, cor, larg in [(raio, (20, 22, 26), 8), (raio - 12, ACO, 0),
                         (raio - 30, (44, 48, 54), 0), (raio - 62, ACO, 0),
                         (raio - 68, (38, 41, 46), 0)]:
        caixa = [cx - rx * r / raio, cy - r, cx + rx * r / raio, cy + r]
        if larg:
            d.ellipse(caixa, outline=cor, width=larg)
        else:
            d.ellipse(caixa, fill=cor)
    d.ellipse([cx - rx * 0.86, cy - raio * 0.86, cx + rx * 0.86,
               cy + raio * 0.86], outline=ACO_CLARO, width=2)
    # ferrolhos radiais (recolhem antes de abrir) e rebites do aro
    for k in range(10):
        a = math.radians(k * 36 + 18)
        dist = raio - 22 - recuo * 26
        x, y = cx + rx * dist / raio * math.cos(a), cy + dist * math.sin(a)
        d.ellipse([x - 8 * escala - 2, y - 7, x + 8 * escala + 2, y + 7],
                  fill=ACO_CLARO, outline=(20, 22, 26), width=2)
    for k in range(24):
        a = math.radians(k * 15)
        x = cx + rx * 0.945 * math.cos(a)
        y = cy + raio * 0.945 * math.sin(a)
        d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(150, 157, 165),
                  outline=(28, 31, 36))
    # dobradiças à esquerda
    for yy in (cy - 128, cy + 78):
        d.rounded_rectangle([cx - rx - 12, yy, cx - rx + 14, yy + 52],
                            radius=6, fill=ACO, outline=(16, 18, 21), width=2)
    if escala > 0.42:  # placa gravada, só legível com a porta de frente
        titulo = "ARA 411 · COFRE"
        f = SERIF(26 * escala + 6)
        d.text((cx - d.textlength(titulo, font=f) / 2, cy - raio + 34),
               titulo, font=f, fill=LATAO_CLARO)
        slogan = "segredo em repouso, trancado de verdade"
        f2 = SERIF_IT(15)
        d.text((cx - d.textlength(slogan, font=f2) / 2, cy + raio - 40),
               slogan, font=f2, fill=(205, 189, 141))
    # mostrador de combinação acima do volante
    mx, my, mr = cx, cy - 92, 34
    d.ellipse([mx - mr * escala, my - mr, mx + mr * escala, my + mr],
              fill=(34, 37, 42), outline=(16, 18, 21), width=3)
    for k in range(12):
        a = math.radians(k * 30 - angulo / 3)
        d.line([(mx + mr * escala * 0.78 * math.cos(a), my + mr * 0.78 * math.sin(a)),
                (mx + mr * escala * 0.95 * math.cos(a), my + mr * 0.95 * math.sin(a))],
               fill=ACO_CLARO, width=2)
    d.ellipse([mx - 11 * escala, my - 11, mx + 11 * escala, my + 11],
              fill=LATAO, outline=(58, 47, 24), width=2)
    # o volante: aro, cinco raios e maçanetas de latão
    vx, vy, vr = cx, cy + 42, 102
    pontas = []
    for k in range(5):
        a = math.radians(k * 72 - 90 + angulo)
        pontas.append((vx + vr * escala * math.cos(a),
                       vy + vr * math.sin(a)))
    for x, y in pontas:
        d.line([(vx, vy), (x, y)], fill=ACO_CLARO, width=11)
    d.ellipse([vx - vr * escala, vy - vr, vx + vr * escala, vy + vr],
              outline=ACO, width=14)
    d.ellipse([vx - vr * escala, vy - vr, vx + vr * escala, vy + vr],
              outline=(160, 168, 176), width=2)
    for x, y in pontas:
        d.ellipse([x - 13 * escala - 2, y - 13, x + 13 * escala + 2, y + 13],
                  fill=LATAO, outline=(58, 47, 24), width=2)
        d.ellipse([x - 6 * escala, y - 8, x + 1, y - 2], fill=(232, 217, 168))
    d.ellipse([vx - 27 * escala, vy - 27, vx + 27 * escala, vy + 27],
              fill=LATAO, outline=(58, 47, 24), width=3)
    d.ellipse([vx - 9 * escala, vy - 9, vx + 9 * escala, vy + 9],
              fill=(44, 36, 18))


def cena(abertura: float, angulo: float, recuo: float,
         quantos: int) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA), PEDRA)
    d = ImageDraw.Draw(img, "RGBA")
    parede(d)
    interior(d, luz=abertura, quantos=quantos)
    porta(d, abertura, angulo, recuo)
    # moldura de aço do vão, por cima de tudo, com rebites nos cantos
    d.rounded_rectangle([18, 14, LARGURA - 18, ALTURA - 14], radius=10,
                        outline=(42, 46, 51), width=10)
    d.rounded_rectangle([26, 22, LARGURA - 26, ALTURA - 22], radius=7,
                        outline=ACO_CLARO, width=2)
    for x, y in [(38, 34), (LARGURA - 38, 34), (38, ALTURA - 34),
                 (LARGURA - 38, ALTURA - 34)]:
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=ACO_CLARO,
                  outline=(28, 31, 36), width=2)
        d.ellipse([x - 4, y - 5, x + 1, y], fill=(212, 217, 222))
    if abertura < 0.05:
        dica = "arraste o volante para abrir"
        f = SERIF_IT(16)
        d.text(((LARGURA - d.textlength(dica, font=f)) / 2, ALTURA - 40),
               dica, font=f, fill=(205, 189, 141))
    return img


def main() -> None:
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)

    print_img = cena(abertura=1.0, angulo=210, recuo=1.0,
                     quantos=len(ACHADOS))
    print_img.save(assets / "print.png")

    quadros = []
    # 1) volante gira com a porta fechada; 2) ferrolhos recolhem;
    # 3) a porta abre e a câmara acende; 4) os achados entram na folha.
    for i in range(7):
        quadros.append(cena(0.0, angulo=i * 95, recuo=0.0, quantos=0))
    for i in range(1, 4):
        quadros.append(cena(0.0, angulo=570 + i * 40, recuo=i / 3, quantos=0))
    for i in range(1, 11):
        t = i / 10
        suave = 1 - (1 - t) ** 3
        quantos = min(len(ACHADOS), int(max(0.0, t - 0.35) * 14))
        quadros.append(cena(suave, angulo=690 + i * 12, recuo=1.0,
                            quantos=quantos))
    quadros.append(cena(1.0, angulo=210, recuo=1.0, quantos=len(ACHADOS)))
    quadros += [quadros[-1]] * 6  # pausa no resultado
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=150, loop=0)
    print(f"print.png e demo.gif ({len(quadros)} quadros) em {assets}")


if __name__ == "__main__":
    main()
