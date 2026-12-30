#!/usr/bin/env python3
"""Renderiza o vídeo institucional do Varejão (vídeo do proprietário) quadro a quadro.

Uso:
  python3 render_institucional.py <pasta_trabalho> [--preview]

<pasta_trabalho> deve conter:
  frames/<seg>/%05d.png      quadros originais de cada trecho (30 fps)
  all_up/<seg>_%05d.png      (opcional) quadros melhorados por IA; se faltar, usa ampliação comum
  words.json                 palavras com tempos (whisper) por vídeo-fonte
Gera: <pasta_trabalho>/saida.mp4 (ou preview.mp4 em meia resolução com --preview)
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.dirname(BASE)
FONTES = os.path.join(BASE, 'fontes')
AMARELO = (252, 209, 6)
PRETO = (17, 17, 17)
BRANCO = (255, 255, 255)
CIANO = (62, 242, 255)
FPS = 30
W, H = 1080, 1920


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


F_LEG = fonte('InterDisplay-Black.otf', 88)
F_TIT = fonte('InterDisplay-BlackItalic.otf', 104)
F_MED = fonte('InterDisplay-Black.otf', 64)
F_PEQ = fonte('Inter-Bold.otf', 40)
F_NUM = fonte('InterDisplay-BlackItalic.otf', 300)


def ease_out(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = min(max(x, 0), 1)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------------------------------------------------------------- enquadramento
ENQ = {  # centro relativo (x, y) e zoom base de cada vídeo-fonte
    'v1': ((0.50, 0.42), 1.00),
    'v2': ((0.43, 0.55), 2.45),
    'v3': ((0.47, 0.55), 1.55),
}


def enquadrar(img, src, k, prog):
    """Corta e amplia; alterna zoom a cada trecho (corte com 'punch-in') + leve aproximação contínua."""
    (cx, cy), z = ENQ[src]
    z *= (1.0, 1.16)[k % 2] * (1 + 0.035 * prog)
    iw, ih = img.size
    cw, ch = iw / z, ih / z
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


# ---------------------------------------------------------------- holograma 3D (wireframe girando)
def poligono_extrudado(pts2d, prof=0.35):
    p = np.array(pts2d, float)
    p -= p.mean(0)
    p /= np.abs(p).max()
    n = len(p)
    v = np.concatenate([np.c_[p, np.full(n, prof)], np.c_[p, np.full(n, -prof)]])
    e = [(i, (i + 1) % n) for i in range(n)] + [(n + i, n + (i + 1) % n) for i in range(n)] + \
        [(i, n + i) for i in range(n)]
    return v, e


def forma_engrenagem(dentes=10):
    pts = []
    for i in range(dentes * 4):
        a = 2 * math.pi * i / (dentes * 4)
        r = 1.0 if (i % 4) in (1, 2) else 0.78
        pts.append((r * math.cos(a), r * math.sin(a)))
    return poligono_extrudado(pts, 0.25)


def forma_estrela():
    pts = []
    for i in range(10):
        a = math.pi / 2 + 2 * math.pi * i / 10
        r = 1.0 if i % 2 == 0 else 0.45
        pts.append((r * math.cos(a), -r * math.sin(a)))
    return poligono_extrudado(pts, 0.25)


def forma_escudo():
    pts = [(-0.8, -1), (0.8, -1), (0.85, -0.1), (0.6, 0.5), (0, 1.0), (-0.6, 0.5), (-0.85, -0.1)]
    return poligono_extrudado(pts, 0.22)


def forma_documento():
    pts = [(-0.7, -1), (0.35, -1), (0.7, -0.65), (0.7, 1), (-0.7, 1)]
    v, e = poligono_extrudado(pts, 0.08)
    # linhas de texto do documento (na face da frente)
    base = len(v)
    linhas = []
    for k, y in enumerate((-0.45, -0.15, 0.15, 0.45)):
        linhas += [(-0.45, y, 0.09), (0.45 if k < 3 else 0.1, y, 0.09)]
    v = np.concatenate([v, np.array(linhas)])
    e += [(base + 2 * i, base + 2 * i + 1) for i in range(4)]
    return v, e


def forma_bloco_motor():
    # bloco do motor: caixa + 4 cilindros (círculos) no topo
    v, e = [], []

    def caixa(x0, y0, z0, x1, y1, z1):
        b = len(v)
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (z0, z1):
                    v.append((x, y, z))
        for i in range(8):
            for j in range(i + 1, 8):
                if bin(i ^ j).count('1') == 1:
                    e.append((b + i, b + j))
    caixa(-1, -0.2, -0.45, 1, 0.8, 0.45)
    caixa(-0.9, -0.6, -0.35, 0.9, -0.2, 0.35)
    for c in range(4):
        cx = -0.68 + c * 0.45
        b = len(v)
        for i in range(12):
            a = 2 * math.pi * i / 12
            v.append((cx + 0.17 * math.cos(a), -0.6, 0.17 * math.sin(a)))
        e += [(b + i, b + (i + 1) % 12) for i in range(12)]
    return np.array(v, float), e


FORMAS = {'engrenagem': forma_engrenagem(), 'estrela': forma_estrela(), 'escudo': forma_escudo(),
          'documento': forma_documento(), 'motor': forma_bloco_motor()}


def holograma(forma, t, tam=300, cor=CIANO):
    """Desenha um objeto wireframe girando, com brilho e linhas de varredura (efeito holograma)."""
    v, e = FORMAS[forma]
    ay, ax = t * 1.6, 0.35 + 0.15 * math.sin(t * 1.3)
    ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    p = v @ ry.T @ rx.T
    esc = tam * 0.38
    s = 4.0 / (4.0 + p[:, 2])
    xy = np.c_[p[:, 0] * s * esc + tam / 2, p[:, 1] * s * esc + tam / 2]
    img = Image.new('RGBA', (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, j in e:
        d.line([tuple(xy[i]), tuple(xy[j])], fill=cor + (255,), width=4)
    brilho = img.filter(ImageFilter.GaussianBlur(9))
    base = Image.new('RGBA', (tam, tam), (0, 0, 0, 0))
    fundo = Image.new('RGBA', (tam, tam), (0, 0, 0, 0))
    ImageDraw.Draw(fundo).ellipse((tam * 0.08, tam * 0.08, tam * 0.92, tam * 0.92), fill=(5, 20, 30, 150))
    base.alpha_composite(fundo.filter(ImageFilter.GaussianBlur(tam * 0.06)))
    base.alpha_composite(brilho)
    base.alpha_composite(brilho)
    base.alpha_composite(img)
    # anel de base (projetor do holograma)
    d2 = ImageDraw.Draw(base)
    d2.ellipse((tam * 0.2, tam * 0.86, tam * 0.8, tam * 0.97), outline=cor + (200,), width=3)
    # linhas de varredura e cintilação
    a = np.asarray(base).copy()
    a[::4, :, 3] = (a[::4, :, 3] * 0.45).astype(np.uint8)
    a[:, :, 3] = (a[:, :, 3] * (0.85 + 0.15 * math.sin(t * 40))).astype(np.uint8)
    return Image.fromarray(a)


# ---------------------------------------------------------------- elementos gráficos
def texto_contorno(d, xy, txt, f, cor, contorno=10, anchor='la'):
    d.text(xy, txt, font=f, fill=cor, stroke_width=contorno, stroke_fill=PRETO, anchor=anchor)


def painel(txt, sub=None, cor=AMARELO, larg=None):
    """Etiqueta estilo 'chip' com leve inclinação 3D."""
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    lw = int(d0.textlength(txt, font=F_MED)) + 70
    if sub:
        lw = max(lw, int(d0.textlength(sub, font=F_PEQ)) + 70)
    larg = larg or lw
    alt = 110 + (60 if sub else 0)
    img = Image.new('RGBA', (larg + 40, alt + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((26, 30, larg + 26, alt + 30), radius=22, fill=(0, 0, 0, 120))  # sombra
    d.rounded_rectangle((14, 14, larg + 14, alt + 14), radius=22, fill=cor + (255,))
    d.text((14 + larg / 2, 14 + 55), txt, font=F_MED, fill=PRETO, anchor='mm')
    if sub:
        d.rounded_rectangle((34, 14 + 98, larg - 6, alt + 4), radius=14, fill=PRETO + (255,))
        d.text((14 + larg / 2, 14 + 135), sub, font=F_PEQ, fill=BRANCO, anchor='mm')
    return img


def inclinar(img, ang):
    """Perspectiva simples (giro no eixo Y) para dar sensação 3D."""
    w, h = img.size
    k = math.sin(ang) * 0.18
    dx = w * abs(k)
    if k >= 0:
        quad = (0, -h * k, 0, h * (1 + k), w, h, w, 0)
    else:
        quad = (0, 0, 0, h, w, h * (1 - k), w, h * k)
    return img.transform((w, h), Image.QUAD, quad, Image.BICUBIC)


def colar(fr, el, cx, cy, escala=1.0, alpha=1.0):
    if escala <= 0.01 or alpha <= 0.01:
        return
    if escala != 1.0:
        el = el.resize((max(1, int(el.width * escala)), max(1, int(el.height * escala))), Image.BICUBIC)
    if alpha < 1:
        a = np.asarray(el).copy()
        a[:, :, 3] = (a[:, :, 3] * alpha).astype(np.uint8)
        el = Image.fromarray(a)
    fr.alpha_composite(el, (int(cx - el.width / 2), int(cy - el.height / 2)))


class Elemento:
    """Gráfico com tempo de entrada/saída e animação de entrada (pulo) e saída (encolhe)."""

    def __init__(self, ini, fim, desenhar):
        self.ini, self.fim, self.desenhar = ini, fim, desenhar

    def aplicar(self, fr, t):
        if not (self.ini <= t <= self.fim):
            return
        ent = ease_back((t - self.ini) / 0.28)
        sai = 1 - ease_out((t - (self.fim - 0.18)) / 0.18) if t > self.fim - 0.18 else 1
        self.desenhar(fr, t - self.ini, ent * sai, sai)


# ---------------------------------------------------------------- legendas palavra a palavra
def grupos_legenda(palavras, max_pal=3):
    gs, atual = [], []
    for p in palavras:
        atual.append(p)
        fim_frase = p['w'][-1:] in ',.?!'
        if len(atual) >= max_pal or fim_frase:
            gs.append(atual)
            atual = []
    if atual:
        gs.append(atual)
    return gs


def desenhar_legenda(fr, grupo, t, y=1330):
    d = ImageDraw.Draw(fr)
    pals = [p['w'].strip(',.').upper() for p in grupo]
    larg = [d.textlength(p, font=F_LEG) for p in pals]
    esp = 26
    total = sum(larg) + esp * (len(pals) - 1)
    linhas = [list(range(len(pals)))]
    if total > W - 120 and len(pals) > 1:
        corte = len(pals) // 2 + len(pals) % 2
        linhas = [list(range(corte)), list(range(corte, len(pals)))]
    for li, idxs in enumerate(linhas):
        tl = sum(larg[i] for i in idxs) + esp * (len(idxs) - 1)
        x = (W - tl) / 2
        yy = y + li * 102
        for i in idxs:
            p = grupo[i]
            ativa = p['s'] <= t < max(p['e'], p['s'] + 0.15)
            cor = AMARELO if ativa else BRANCO
            if ativa:
                pop = 1 + 0.12 * (1 - ease_out((t - p['s']) / 0.12))
                fsz = int(F_LEG.size * pop)
                f = ImageFont.truetype(F_LEG.path, fsz)
                d.text((x + larg[i] / 2, yy + 46), pals[i], font=f, fill=cor, stroke_width=11,
                       stroke_fill=PRETO, anchor='mm')
            else:
                d.text((x + larg[i] / 2, yy + 46), pals[i], font=F_LEG, fill=cor, stroke_width=11,
                       stroke_fill=PRETO, anchor='mm')
            x += larg[i] + esp


# ---------------------------------------------------------------- montagem
def main():
    trab = sys.argv[1]
    preview = '--preview' in sys.argv
    plano = json.load(open(os.path.join(RAIZ, 'marketing/videos/planos/institucional.json'), encoding='utf-8'))
    cfg = json.load(open(os.path.join(BASE, 'config.json'), encoding='utf-8'))
    palavras = json.load(open(os.path.join(trab, 'words.json'), encoding='utf-8'))

    # linha do tempo
    segs, t = [], 0.0
    for k, s in enumerate(plano['segmentos']):
        n = len([f for f in os.listdir(os.path.join(trab, 'frames', s['id'])) if f.endswith('.png')])
        ws = [dict(w=p['w'], s=p['s'] - s['a'] + t, e=min(p['e'], s['b']) - s['a'] + t)
              for p in palavras[s['src'][1]] if s['a'] - 0.05 <= p['s'] < s['b'] - 0.05]
        segs.append(dict(s, k=k, ini=t, n=n, fim=t + n / FPS, palavras=ws))
        t += n / FPS
    dur_fala = t
    dur_cartao = 3.2
    total = dur_fala + dur_cartao
    T = {s['id']: s for s in segs}

    # gráficos sincronizados com a fala
    els = []
    logo = Image.open(os.path.join(BASE, 'marca', 'logo.png')).convert('RGBA')
    logo_peq = logo.resize((150, 150), Image.LANCZOS)

    def add(ini, fim, fn):
        els.append(Elemento(ini, fim, fn))

    # s01: gancho "O MAIOR DESMANCHE DO NOROESTE MINEIRO" (título 3D extrudado) + troféu-estrela holograma
    def titulo_gancho(fr, dt, a, sai):
        img = Image.new('RGBA', (1000, 360), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        ft = fonte('InterDisplay-BlackItalic.otf', 80)
        for prof in range(14, 0, -2):  # extrusão 3D
            d.text((500, 110 + prof), 'O MAIOR DESMANCHE', font=ft, fill=(120, 95, 0, 255), anchor='mm')
        d.text((500, 110), 'O MAIOR DESMANCHE', font=ft, fill=AMARELO, anchor='mm', stroke_width=6,
               stroke_fill=PRETO)
        d.rounded_rectangle((90, 200, 910, 300), radius=24, fill=PRETO + (235,))
        d.text((500, 250), 'DO NOROESTE MINEIRO', font=F_MED, fill=BRANCO, anchor='mm')
        img = inclinar(img, math.sin(dt * 2.2) * 0.6)
        colar(fr, img, W / 2, 330, (0.6 + 0.4 * a) * 0.98, sai)
        colar(fr, holograma('estrela', dt, 260, AMARELO), 870, 620, a, sai)
    add(T['s01']['ini'] + 0.1, T['s01']['fim'], titulo_gancho)

    # s03: plaquinha com nome
    def nome(fr, dt, a, sai):
        el = painel('CLAUDELIR', 'Proprietário · Varejão Peças Usadas')
        x = -500 + (W / 2 + 500) * ease_out(dt / 0.35)
        colar(fr, el, x, 1120, 1.0, sai)
    add(T['s03']['ini'] + 0.25, T['s03']['fim'], nome)

    # s04: contador "5 ANOS NO MERCADO"
    def anos(fr, dt, a, sai):
        n = min(5, 1 + int(dt / 0.12))
        img = Image.new('RGBA', (460, 520), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for prof in range(16, 0, -2):
            d.text((230, 200 + prof), str(n), font=F_NUM, fill=(120, 95, 0, 255), anchor='mm')
        d.text((230, 200), str(n), font=F_NUM, fill=AMARELO, anchor='mm', stroke_width=8, stroke_fill=PRETO)
        d.rounded_rectangle((20, 370, 440, 470), radius=22, fill=PRETO + (235,))
        d.text((230, 420), 'ANOS NO MERCADO', font=fonte('InterDisplay-Black.otf', 46), fill=BRANCO, anchor='mm')
        img = inclinar(img, -0.5 + math.sin(dt * 2) * 0.3)
        colar(fr, img, 800, 860, a, sai)
    add(T['s04']['ini'] + 0.9, T['s04']['fim'] + 0.3, anos)

    # s05: "O MELHOR PRO CLIENTE" + estrela
    def melhor(fr, dt, a, sai):
        colar(fr, holograma('estrela', dt, 360), 820, 780, a, sai)
        colar(fr, inclinar(painel('O MELHOR', 'pro cliente'), -0.4), 820, 1010, a, sai)
    add(T['s05']['ini'] + 0.4, T['s05']['fim'], melhor)

    # s06-s07: peças automotivas / usadas: motor holograma + chips
    def pecas(fr, dt, a, sai):
        colar(fr, holograma('motor', dt, 420), 800, 760, a, sai)
        for i, txt in enumerate(('MOTORES', 'CÂMBIOS', 'LATARIAS')):
            ai = ease_back((dt - 0.35 - i * 0.3) / 0.25)
            colar(fr, inclinar(painel(txt, cor=AMARELO if i != 1 else BRANCO), -0.35), 800, 980 + i * 120,
                  0.62 * ai, sai)
    add(T['s06']['ini'] + 0.3, T['s07']['fim'], pecas)

    # s08-s10: checklist
    itens = [('QUALIDADE', 's08'), ('EFICIÊNCIA', 's09'), ('PREÇO JUSTO', 's10')]

    def checklist(fr, dt, a, sai):
        t0 = T['s08']['ini']
        for i, (txt, sid) in enumerate(itens):
            ti = T[sid]['ini'] + 0.15 - t0
            if dt < ti:
                continue
            ai = ease_back((dt - ti) / 0.25)
            el = painel('✓ ' + txt if False else txt, cor=AMARELO)
            d = ImageDraw.Draw(el)
            colar(fr, inclinar(el, -0.3), 790, 720 + i * 150, 0.8 * ai, sai)
            # selo de "check"
            c = Image.new('RGBA', (110, 110), (0, 0, 0, 0))
            dc = ImageDraw.Draw(c)
            dc.ellipse((5, 5, 105, 105), fill=(40, 190, 90, 255), outline=BRANCO, width=6)
            dc.line([(30, 58), (48, 76), (82, 36)], fill=BRANCO, width=12)
            colar(fr, c, 560, 720 + i * 150, 0.75 * ai, sai)
    add(T['s08']['ini'] + 0.1, T['s10']['fim'] + 0.2, checklist)

    # s11-s14: confiança / qualidade / eficiência / peça certa (plano aberto do galpão)
    for sid, txt, sub in (('s11', 'CONFIANÇA', None), ('s12', 'QUALIDADE', None), ('s13', 'EFICIÊNCIA', None),
                          ('s14', 'A PEÇA CERTA', 'pro seu carro')):
        def f(fr, dt, a, sai, txt=txt, sub=sub, sid=sid):
            colar(fr, inclinar(painel(txt, sub), math.sin(dt * 2.5) * 0.5), W / 2, 420, 1.15 * a, sai)
            if sid == 's14':
                colar(fr, holograma('engrenagem', dt, 300), W / 2, 700, a, sai)
        ini = T[sid]['ini'] + (1.6 if sid == 's11' else 0.05)
        add(ini, T[sid]['fim'], f)

    # s15-s18: credenciada Detran (escudo holograma)
    def detran(fr, dt, a, sai):
        colar(fr, holograma('escudo', dt, 380), 240, 470, a, sai)
        colar(fr, inclinar(painel('CREDENCIADA', 'no DETRAN'), 0.4 + math.sin(dt * 2) * 0.2), 240, 700, 0.8 * a, sai)
    add(T['s16']['ini'], T['s18']['fim'], detran)

    # s19: nota fiscal (documento holograma + carimbo)
    def nota(fr, dt, a, sai):
        colar(fr, holograma('documento', dt, 360), 240, 470, a, sai)
        colar(fr, inclinar(painel('NOTA FISCAL', 'dos motores'), 0.4), 240, 700, 0.8 * a, sai)
    add(T['s19']['ini'] + 0.1, T['s19']['fim'], nota)

    # s20: transparência
    def transp(fr, dt, a, sai):
        colar(fr, inclinar(painel('TRANSPARÊNCIA'), 0.4 + math.sin(dt * 2) * 0.2), 260, 560, 0.75 * a, sai)
    add(T['s20']['ini'] + 1.5, T['s20']['fim'], transp)

    # s21: carimbo PEÇAS LEGALIZADAS
    def legal(fr, dt, a, sai):
        img = Image.new('RGBA', (760, 300), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((10, 10, 750, 290), radius=30, fill=(255, 255, 255, 225), outline=(30, 160, 75, 255),
                            width=14)
        d.text((380, 105), 'PEÇAS', font=F_TIT, fill=(30, 160, 75, 255), anchor='mm')
        d.text((380, 210), 'LEGALIZADAS', font=F_TIT, fill=(30, 160, 75, 255), anchor='mm')
        img = img.rotate(-8, expand=True, resample=Image.BICUBIC)
        esc = 1.8 - 0.8 * ease_out(dt / 0.18)  # "carimbada"
        colar(fr, img, W / 2, 620, esc, sai)
    add(T['s21']['ini'] + 0.3, T['s21']['fim'] + 0.1, legal)

    # s22-s23: CTA
    def cta1(fr, dt, a, sai):
        img = Image.new('RGBA', (1000, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fc = fonte('InterDisplay-BlackItalic.otf', 88)
        for prof in range(12, 0, -2):
            d.text((500, 100 + prof), 'QUER ECONOMIZAR?', font=fc, fill=(120, 95, 0, 255), anchor='mm')
        d.text((500, 100), 'QUER ECONOMIZAR?', font=fc, fill=AMARELO, anchor='mm', stroke_width=6,
               stroke_fill=PRETO)
        colar(fr, img, W / 2, 400, a, sai)
    add(T['s22']['ini'], T['s22']['fim'], cta1)

    def cta2(fr, dt, a, sai):
        img = Image.new('RGBA', (1000, 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fc = fonte('InterDisplay-BlackItalic.otf', 88)
        for prof in range(12, 0, -2):
            d.text((500, 100 + prof), 'VEM PARA O VAREJÃO!', font=fc, fill=(120, 95, 0, 255), anchor='mm')
        d.text((500, 100), 'VEM PARA O VAREJÃO!', font=fc, fill=AMARELO, anchor='mm', stroke_width=6,
               stroke_fill=PRETO)
        colar(fr, img, W / 2, 400, a, 1)
    add(T['s23']['ini'], dur_fala, cta2)

    # transições (flash branco) nas trocas de cenário
    trocas = [s['ini'] for s in segs[1:] if s['src'] != segs[s['k'] - 1]['src']]

    # ---- quadros
    saida_dir = os.path.join(trab, 'render_prev' if preview else 'render')
    os.makedirs(saida_dir, exist_ok=True)
    escala_out = 0.5 if preview else 1.0
    passo = 2 if preview else 1
    nq = int(total * FPS)
    cartao_cache = {}
    for q in range(0, nq, passo):
        t = q / FPS
        if t < dur_fala:
            s = next(x for x in segs if x['ini'] <= t < x['fim'] + 1e-6)
            i = min(int((t - s['ini']) * FPS), s['n'] - 1)
            up = os.path.join(trab, 'all_up', f"{s['id']}_{i:05d}.png")
            src_png = up if os.path.exists(up) else os.path.join(trab, 'frames', s['id'], f'{i:05d}.png')
            base = Image.open(src_png).convert('RGB')
            fr = enquadrar(base, s['src'], s['k'], (t - s['ini']) / max(s['fim'] - s['ini'], 0.1)).convert('RGBA')
            # leve tratamento de cor (contraste/saturação)
            for e in els:
                e.aplicar(fr, t)
            # legenda
            for g in grupos_legenda(s['palavras']):
                if g[0]['s'] - 0.02 <= t < (g[-1]['e'] if g is not s['palavras'] else s['fim']) + 0.05:
                    desenhar_legenda(fr, g, t)
                    break
            # logo fixo no canto
            if t >= T['s01']['fim']:  # no gancho o título já é a marca
                fr.alpha_composite(logo_peq, (40, 150))
            # flash nas trocas
            for tt in trocas:
                if 0 <= t - tt < 0.12:
                    fl = Image.new('RGBA', (W, H), (255, 255, 255, int(220 * (1 - (t - tt) / 0.12))))
                    fr.alpha_composite(fl)
        else:
            dt = t - dur_fala
            fr = cartao_final(cfg, logo, dt)
        fr = fr.convert('RGB')
        if escala_out != 1:
            fr = fr.resize((int(W * escala_out), int(H * escala_out)), Image.BILINEAR)
        fr.save(os.path.join(saida_dir, f'{q // passo:05d}.jpg'), quality=93)
        if q % 150 == 0:
            print(f'quadro {q}/{nq}', flush=True)

    # ---- áudio
    audio = montar_audio(trab, segs, dur_fala, total, trocas)
    nome_saida = 'preview.mp4' if preview else 'saida.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS / passo), '-i',
                    os.path.join(saida_dir, '%05d.jpg'), '-i', audio, '-vf', 'eq=contrast=1.06:saturation=1.18:gamma=0.98', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-preset', 'veryfast' if preview else 'slow', '-crf', '23' if preview else '17',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
                    os.path.join(trab, nome_saida)], check=True)
    print(os.path.join(trab, nome_saida))


def cartao_final(cfg, logo, dt):
    fr = Image.new('RGBA', (W, H), (34, 34, 36, 255))
    d = ImageDraw.Draw(fr)
    for k, x in enumerate(range(0, W, 60)):
        for j in range(2):
            c = AMARELO if (k + j) % 2 == 0 else PRETO
            d.rectangle((x, j * 60, x + 60, (j + 1) * 60), fill=c)
            d.rectangle((x, H - 120 + j * 60, x + 60, H - 120 + (j + 1) * 60), fill=c)
    e = ease_back(dt / 0.4)
    tam = max(1, int(560 * e))
    fr.alpha_composite(logo.resize((tam, tam), Image.LANCZOS), ((W - tam) // 2, 260 + (560 - tam) // 2))
    linhas = [(950, 'VEM PARA O VAREJÃO!', F_TIT, AMARELO), (1100, 'WhatsApp ' + cfg['whatsapp'], F_MED, BRANCO),
              (1200, cfg['endereco'], F_PEQ, (210, 210, 210)), (1270, cfg['especialidades'].upper(), F_PEQ, AMARELO),
              (1360, '📦 ' * 0 + 'ENVIAMOS PARA TODO O BRASIL', fonte('InterDisplay-Black.otf', 52), BRANCO),
              (1460, 'Siga @' + cfg['instagram'], F_PEQ, (210, 210, 210))]
    for i, (y, txt, f, cor) in enumerate(linhas):
        a = ease_out((dt - 0.25 - i * 0.12) / 0.25)
        if a <= 0:
            continue
        d.text((W / 2, y + 40 * (1 - a)), txt, font=f, fill=cor + (int(255 * a),), anchor='mm')
    return fr


def montar_audio(trab, segs, dur_fala, total, trocas):
    """Voz tratada (limpeza de ruído, equalização, compressão) + trilha com ducking + efeitos."""
    tmp = os.path.join(trab, 'audio')
    os.makedirs(tmp, exist_ok=True)
    partes = []
    for s in segs:
        p = os.path.join(tmp, f"{s['id']}.wav")
        dur = s['n'] / FPS
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s['a']), '-t', f'{dur:.4f}', '-i',
                        os.path.join(RAIZ, f"marketing/videos/fontes/pai/{s['src']}.mov"), '-vn', '-ac', '1',
                        '-ar', '48000', '-af', 'afade=t=in:d=0.015,areverse,afade=t=in:d=0.025,areverse,'
                        f'apad,atrim=0:{dur:.4f}', p], check=True)
        # iguala o volume de cada trecho (alguns foram gravados mais baixos)
        r = subprocess.run(['ffmpeg', '-i', p, '-af', 'highpass=f=90,volumedetect', '-f', 'null', '-'],
                           capture_output=True, text=True).stderr
        media = float(r.split('mean_volume:')[1].split('dB')[0])
        pico = float(r.split('max_volume:')[1].split('dB')[0])
        ganho = min(-27.0 - media, -1.0 - pico, 18.0)
        p2 = p.replace('.wav', '_n.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-af', f'volume={ganho:.2f}dB', p2], check=True)
        partes.append(p2)
    lista = os.path.join(tmp, 'lista.txt')
    open(lista, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    voz_crua = os.path.join(tmp, 'voz_crua.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, voz_crua], check=True)
    voz = os.path.join(tmp, 'voz.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', voz_crua, '-af',
                    'highpass=f=90,lowpass=f=11000,afftdn=nf=-28:nt=w:om=o,'
                    'equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.5:g=3,'
                    'acompressor=threshold=-22dB:ratio=3.5:attack=8:release=120:makeup=4,'
                    'alimiter=limit=0.92,apad', '-t', f'{total:.3f}', voz], check=True)
    musica = os.path.join(tmp, 'musica.wav')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'musica.py'), musica, f'{total:.2f}'], check=True)
    sfx_dir = os.path.join(tmp, 'sfx')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'sfx.py'), sfx_dir], check=True,
                   stdout=subprocess.DEVNULL)
    T = {s['id']: s['ini'] for s in segs}
    eventos = [('impacto', 0.0, 0.5), ('whoosh', T['s01'] + 0.05, 0.4)] + \
        [('whoosh', t - 0.15, 0.45) for t in trocas] + \
        [('pop', T['s03'] + 0.25, 0.3), ('ding', T['s04'] + 0.9, 0.3), ('pop', T['s05'] + 0.4, 0.25),
         ('whoosh', T['s06'] + 0.3, 0.35), ('pop', T['s08'] + 0.15, 0.3), ('pop', T['s09'] + 0.15, 0.3),
         ('pop', T['s10'] + 0.15, 0.3), ('ding', T['s16'], 0.3), ('pop', T['s19'] + 0.1, 0.3),
         ('impacto', T['s21'] + 0.3, 0.5), ('alerta', T['s22'], 0.15), ('ding', T['s23'], 0.4),
         ('whoosh', dur_fala - 0.1, 0.45), ('impacto', dur_fala + 0.05, 0.45)]
    entradas = ['-i', voz, '-i', musica]
    filtros = ['[1:a]volume=0.18[mus]', '[0:a]asplit=2[v1][vsc]',
               '[mus][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[musd]']
    rot = ['[v1]', '[musd]']
    for j, (som, tt, vol) in enumerate(eventos):
        entradas += ['-i', os.path.join(sfx_dir, som + '.wav')]
        ms = max(0, int(tt * 1000))
        filtros.append(f'[{j + 2}:a]volume={vol},adelay={ms}|{ms},aformat=channel_layouts=stereo[e{j}]')
        rot.append(f'[e{j}]')
    filtros.append(f"{''.join(rot)}amix=inputs={len(rot)}:normalize=0:duration=first,"
                   f"loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    final = os.path.join(tmp, 'final.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', ';'.join(filtros),
                    '-map', '[out]', '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', final], check=True)
    return final


if __name__ == '__main__':
    main()
