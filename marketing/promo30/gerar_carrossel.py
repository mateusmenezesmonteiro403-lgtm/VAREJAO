#!/usr/bin/env python3
"""Carrossel da promoção 30% OFF (3 imagens 1080x1350, feed 4:5), no estilo da referência do dono:
foto do pai com o estoque atrás, marca Varejão grande, amarelo dominante, "30%" 3D e pouco texto.

Uso: python3 marketing/promo30/gerar_carrossel.py [futebol|politica]
Saída: marketing/promo30/<tema>/slide1.jpg, slide2.jpg, slide3.jpg
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
MKT = os.path.dirname(AQUI)
FONTES = os.path.join(MKT, 'fontes')
AMARELO = (252, 209, 6)
AMARELO_ESC = (230, 160, 0)
PRETO = (17, 17, 17)
BRANCO = (255, 255, 255)
VERDE_WPP = (37, 211, 102)
W, H = 1080, 1350


def f(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def pincelada(img, pts, larg, cor, semente=1):
    """Faixa com borda irregular, imitando pincelada de tinta."""
    rnd = random.Random(semente)
    d = ImageDraw.Draw(img)
    (x0, y0), (x1, y1) = pts
    n = 60
    ang = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(ang), math.cos(ang)
    cima, baixo = [], []
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        a = larg / 2 * (0.85 + 0.15 * rnd.random())
        b = larg / 2 * (0.85 + 0.15 * rnd.random())
        cima.append((x + nx * a, y + ny * a))
        baixo.append((x - nx * b, y - ny * b))
    d.polygon(cima + baixo[::-1], fill=cor)
    # fiapos nas pontas
    for _ in range(14):
        t = rnd.choice([rnd.random() * 0.08, 1 - rnd.random() * 0.08])
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        off = (rnd.random() - 0.5) * larg
        L = rnd.randint(30, 120) * (1 if t > 0.5 else -1)
        d.line([(x + nx * off, y + ny * off), (x + nx * off + math.cos(ang) * L, y + ny * off + math.sin(ang) * L)],
               fill=cor, width=rnd.randint(3, 9))


def texto_3d(txt, fonte, cor1=(255, 236, 90), cor2=AMARELO_ESC, prof=16, contorno=8, inclina=0):
    """Texto com degradê, contorno preto grosso e extrusão 3D para baixo/direita."""
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    l, t, r, b = d0.textbbox((0, 0), txt, font=fonte, stroke_width=contorno)
    w, h = r - l + prof + 40, b - t + prof + 40
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = 20 - l, 20 - t
    for k in range(prof, 0, -1):  # extrusão
        d.text((ox + k, oy + k), txt, font=fonte, fill=(20, 20, 20), stroke_width=contorno, stroke_fill=(20, 20, 20))
    d.text((ox, oy), txt, font=fonte, fill=PRETO, stroke_width=contorno, stroke_fill=PRETO)
    # preenchimento em degradê vertical
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((ox, oy), txt, font=fonte, fill=255)
    grad = Image.new('RGBA', (w, h))
    ga = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        k = y / h
        ga[y, :, :3] = [int(cor1[i] * (1 - k) + cor2[i] * k) for i in range(3)]
        ga[y, :, 3] = 255
    grad = Image.fromarray(ga)
    img.paste(grad, (0, 0), m)
    # brilho no topo
    brilho = Image.new('L', (w, h), 0)
    ImageDraw.Draw(brilho).text((ox, oy - 4), txt, font=fonte, fill=90)
    brilho = Image.fromarray(np.asarray(brilho) * (np.linspace(1, 0, h)[:, None] > 0.6))
    img.paste(Image.new('RGBA', (w, h), (255, 255, 255, 255)), (0, 0), brilho)
    if inclina:
        img = img.transform(img.size, Image.AFFINE, (1, inclina, -inclina * h / 2, 0, 1, 0), Image.BICUBIC)
    return img


def colar(img, el, cx, cy):
    img.alpha_composite(el, (int(cx - el.width / 2), int(cy - el.height / 2)))


def fundo_foto():
    """Foto do pai com o estoque, ocupando a parte de cima/direita, misturada ao amarelo."""
    foto = Image.open(os.path.join(AQUI, 'fontes', 'pai-bracos-abertos.jpg')).convert('RGB')
    # recorte com o pai à direita do centro e o estoque atrás
    fw, fh = foto.size
    cw = 820
    x0 = 230
    crop = foto.crop((x0, 380, x0 + cw, 380 + int(cw * 1.0)))
    crop = crop.resize((W, int(W * crop.height / crop.width)), Image.LANCZOS)
    img = Image.new('RGBA', (W, H), AMARELO + (255,))
    img.paste(crop, (90, -40))
    # lateral esquerda vira amarelo suave (a marca fica sobre ela)
    lat = np.zeros((H, W), np.uint8)
    for x in range(W):
        lat[:, x] = int(np.clip((260 - x) / 170, 0, 1) * 255)
    img.paste(Image.new('RGBA', (W, H), AMARELO + (255,)), (0, 0), Image.fromarray(lat))
    # degradê para amarelo na parte de baixo
    g = Image.new('L', (W, H), 0)
    ga = np.zeros((H, W), np.uint8)
    for y in range(H):
        ga[y] = int(np.clip((y - 660) / 200, 0, 1) * 255)
    g = Image.fromarray(ga)
    img.paste(Image.new('RGBA', (W, H), AMARELO + (255,)), (0, 0), g)
    return img


def marca(img, tam=430, x=230, y=235):
    logo = Image.open(os.path.join(MKT, 'marca', 'logo.png')).convert('RGBA').resize((tam, tam), Image.LANCZOS)
    sombra = Image.new('RGBA', (tam + 60, tam + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse((30, 42, tam + 30, tam + 42), fill=(0, 0, 0, 160))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)), (x - tam // 2 - 30, y - tam // 2 - 30))
    d = ImageDraw.Draw(img)
    d.ellipse((x - tam // 2 - 10, y - tam // 2 - 10, x + tam // 2 + 10, y + tam // 2 + 10), fill=PRETO)
    img.alpha_composite(logo, (x - tam // 2, y - tam // 2))


def bloco_30(img, y=780):
    """30% gigante 3D + DE DESCONTO + EM TUDO! (o coração da arte)."""
    d = ImageDraw.Draw(img)
    # faixa preta atrás do "DE DESCONTO"
    d.polygon([(470, y - 105), (1060, y - 135), (1060, y + 95), (470, y + 120)], fill=PRETO)
    n30 = texto_3d('30%', f('InterDisplay-BlackItalic.otf', 250), prof=16, contorno=9)
    colar(img, n30, 270, y)
    de = texto_3d('DE', f('InterDisplay-BlackItalic.otf', 96), (255, 255, 255), (200, 200, 200), 6, 5)
    colar(img, de, 770, y - 60)
    desc = texto_3d('DESCONTO', f('Anton-Regular.ttf', 132), prof=8, contorno=6)
    colar(img, desc, 770, y + 45)
    pincelada(img, [(40, y + 255), (1040, y + 225)], 170, PRETO, 3)
    tudo = texto_3d('EM TUDO!', f('InterDisplay-BlackItalic.otf', 150), prof=10, contorno=7)
    colar(img, tudo, W / 2, y + 240)


def chip(img, y, txt, cor_fundo, cor_txt, tam=74):
    d = ImageDraw.Draw(img)
    fx = f('Anton-Regular.ttf', tam)
    tw = d.textlength(txt, font=fx)
    while tw > W - 120:
        tam -= 4
        fx = f('Anton-Regular.ttf', tam)
        tw = d.textlength(txt, font=fx)
    d.rounded_rectangle((W / 2 - tw / 2 - 40, y - tam * 0.62, W / 2 + tw / 2 + 40, y + tam * 0.62), radius=26,
                        fill=cor_fundo, outline=PRETO, width=5)
    d.text((W / 2, y), txt, font=fx, fill=cor_txt, anchor='mm')


def seta(img, y=1300):
    d = ImageDraw.Draw(img)
    fx = f('Anton-Regular.ttf', 50)
    x1 = W - 40
    txt = 'ARRASTA'
    tw = d.textlength(txt, font=fx)
    x0 = x1 - tw - 140
    d.rounded_rectangle((x0, y - 42, x1, y + 42), radius=42, fill=PRETO)
    d.text((x0 + 40 + tw / 2, y), txt, font=fx, fill=AMARELO, anchor='mm')
    d.polygon([(x1 - 70, y - 24), (x1 - 28, y), (x1 - 70, y + 24)], fill=AMARELO)
    d.rectangle((x1 - 92, y - 8, x1 - 64, y + 8), fill=AMARELO)


def molduras(img, semente):
    pincelada(img, [(-60, 70), (360, -40)], 70, PRETO, semente)
    pincelada(img, [(820, 1380), (1140, 1150)], 60, PRETO, semente + 1)


def slide_gancho(linha_pequena, linha_grande, cor_chip, cor_txt_chip, semente):
    img = fundo_foto()
    molduras(img, semente)
    marca(img)
    bloco_30(img, 735)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 1118), linha_pequena, font=f('Anton-Regular.ttf', 64), fill=PRETO, anchor='mm')
    chip(img, 1205, linha_grande, cor_chip, cor_txt_chip, 104)
    seta(img)
    return img.convert('RGB')


def slide_oferta():
    img = fundo_foto()
    molduras(img, 9)
    marca(img)
    d = ImageDraw.Draw(img)
    pincelada(img, [(30, 690), (1050, 660)], 150, PRETO, 4)
    tm = texto_3d('É PRA TODO MUNDO!', f('InterDisplay-BlackItalic.otf', 104), prof=8, contorno=6)
    colar(img, tm, W / 2, 675)
    n30 = texto_3d('30% OFF EM TUDO', f('Anton-Regular.ttf', 150), prof=12, contorno=8)
    colar(img, n30, W / 2, 860)
    chip(img, 1010, 'À VISTA OU PARCELADO', PRETO, AMARELO, 70)
    d.text((W / 2, 1105), 'MOTOR • CÂMBIO • LATARIA • SUSPENSÃO', font=f('Anton-Regular.ttf', 52), fill=PRETO,
           anchor='mm')
    d.text((W / 2, 1165), 'SIGA @VAREJAO_PECAS_USADAS E GARANTA', font=f('InterDisplay-Black.otf', 38), fill=PRETO,
           anchor='mm')
    d.rounded_rectangle((150, 1215, W - 150, 1300), radius=42, fill=VERDE_WPP, outline=PRETO, width=5)
    d.text((W / 2, 1257), '(38) 99956-9604', font=f('Anton-Regular.ttf', 64), fill=BRANCO, anchor='mm',
           stroke_width=3, stroke_fill=(10, 90, 40))
    d.text((W / 2, 1326), 'ENVIAMOS PARA TODO O BRASIL • ATÉ 01/01/2027', font=f('Inter-Bold.otf', 24),
           fill=PRETO, anchor='mm')
    return img.convert('RGB')


def main():
    tema = sys.argv[1] if len(sys.argv) > 1 else 'futebol'
    pasta = os.path.join(AQUI, tema)
    os.makedirs(pasta, exist_ok=True)
    if tema == 'futebol':
        s1 = slide_gancho('PRA QUEM É', 'ATLETICANO', PRETO, BRANCO, 1)
        s2 = slide_gancho('E PRA QUEM É', 'CRUZEIRENSE TAMBÉM!', (18, 52, 160), BRANCO, 2)
    else:
        s1 = slide_gancho('PRA QUEM VOTOU', '22', PRETO, AMARELO, 1)
        s2 = slide_gancho('E PRA QUEM VOTOU', '13 TAMBÉM!', PRETO, AMARELO, 2)
    s3 = slide_oferta()
    for i, s in enumerate((s1, s2, s3), 1):
        s.save(os.path.join(pasta, f'slide{i}.jpg'), quality=94)
    print(pasta)


if __name__ == '__main__':
    main()
