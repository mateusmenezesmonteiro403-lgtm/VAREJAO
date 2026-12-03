"""Monta o fundo panorâmico do carrossel (3240x1350): fundo de estúdio contínuo, corda e Zé Pistão."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 3240, 1350
lona = Image.open('fontes/lona_raw.png').convert('RGB')
f = 0.72
lona = lona.resize((int(lona.width * f), int(lona.height * f)), Image.LANCZOS).crop((0, 45, 1080, 45 + H))
pano = Image.new('RGB', (W, H))
pano.paste(lona, (2160, 0))
# fundo dos slides 1-2: cada linha com a cor da borda esquerda da lona (estúdio contínuo) + leve variação
arr = np.asarray(lona).astype(np.float32)
borda = arr[:, 0:30].mean(1)  # (H,3)
xs = np.linspace(0, 1, 2160)[None, :, None]
luz = 1.0 + 0.10 * np.exp(-((np.linspace(0, 2160, 2160) - 700) / 900) ** 2)[None, :, None]  # luz suave atrás do Zé
fundo = np.clip(borda[:, None, :] * luz, 0, 255).astype(np.uint8)
pano.paste(Image.fromarray(fundo), (0, 0))
pano = pano.convert('RGBA')

# corda: de (915,551) larg 50 até (2160,823) larg 14, levemente curva
p0, p1 = np.array([915.0, 551.0]), np.array([2166.0, 823.0])
ctrl = (p0 + p1) / 2 + np.array([0, 18])
def ponto(t):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * ctrl + t ** 2 * p1
N = 900
pts = [ponto(t) for t in np.linspace(0, 1, N)]
larg = np.linspace(50, 14, N)
corda = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(corda)
# sombra no chão (difusa)
sombra = Image.new('RGBA', (W, H), (0, 0, 0, 0))
ds = ImageDraw.Draw(sombra)
for i in range(0, N - 1, 3):
    x, y = pts[i]
    yy = 1050 + (y - 551) * 0.35
    ds.ellipse((x - larg[i], yy - 6, x + larg[i], yy + 6), fill=(0, 0, 0, 40))
pano.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(14)))
for i in range(N - 1):
    (x, y), (x2, y2) = pts[i], pts[i + 1]
    ang = math.atan2(y2 - y, x2 - x)
    nx, ny = -math.sin(ang), math.cos(ang)
    w = larg[i] / 2
    d.polygon([(x + nx * w, y + ny * w), (x - nx * w, y - ny * w), (x2 - nx * w, y2 - ny * w), (x2 + nx * w, y2 + ny * w)],
              fill=(190, 160, 110, 255))
# fios torcidos: faixas diagonais escuras/claras
s = 0.0
for i in range(N - 1):
    (x, y), (x2, y2) = pts[i], pts[i + 1]
    seg = math.hypot(x2 - x, y2 - y)
    s += seg
    passo = larg[i] * 0.55
    if s >= passo:
        s = 0
        ang = math.atan2(y2 - y, x2 - x)
        nx, ny = -math.sin(ang), math.cos(ang)
        tx, ty = math.cos(ang), math.sin(ang)
        w = larg[i] / 2
        a = (x + nx * w - tx * w * 0.6, y + ny * w - ty * w * 0.6)
        b = (x - nx * w + tx * w * 0.6, y - ny * w + ty * w * 0.6)
        d.line([a, b], fill=(120, 92, 55, 255), width=max(2, int(larg[i] * 0.14)))
        a2 = (a[0] + tx * passo * 0.35, a[1] + ty * passo * 0.35)
        b2 = (b[0] + tx * passo * 0.35, b[1] + ty * passo * 0.35)
        d.line([a2, b2], fill=(225, 200, 150, 255), width=max(1, int(larg[i] * 0.08)))
# sombreado cilíndrico: borda de baixo mais escura
sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
dsh = ImageDraw.Draw(sh)
for i in range(0, N - 1, 2):
    x, y = pts[i]
    w = larg[i] / 2
    dsh.line([(x, y + w * 0.35), (x + 2, y + w)], fill=(60, 40, 20, 90), width=max(2, int(w * 0.6)))
mask = corda.getchannel('A')
sh.putalpha(Image.fromarray(np.minimum(np.asarray(sh.getchannel('A')), np.asarray(mask))))
corda.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
corda.putalpha(mask)
pano.alpha_composite(corda.filter(ImageFilter.GaussianBlur(0.6)))

ze = Image.open('fontes/ze_ok.png').convert('RGBA')
fz = 1180 / ze.height
ze = ze.resize((int(ze.width * fz), 1180), Image.LANCZOS)
# sombra do Zé no chão
sz = Image.new('RGBA', (W, H), (0, 0, 0, 0))
ImageDraw.Draw(sz).ellipse((60, 1270, 900, 1345), fill=(0, 0, 0, 90))
pano.alpha_composite(sz.filter(ImageFilter.GaussianBlur(22)))
pano.alpha_composite(ze, (30, 140))
pano.convert('RGB').save('pano_fundo.png')
print('ok', ze.size)
