#!/usr/bin/env python3
"""Revisão técnica de uma arte antes da entrega.

Uso: python3 marketing/design-kit/revisar.py <arte.png> <plataforma>
Plataformas: feed (1080x1350), quadrado (1080x1080), story (1080x1920), reels_capa (1080x1920),
             facebook (1200x630), youtube_capa (1280x720)

Confere: dimensões exatas, presença do amarelo da marca, contraste mínimo, e gera uma prévia com as
áreas de segurança da plataforma marcadas (revisao_<arte>.png) para inspeção visual.
A revisão de texto (ortografia, preço, telefone) e alinhamento é feita olhando a prévia.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PLATAFORMAS = {
    # (largura, altura, margens de segurança: topo, base, laterais) — áreas cobertas pela interface do app
    'feed': (1080, 1350, 60, 60, 60),
    'quadrado': (1080, 1080, 60, 60, 60),
    'story': (1080, 1920, 250, 340, 60),
    'reels_capa': (1080, 1920, 250, 420, 60),
    'facebook': (1200, 630, 40, 40, 40),
    'youtube_capa': (1280, 720, 40, 90, 40),
}


def main():
    arte, plat = sys.argv[1], sys.argv[2]
    w, h, st, sb, sl = PLATAFORMAS[plat]
    im = Image.open(arte).convert('RGB')
    ok = True
    print(f'Arquivo: {arte}')
    if im.size != (w, h):
        print(f'  ERRO dimensões {im.size}, esperado {(w, h)}')
        ok = False
    else:
        print(f'  OK dimensões {im.size}')
    a = np.asarray(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    amarelo = ((r > 220) & (g > 170) & (b < 90)).mean()
    preto = ((r < 50) & (g < 50) & (b < 50)).mean()
    print(f'  Amarelo da marca: {amarelo:.0%} da área | preto: {preto:.0%}')
    if amarelo < 0.25:
        print('  AVISO: amarelo abaixo de 25% — a marca pode não estar dominando a peça')
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    print(f'  Contraste (desvio de luminância): {lum.std():.0f}' + ('  AVISO: imagem lavada' if lum.std() < 40 else ''))
    tam = os.path.getsize(arte) / 1e6
    print(f'  Tamanho: {tam:.1f} MB' + ('  AVISO: acima de 8 MB (limite do Instagram para imagens)' if tam > 8 else ''))
    prev = im.copy()
    d = ImageDraw.Draw(prev, 'RGBA')
    d.rectangle((0, 0, w, st), fill=(255, 0, 0, 60))
    d.rectangle((0, h - sb, w, h), fill=(255, 0, 0, 60))
    d.rectangle((0, 0, sl, h), fill=(255, 0, 0, 40))
    d.rectangle((w - sl, 0, w, h), fill=(255, 0, 0, 40))
    for k in (1, 2):
        d.line((w * k / 3, 0, w * k / 3, h), fill=(0, 200, 255, 90), width=2)
        d.line((0, h * k / 3, w, h * k / 3), fill=(0, 200, 255, 90), width=2)
    d.line((w / 2, 0, w / 2, h), fill=(255, 0, 255, 120), width=2)
    saida = os.path.join(os.path.dirname(arte), 'revisao_' + os.path.basename(arte))
    prev.save(saida)
    print(f'  Prévia com áreas de segurança (vermelho) e grade: {saida}')
    print('  RESULTADO:', 'OK' if ok else 'CORRIGIR')


if __name__ == '__main__':
    main()
