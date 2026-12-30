#!/usr/bin/env python3
"""Vídeo institucional do Varejão, versão 3 (gravação 4K, estilo da referência ref-onetoeditor).

Recursos (decididos momento a momento, ver EVENTOS):
- 'atras'  : palavra gigante empilhada (contorno / preenchida / contorno) ATRÁS do Claudenir (recorte MODNet).
- 'frente' : imagem inteira desfoca e escurece; palavra gigante NA FRENTE.
- 'objeto' : puxada de foco + objeto 3D realista girando com halo amarelo e rótulo com seta.
- legenda pequena em CAIXA ALTA com pontinho amarelo, surgindo do desfoque, sempre abaixo do rosto.
- punch-in por frase, câmera na mão sutil, transições (zoom blur + light leak / whip), granulação de filme.
- cartão final com a logo SOBRE FUNDO AMARELO.

Uso: render_institucional_v3.py <plano.json> <pasta_trabalho> <rnnoise.rnnn> [--quadros=1.2,3.4] [--so-video]
(a pasta de trabalho precisa ter quadros/ e mascaras/ do preparar_clipes.py e words.json)
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_institucional import AMARELO, BASE, BRANCO, PRETO, ease_back, ease_out, fonte, inclinar  # noqa: E402

W, H, FPS = 1080, 1920, 30
PW, PH = 1620, 2880
OBJ = os.path.join(BASE, 'videos', 'objetos')
F_ANTON = os.path.join(BASE, 'fontes', 'Anton-Regular.ttf')
F_BLACK = os.path.join(BASE, 'fontes', 'InterDisplay-Black.otf')
F_BOLD = os.path.join(BASE, 'fontes', 'Inter-ExtraBold.otf')

# enquadramento: zoom inicial e final do trecho, e altura onde fica o topo da cabeça (fração da altura)
ENQ = {
    'IMG_3815': dict(z=(1.18, 1.26), topo=0.24),
    'IMG_3812': dict(z=(1.22, 1.38), topo=0.20),
    'IMG_3817': dict(z=(1.22, 1.30), topo=0.22),
    'IMG_3824': dict(z=(1.12, 1.20), topo=0.27),
    'IMG_3826': dict(z=(1.22, 1.32), topo=0.22),
}

# eventos por clipe, em segundos do arquivo original
EVENTOS = {
    'IMG_3815': [
        dict(tipo='atras', ini=0.15, fim=3.55, txt='DESMANCHE', topo='O MAIOR', pal={'maior', 'desmanche', 'o'},
             som='boom'),
    ],
    'IMG_3812': [
        dict(tipo='placa', ini=1.75, fim=5.6, txt='CLAUDENIR', sub='PROPRIETÁRIO', som='pop'),
        dict(tipo='frente', ini=6.95, fim=8.05, txt='5 ANOS', topo='HÁ MAIS DE', rodape='NO MERCADO', som='tique'),
    ],
    'IMG_3817': [
        dict(tipo='objeto', ini=2.12, fim=4.5, objs=['motor', 'cambio'], rotulo='PEÇAS AUTOMOTIVAS USADAS',
             som='brilho'),
        dict(tipo='atras', ini=4.9, fim=5.8, txt='QUALIDADE', pal={'qualidade', 'com'}, som='whoosh'),
        dict(tipo='atras', ini=5.8, fim=6.48, txt='EFICIÊNCIA', pal={'eficiência', 'e'}, som='swoosh_reverso',
             lado=-1),
        dict(tipo='frente', ini=6.48, fim=7.45, txt='PREÇO JUSTO', som='caixa'),
    ],
    'IMG_3824': [
        dict(tipo='objeto', ini=1.95, fim=3.85, objs=['escudo'], rotulo='CREDENCIADA NO DETRAN', som='carimbo'),
        dict(tipo='atras', ini=3.88, fim=6.1, txt='NOTA FISCAL', topo='COM', rodape='NOS MOTORES',
             pal={'notas', 'fiscais', 'nos', 'motores'}, som='obturador'),
        dict(tipo='frente', ini=7.85, fim=9.45, txt='LEGALIZADAS', topo='PEÇAS', som='carimbo', carimbo=True),
    ],
    'IMG_3826': [
        dict(tipo='atras', ini=1.45, fim=3.05, txt='ECONOMIZAR?', topo='QUER', pal={'quer', 'economizar'},
             som='whoosh'),
        dict(tipo='frente', ini=3.62, fim=5.05, txt='VAREJÃO', topo='VENHA PARA O', rodape='PEÇAS USADAS',
             som='boom'),
    ],
}
TROCA_TEXTO = {'MINAS': 'DE MINAS', 'USADA': 'USADAS'}
DESTAQUE = {'VAREJÃO', 'PEÇAS', 'USADAS', 'USADA', 'MAIOR', 'NOROESTE', 'MINAS', 'TRANSPARÊNCIAS', 'DETRAN',
            'ECONOMIZAR', 'MERCADO'}
CARTAO = 3.6
ULTIMO = 'IMG_3826'
CARTAO_LINHAS = ['O MAIOR DESMANCHE', 'DO NOROESTE MINEIRO']
SAIDA = 'institucional-hd.mp4'
CARTAO_RODAPE = 'ENVIAMOS PARA TODO O BRASIL'


def aplicar_plano(plano):
    """Permite que outro vídeo use este renderizador: o plano pode trazer enq, eventos, destaque,
    troca_texto, cartao_linhas e saida; o que não vier mantém os valores do institucional."""
    global ENQ, EVENTOS, TROCA_TEXTO, DESTAQUE, CARTAO_LINHAS, CARTAO_RODAPE, SAIDA
    if 'enq' in plano:
        ENQ = plano['enq']
    if 'eventos' in plano:
        EVENTOS = {k: [dict(e, pal=set(e.get('pal', []))) for e in v] for k, v in plano['eventos'].items()}
    if 'destaque' in plano:
        DESTAQUE = set(plano['destaque'])
    if 'troca_texto' in plano:
        TROCA_TEXTO = plano['troca_texto']
    CARTAO_LINHAS = plano.get('cartao_linhas', CARTAO_LINHAS)
    CARTAO_RODAPE = plano.get('cartao_rodape', CARTAO_RODAPE)
    SAIDA = plano.get('saida', SAIDA)
    global ULTIMO
    ULTIMO = plano['clipes'][-1]['id'] if plano.get('clipes') else ULTIMO


# ---------------------------------------------------------------- utilidades
def F(path, tam):
    return ImageFont.truetype(path, int(tam))


def colar(fr, el, cx, cy, escala=1.0, alpha=1.0):
    if el is None or escala <= 0.01 or alpha <= 0.01:
        return
    if abs(escala - 1) > 1e-3:
        el = el.resize((max(1, int(el.width * escala)), max(1, int(el.height * escala))), Image.BICUBIC)
    if alpha < 0.999:
        a = el.getchannel('A').point(lambda v: int(v * alpha))
        el = el.copy()
        el.putalpha(a)
    fr.alpha_composite(el, (int(cx - el.width / 2), int(cy - el.height / 2)), ) if (
        0 <= int(cx - el.width / 2) and 0 <= int(cy - el.height / 2) and
        int(cx - el.width / 2) + el.width <= fr.width and int(cy - el.height / 2) + el.height <= fr.height) else \
        colar_cortado(fr, el, int(cx - el.width / 2), int(cy - el.height / 2))


def colar_cortado(fr, el, x, y):
    camada = Image.new('RGBA', fr.size, (0, 0, 0, 0))
    camada.paste(el, (x, y))
    fr.alpha_composite(camada)


def desfocar(img, r):
    """Desfoque rápido (reduz, desfoca, amplia)."""
    if r < 0.5:
        return img
    k = 4 if r > 8 else 2
    p = img.resize((img.width // k, img.height // k), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r / k))
    return p.resize(img.size, Image.BILINEAR)


def escurecer(img, f):
    return Image.eval(img, lambda v: int(v * f)) if f < 0.999 else img


# ---------------------------------------------------------------- elementos gráficos
_cache = {}


VERMELHO = (225, 28, 28)


def palavra_empilhada(txt, larg=1040, cor=None):
    """Bloco com 3 linhas: contorno / preenchida (amarela, ou vermelha com contorno branco) / contorno, Anton gigante."""
    if ('emp', txt, cor) in _cache:
        return _cache[('emp', txt, cor)]
    tam = 420
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    while d0.textlength(txt, font=F(F_ANTON, tam)) > larg and tam > 120:
        tam -= 8
    f = F(F_ANTON, tam)
    tw = int(d0.textlength(txt, font=f)) + 60
    passo = int(tam * 1.02)
    linhas = []
    for k in range(3):
        img = Image.new('RGBA', (tw, int(tam * 1.35)), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if k == 1:
            sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).text((tw / 2 + 8, img.height / 2 + 14), txt, font=f, fill=(0, 0, 0, 150), anchor='mm')
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
            if cor == 'vermelho':
                d.text((tw / 2, img.height / 2), txt, font=f, fill=VERMELHO + (255,), anchor='mm',
                       stroke_width=max(6, tam // 40), stroke_fill=BRANCO + (255,))
            else:
                d.text((tw / 2, img.height / 2), txt, font=f, fill=AMARELO + (255,), anchor='mm')
        else:
            d.text((tw / 2, img.height / 2), txt, font=f, fill=(0, 0, 0, 0), anchor='mm',
                   stroke_width=max(4, tam // 70), stroke_fill=(255, 255, 255, 215))
        linhas.append(img)
    _cache[('emp', txt, cor)] = (linhas, passo, tam)
    return _cache[('emp', txt, cor)]


def texto_simples(txt, path, tam, cor, contorno=0, sombra=True):
    key = ('ts', txt, path, tam, cor, contorno)
    if key in _cache:
        return _cache[key]
    f = F(path, tam)
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    tw = int(d0.textlength(txt, font=f)) + 40 + contorno * 2
    th = int(tam * 1.5) + contorno * 2
    img = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    if sombra:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((tw / 2 + 3, th / 2 + 5), txt, font=f, fill=(0, 0, 0, 200), anchor='mm',
                                stroke_width=contorno, stroke_fill=(0, 0, 0, 200))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(4, tam // 10))))
    ImageDraw.Draw(img).text((tw / 2, th / 2), txt, font=f, fill=cor + (255,), anchor='mm',
                             stroke_width=contorno, stroke_fill=PRETO + (255,))
    _cache[key] = img
    return img


def legenda_img(txt, destaque):
    key = ('leg', txt, destaque)
    if key in _cache:
        return _cache[key]
    f = F(F_BLACK, 64)
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    tw = int(d0.textlength(txt, font=f))
    img = Image.new('RGBA', (tw + 120, 130), (0, 0, 0, 0))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.text((70 + 3, 65 + 4), txt, font=f, fill=(0, 0, 0, 230), anchor='lm')
    ds.ellipse((22, 53, 46, 77), fill=(0, 0, 0, 200))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(img)
    d.ellipse((20, 51, 44, 75), fill=AMARELO + (255,))
    d.text((70, 65), txt, font=f, fill=(AMARELO if destaque else BRANCO) + (255,), anchor='lm',
           stroke_width=2, stroke_fill=(20, 20, 20, 255))
    _cache[key] = img
    return img


def placa(txt, sub):
    key = ('placa', txt, sub)
    if key in _cache:
        return _cache[key]
    f1, f2 = F(F_ANTON, 96), F(F_BLACK, 40)
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    w1 = int(d0.textlength(txt, font=f1)) + 70
    w2 = int(d0.textlength(sub, font=f2)) + 50
    img = Image.new('RGBA', (max(w1, w2) + 60, 260), (0, 0, 0, 0))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((30, 40, 30 + w1, 170), fill=(0, 0, 0, 160))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.rectangle((20, 26, 20 + w1, 156), fill=AMARELO + (255,))
    d.text((20 + w1 / 2, 92), txt, font=f1, fill=PRETO + (255,), anchor='mm')
    d.rectangle((20, 156, 20 + w2, 214), fill=PRETO + (255,))
    d.text((20 + w2 / 2, 186), sub, font=f2, fill=BRANCO + (255,), anchor='mm')
    _cache[key] = img
    return img


def objeto(nome, alt):
    key = ('obj', nome, alt)
    if key not in _cache:
        im = Image.open(os.path.join(OBJ, nome + '.png')).convert('RGBA')
        im = im.resize((int(im.width * alt / im.height), alt), Image.LANCZOS)
        _cache[key] = im
    return _cache[key]


def quadro_giro(nome, alt, dt, voltas_por_s=0.45):
    """Quadro do giro 3D real (objetos/<nome>_giro/NNN.png, feito pelo objetos_3d.py) no instante dt."""
    pasta = os.path.join(OBJ, nome + '_giro')
    if not os.path.isdir(pasta):
        return None
    arqs = _cache.get(('giro_lista', nome))
    if arqs is None:
        arqs = sorted(f for f in os.listdir(pasta) if f.endswith('.png'))
        _cache[('giro_lista', nome)] = arqs
    k = int(dt * voltas_por_s * len(arqs)) % len(arqs)
    key = ('giro', nome, alt, k)
    if key not in _cache:
        im = Image.open(os.path.join(pasta, arqs[k])).convert('RGBA')
        _cache[key] = im.resize((int(im.width * alt / im.height), alt), Image.LANCZOS)
    return _cache[key]


def girar_y(img, ang):
    """Giro no eixo Y: largura pelo cosseno + perspectiva (lado mais perto fica maior)."""
    c = math.cos(ang)
    if abs(c) < 0.05:
        return None
    r = img.resize((max(2, int(img.width * abs(c))), img.height), Image.BICUBIC)
    if c < 0:
        r = r.transpose(Image.FLIP_LEFT_RIGHT)
    return inclinar(r, math.sin(ang) * 1.2)


def halo(raio, cor=AMARELO):
    key = ('halo', raio, cor)
    if key not in _cache:
        n = raio * 2
        y, x = np.mgrid[0:n, 0:n]
        d = np.sqrt((x - raio) ** 2 + (y - raio) ** 2) / raio
        a = np.clip(1 - d, 0, 1) ** 2.2
        arr = np.zeros((n, n, 4), np.uint8)
        arr[..., :3] = cor
        arr[..., 3] = (a * 210).astype(np.uint8)
        _cache[key] = Image.fromarray(arr)
    return _cache[key]


# ---------------------------------------------------------------- celular 3D (print do perfil)
CEL_LARG = 580  # largura da tela do celular em px


def tela_celular(nome):
    """Print do perfil dentro de um celular (moldura preta, cantos arredondados)."""
    key = ('cel', nome)
    if key not in _cache:
        im = Image.open(os.path.join(OBJ, nome + '.png')).convert('RGB')
        s = CEL_LARG / im.width
        tela = im.resize((CEL_LARG, int(im.height * s)), Image.LANCZOS)
        b = 18  # borda
        w, h = tela.width + 2 * b, tela.height + 2 * b
        cel = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(cel)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=74, fill=(28, 28, 32, 255))
        d.rounded_rectangle((4, 4, w - 5, h - 5), radius=70, fill=(6, 6, 8, 255))
        mk = Image.new('L', tela.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, tela.width - 1, tela.height - 1), radius=56, fill=255)
        cel.paste(tela, (b, b), mk)
        # ilha dinâmica
        d.rounded_rectangle((w / 2 - 62, b + 14, w / 2 + 62, b + 50), radius=18, fill=(0, 0, 0, 255))
        # reflexo de vidro suave
        ref = Image.new('L', (w, h), 0)
        ImageDraw.Draw(ref).polygon([(0, 0), (w * 0.55, 0), (w * 0.05, h * 0.55), (0, h * 0.55)], fill=20)
        cel.alpha_composite(Image.merge('RGBA', (*[Image.new('L', (w, h), 255)] * 3, ref)))
        _cache[key] = (cel, s, b)
    return _cache[key]


def celular_quadro(troca_dt):
    """Celular com o toque no botão Seguir e a troca para Seguindo."""
    nome = 'perfil-seguir' if troca_dt < 0 else 'perfil-seguindo'
    cel, s, b = tela_celular(nome)
    cel = cel.copy()
    d = ImageDraw.Draw(cel)
    bx, by = b + 203 * s, b + 1187 * s  # centro do botão Seguir no print
    if -0.45 <= troca_dt < 0:  # dedo chegando
        p = ease_out((troca_dt + 0.45) / 0.35)
        r = 46 - 10 * ease_out((troca_dt + 0.12) / 0.12) if troca_dt > -0.12 else 46
        oy = (1 - p) * 160
        d.ellipse((bx - r, by - r + oy, bx + r, by + r + oy), fill=(255, 255, 255, int(150 * p)),
                  outline=(255, 255, 255, int(230 * p)), width=5)
    if 0 <= troca_dt < 0.6:  # onda do toque + flash
        p = troca_dt / 0.6
        r = 36 + 150 * ease_out(p)
        d.ellipse((bx - r, by - r, bx + r, by + r), outline=(255, 255, 255, int(220 * (1 - p))), width=7)
    return cel, (bx, by)


def selo_ok(tam):
    key = ('ok', tam)
    if key not in _cache:
        im = Image.new('RGBA', (tam, tam), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((4, 4, tam - 5, tam - 5), fill=(34, 197, 94, 255), outline=(255, 255, 255, 255), width=8)
        d.line([(tam * 0.28, tam * 0.52), (tam * 0.44, tam * 0.68), (tam * 0.74, tam * 0.34)],
               fill=(255, 255, 255, 255), width=int(tam * 0.11), joint='curve')
        _cache[key] = im
    return _cache[key]


def vazamento_luz(p, forca, lado=1):
    img = Image.new('RGB', (W // 6, H // 6), (0, 0, 0))
    d = ImageDraw.Draw(img)
    x = int(((-0.3 + 1.6 * p) if lado > 0 else (1.3 - 1.6 * p)) * W / 6)
    for r, cor in ((120, (255, 110, 10)), (75, (255, 180, 40)), (40, (255, 235, 190))):
        d.ellipse((x - r, 60 - r, x + r, 60 + r), fill=cor)
        d.ellipse((x - r // 2 - 40, 230 - r, x + r // 2 - 40, 230 + r), fill=cor)
    img = img.filter(ImageFilter.GaussianBlur(30)).resize((W, H), Image.BILINEAR)
    return Image.eval(img, lambda v: int(v * forca))


def desfoque_zoom(fr, forca):
    if forca <= 0.02:
        return fr
    acc = np.asarray(fr).astype(np.float32)
    for k in (1, 2, 3, 4):
        s = 1 + 0.03 * k * forca
        cw, ch = W / s, H / s
        acc += np.asarray(fr.resize((W, H), Image.BILINEAR,
                                    box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)), np.float32)
    return Image.fromarray((acc / 5).astype(np.uint8))


def desfoque_whip(fr, desloc):
    """Desfoque de movimento horizontal (whip pan)."""
    if abs(desloc) < 2:
        return fr
    a = np.asarray(fr).astype(np.float32)
    acc = np.zeros_like(a)
    n = 7
    for k in range(n):
        acc += np.roll(a, int(desloc * k / (n - 1)), axis=1)
    return Image.fromarray((acc / n).astype(np.uint8))


_grao = None


def grao(q):
    global _grao
    if _grao is None:
        rng = np.random.default_rng(7)
        _grao = [np.asarray(Image.fromarray(rng.normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8))
                            .resize((W, H), Image.BILINEAR), np.float32) - 128 for _ in range(6)]
    return _grao[q % 6]


# ---------------------------------------------------------------- linha do tempo
def montar_linha(plano, palavras):
    clipes, t = [], 0.0
    for c in plano['clipes']:
        dur = c['fim'] - c['ini']
        n = len([f for f in os.listdir(os.path.join(TRAB, 'quadros', c['id'])) if f.endswith('.jpg')])
        n = min(n, int(round(dur * FPS)))
        ws = []
        for p in palavras[c['id']]:
            s = max(p['s'], c['ini'] + 0.02)
            if s >= c['fim'] - 0.05:
                continue
            ws.append(dict(w=p['w'], s=s - c['ini'] + t, e=min(p['e'], c['fim']) - c['ini'] + t))
        evs = [dict(e, ini=e['ini'] - c['ini'] + t,  # ini antes do corte = animação já adiantada no 1º quadro
                     fim=min(e['fim'], c['fim']) - c['ini'] + t,
                     **{k: e[k] - c['ini'] + t for k in ('troca', 'baixo_ini') if k in e})
               for e in EVENTOS.get(c['id'], [])]
        clipes.append(dict(c, t0=t, t1=t + n / FPS, n=n, palavras=ws, eventos=evs))
        t += n / FPS
    return clipes, t


def caixa_pessoa(m):
    a = np.asarray(m.resize((PW // 10, PH // 10))) > 128
    linhas = np.where(a.any(1))[0]
    if len(linhas) == 0:
        return None
    topo, base = linhas[0], linhas[-1]
    alt = base - topo
    cab = a[topo:topo + max(8, int(alt * 0.12))]
    cols = np.where(cab.any(0))[0]
    return dict(topo=topo * 10, base=base * 10, xc=(cols.mean() if len(cols) else PW / 20) * 10,
                queixo=(topo + max(12, int(alt * 0.15))) * 10)


def enquadramentos(clipes):
    """Centro x (mediana da cabeça) e topo da cabeça suavizados por clipe."""
    for c in clipes:
        pts = []
        for i in range(0, c['n'], 3):
            b = caixa_pessoa(Image.open(os.path.join(TRAB, 'mascaras', c['id'], f'{i:05d}.png')).resize((PW, PH)))
            if b:
                pts.append((i, b['xc'], b['topo']))
        if not pts or ENQ[c['id']].get('apoio'):  # cena sem pessoa (imagem de apoio do carro): enquadramento central fixo
            c['cx'] = np.full(c['n'], PW / 2)
            c['topo'] = np.full(c['n'], PH * 0.3)
            continue
        idx = np.array([p[0] for p in pts])
        xs = np.array([p[1] for p in pts])
        ys = np.array([p[2] for p in pts])
        # suavização forte (câmera calma)
        k = 9
        xs_s = np.convolve(np.pad(xs, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
        ys_s = np.convolve(np.pad(ys, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
        c['cx'] = np.interp(np.arange(c['n']), idx, xs_s)
        c['topo'] = np.interp(np.arange(c['n']), idx, ys_s)


def evento_ativo(c, t, tipos):
    return [e for e in c['eventos'] if e['tipo'] in tipos and e['ini'] <= t < e['fim']]


# ---------------------------------------------------------------- quadro
def quadro_clipe(c, q, t, cfg, logo_chip, m_prev):
    i = min(int(round((t - c['t0']) * FPS)), c['n'] - 1)
    src = Image.open(os.path.join(TRAB, 'quadros', c['id'], f'{i:05d}.jpg')).convert('RGB')
    msrc = Image.open(os.path.join(TRAB, 'mascaras', c['id'], f'{i:05d}.png'))
    enq = ENQ[c['id']]
    prog = (t - c['t0']) / max(c['t1'] - c['t0'], 0.1)
    z = enq['z'][0] + (enq['z'][1] - enq['z'][0]) * prog
    for e in c['eventos']:  # punch-in nos impactos
        if e['tipo'] in ('atras', 'frente') and e['ini'] <= t < e['fim'] + 0.3:
            z *= 1 + 0.07 * ease_out((t - e['ini']) / 0.25) * (1 - ease_out((t - e['fim']) / 0.3))
    cw, ch = PW / z, PH / z
    # câmera na mão bem leve
    jx = math.sin(t * 1.7) * 5 + math.sin(t * 3.1 + 1) * 3
    jy = math.cos(t * 1.3) * 4 + math.sin(t * 2.7) * 2
    x0 = c['cx'][i] - cw / 2 + jx
    y0 = c['topo'][i] - enq['topo'] * ch + jy
    x0 = min(max(x0, 0), PW - cw)
    y0 = min(max(y0, 0), PH - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    fr = src.resize((W, H), Image.LANCZOS, box=box)
    if c.get('desfoque'):  # take inteiro desfocado (fundo para texto)
        fr = Image.eval(fr.filter(ImageFilter.GaussianBlur(20)), lambda v: int(v * 0.72))
    if c.get('pb'):  # preto e branco triste (gancho)
        g = fr.convert('L').point(lambda v: max(0, min(255, int((v - 128) * 1.3 + 118))))
        fr = g.convert('RGB')
    m = msrc.resize((W, H), Image.BILINEAR, box=tuple(v * 576 / PW for v in box))
    m = m.point(lambda v: 0 if v < 40 else min(255, int((v - 40) * 2.2)))  # rosto sempre sólido na frente
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    if m_prev is not None:
        m = Image.blend(m_prev, m, 0.65)
    b = caixa_pessoa(m.resize((PW, PH)))
    if b:
        queixo = b['queixo'] * H / PH
        topo_cab = b['topo'] * H / PH
        xc = b['xc'] * W / PW
    else:
        queixo, topo_cab, xc = 700, 450, W / 2
    pessoa = fr

    # ------------- camada de fundo
    atras = evento_ativo(c, t, ('atras',))
    fundo = fr.convert('RGBA')
    if atras:
        e = atras[0]
        dt, rest = t - e['ini'], e['fim'] - t
        a_in = ease_out(dt / 0.3)
        a_out = ease_out(rest / 0.18)
        fundo = Image.blend(fr, escurecer(desfocar(fr, 6), 0.72), 0.85 * a_in * a_out).convert('RGBA')
        linhas, passo, tam = palavra_empilhada(e['txt'])
        lado = e.get('lado', 1)
        yc = topo_cab + (queixo - topo_cab) * 0.55  # linha preenchida na altura do rosto
        yc = min(max(yc, 330), 1250)
        for k, li in enumerate(linhas):
            dirk = lado * (1 if k != 1 else -1)
            ent = (1 - ease_out(dt / 0.42)) * 700 * dirk
            deriva = dirk * 40 * dt
            blur = 12 * (1 - ease_out(dt / 0.3))
            el = li.filter(ImageFilter.GaussianBlur(blur)) if blur > 0.5 else li
            colar(fundo, el, W / 2 + ent + deriva, yc + (k - 1) * passo - (1 - ease_out(dt / 0.42)) * 120 * lado,
                  alpha=a_out * (0.55 + 0.45 * a_in) if k != 1 else a_out)
    fundo.paste(pessoa, (0, 0), m)
    if atras:
        # topo e rodapé NA FRENTE da pessoa (atrás dela ficavam escondidos) e dentro da área segura
        if e.get('topo'):
            tp = texto_simples(e['topo'], F_BLACK, 78, BRANCO, contorno=0)
            colar(fundo, tp, W / 2, max(yc - passo * 1.55, 200), alpha=a_in * a_out)
        if e.get('rodape'):
            rp = texto_simples(e['rodape'], F_BLACK, 88, AMARELO, contorno=4)
            colar(fundo, rp, W / 2, min(max(yc + passo * 1.6, queixo + 420), 1500),
                  alpha=ease_out((dt - 0.25) / 0.25) * a_out)
    fr = fundo

    # ------------- puxada de foco / palavra na frente
    obj = evento_ativo(c, t, ('objeto',))
    frente = evento_ativo(c, t, ('frente',))
    legenda_ok = not obj and not frente
    if obj:
        e = obj[0]
        dt, rest = t - e['ini'], e['fim'] - t
        a = ease_out(dt / 0.28) * ease_out(rest / 0.22)
        fr = Image.blend(fr.convert('RGB'), escurecer(desfocar(fr.convert('RGB'), 26), 0.5), a).convert('RGBA')
        n = len(e['objs'])
        for k, nome in enumerate(e['objs']):
            dk = dt - 0.12 * k
            if dk <= 0:
                continue
            alt = 560 if n == 1 else 440
            ang = (1 - ease_out(dk / 0.7)) * math.pi * 0.95 * (1 if k == 0 else -1) + math.sin(dk * 1.8 + k) * 0.32
            g = girar_y(objeto(nome, alt), ang)
            cx = W / 2 if n == 1 else (W * 0.30 if k == 0 else W * 0.70)
            cy = 860 if n == 1 else (780 if k == 0 else 1000)
            esc = (0.6 + 0.4 * ease_back(dk / 0.45)) * (1 - 0.25 * (1 - ease_out(rest / 0.22)))
            colar(fr, halo(int(alt * 0.75)), cx, cy, escala=esc, alpha=a * 0.9)
            colar(fr, g, cx, cy + math.sin(dk * 2.2) * 10, escala=esc, alpha=ease_out(dk / 0.15) * ease_out(rest / 0.15))
        # rótulo com pontinho e linha desenhada
        rot = texto_simples(e['rotulo'], F_BLACK, 62 if len(e['rotulo']) < 20 else 54, BRANCO)
        ar = ease_out((dt - 0.35) / 0.3) * ease_out(rest / 0.15)
        if ar > 0:
            yl = 1330 if n == 1 else 1360
            d = ImageDraw.Draw(fr)
            yo = 860 + 300 if n == 1 else 1000 + 240
            ylin = yo + (yl - 60 - yo) * ease_out((dt - 0.35) / 0.3)
            d.line((W / 2, yo, W / 2, ylin), fill=AMARELO + (int(255 * ar),), width=6)
            d.ellipse((W / 2 - 13, yo - 13, W / 2 + 13, yo + 13), fill=AMARELO + (int(255 * ar),))
            colar(fr, rot.filter(ImageFilter.GaussianBlur(8 * (1 - ar))) if ar < 0.95 else rot, W / 2, yl,
                  alpha=ar)
    cel_ev = evento_ativo(c, t, ('celular',))
    if cel_ev:
        legenda_ok = False
        e = cel_ev[0]
        dt, rest = t - e['ini'], e['fim'] - t
        a = ease_out(dt / 0.3) * ease_out(rest / 0.22)
        fr = Image.blend(fr.convert('RGB'), escurecer(desfocar(fr.convert('RGB'), 24), 0.5), a).convert('RGBA')
        td = t - e['troca']
        cel, _ = celular_quadro(td)
        ang = (1 - ease_out(dt / 0.7)) * math.pi * 0.8 + math.sin(dt * 1.6) * 0.09 - 0.12
        if td >= 0:  # tranco do toque
            ang += math.sin(td * 25) * 0.05 * (1 - ease_out(td / 0.4))
        g = girar_y(cel, ang)
        esc = (0.55 + 0.45 * ease_back(dt / 0.5)) * (1 - 0.3 * (1 - ease_out(rest / 0.22)))
        cy = 985 + math.sin(dt * 2.0) * 10
        colar(fr, halo(640), W / 2, cy, escala=esc, alpha=a * 0.75)
        sombra = Image.new('RGBA', (520, 80), (0, 0, 0, 0))
        ImageDraw.Draw(sombra).ellipse((0, 0, 519, 79), fill=(0, 0, 0, 170))
        colar(fr, sombra.filter(ImageFilter.GaussianBlur(18)), W / 2, cy + cel.height * esc / 2 + 40, escala=esc,
              alpha=a)
        if g is not None:
            colar(fr, g, W / 2, cy, escala=esc, alpha=ease_out(dt / 0.15) * ease_out(rest / 0.15))
        if td >= 0.05:  # selo verde de "seguindo"
            p = ease_back((td - 0.05) / 0.35)
            colar(fr, selo_ok(170), W / 2 + 290 * esc, cy - 140 * esc, escala=max(p, 0.01),
                  alpha=ease_out(rest / 0.15))
        if e.get('topo'):
            tp = texto_simples(e['topo'], F_ANTON, 120, AMARELO, contorno=6)
            colar(fr, tp, W / 2, 300 - 40 * (1 - ease_out(dt / 0.3)), alpha=a)
        if e.get('baixo'):
            ab = ease_out((t - e['baixo_ini']) / 0.25) * ease_out(rest / 0.15)
            if ab > 0:
                bx_ = texto_simples(e['baixo'], F_BLACK, 76, BRANCO, contorno=4)
                colar(fr, bx_, W / 2, 1690 + 30 * (1 - ab), alpha=ab)
    if frente:
        e = frente[0]
        dt, rest = t - e['ini'], e['fim'] - t
        a = ease_out(dt / 0.22)
        if c['id'] == ULTIMO:  # último: não sai, vai direto para o cartão
            rest = 1
        a *= ease_out(rest / 0.16)
        fr = Image.blend(fr.convert('RGB'), escurecer(desfocar(fr.convert('RGB'), 22), 0.52), a).convert('RGBA')
        linhas, passo, tam = palavra_empilhada(e['txt'], larg=980, cor=e.get('cor'))
        li = linhas[1]
        if e.get('carimbo'):
            esc = 1.6 - 0.6 * ease_out(dt / 0.14)
            tremor = (math.sin(dt * 90) * 14 * (1 - ease_out((dt - 0.14) / 0.25))) if dt > 0.14 else 0
            colar(fr, li, W / 2 + tremor, 900, escala=esc, alpha=a)
        else:
            esc = 1.25 - 0.25 * ease_back(dt / 0.35)
            bl = 14 * (1 - ease_out(dt / 0.28))
            colar(fr, li.filter(ImageFilter.GaussianBlur(bl)) if bl > 0.5 else li, W / 2, 900, escala=esc, alpha=a)
            # linhas de contorno deslizando atrás (eco)
            for k in ((0, 2) if not (e.get('topo') or e.get('rodape')) else ()):
                colar(fr, linhas[k], W / 2 + (k - 1) * (60 + 50 * dt), 900 + (k - 1) * passo * 0.92,
                      alpha=a * 0.45)
        if e.get('topo'):
            colar(fr, texto_simples(e['topo'], F_BLACK, 76, BRANCO), W / 2, 900 - tam * 0.72,
                  alpha=ease_out((dt - 0.08) / 0.2) * a)
        if e.get('rodape'):
            colar(fr, texto_simples(e['rodape'], F_BLACK, 70, AMARELO, contorno=3), W / 2, 900 + tam * 0.75,
                  alpha=ease_out((dt - 0.2) / 0.2) * a)
        if e['som'] == 'tique':  # contador 1..5 discreto
            pass

    # ------------- objeto 3D de lado (sem desfocar nem tampar a pessoa)
    for e in evento_ativo(c, t, ('lado',)):
        dt, rest = t - e['ini'], e['fim'] - t
        a = ease_out(dt / 0.3) * ease_out(rest / 0.2)
        dirx = 1 if e.get('pos', 'dir') == 'dir' else -1
        alt = e.get('alt', 400)
        cx = W / 2 + dirx * e.get('dx', 300)
        cy = e.get('y', 760) + math.sin(dt * 2.1) * 12
        n = len(e['objs'])
        for k, nome in enumerate(e['objs']):
            dk = dt - 0.12 * k
            if dk <= 0:
                continue
            alt_k = alt if n == 1 else int(alt * 0.8)
            g = quadro_giro(nome, alt_k, dk)
            if g is None:  # sem giro renderizado: imagem parada girada por perspectiva
                ang = (1 - ease_out(dk / 0.7)) * math.pi * 0.9 * dirx + math.sin(dk * 1.7 + k) * 0.28
                g = girar_y(objeto(nome, alt_k), ang)
            ox = cx + (k - (n - 1) / 2) * alt * 0.55
            oy = cy + (k - (n - 1) / 2) * alt * 0.35
            esc = (0.5 + 0.5 * ease_back(dk / 0.45)) * (1 - 0.3 * (1 - ease_out(rest / 0.2)))
            ent = (1 - ease_out(dk / 0.4)) * 380 * dirx
            if nome == 'sirene':  # luz de viatura piscando
                pis = 0.55 + 0.45 * max(0.0, math.sin(dk * 2 * math.pi * 2.6))
                colar(fr, halo(int(alt * 0.95), cor=(255, 30, 20)), ox + ent, oy - alt * 0.1, escala=esc,
                      alpha=a * pis)
            else:
                colar(fr, halo(int(alt * 0.62)), ox + ent, oy, escala=esc, alpha=a * 0.8)
            if g is not None:
                colar(fr, g, ox + ent, oy, escala=esc, alpha=ease_out(dk / 0.15) * ease_out(rest / 0.15))
        if e.get('rotulo'):
            ar = ease_out((dt - 0.3) / 0.25) * ease_out(rest / 0.15)
            if ar > 0:
                rot = texto_simples(e['rotulo'], F_BLACK, e.get('tam_rot', 50), PRETO, contorno=0, sombra=False)
                chip = Image.new('RGBA', (rot.width + 56, rot.height + 30), (0, 0, 0, 0))
                ImageDraw.Draw(chip).rounded_rectangle((0, 0, chip.width - 1, chip.height - 1), radius=22,
                                                        fill=AMARELO + (255,))
                chip.alpha_composite(rot, (28, 15))
                rx = min(max(cx, chip.width / 2 + 30), W - chip.width / 2 - 30)
                colar(fr, chip, rx + (1 - ar) * 60 * dirx, cy + alt * 0.62, alpha=ar)

    # ------------- legenda pequena (não aparece junto com rodapé de palavra gigante: ficariam sobrepostos)
    if any(e.get('rodape') for e in evento_ativo(c, t, ('atras',))):
        legenda_ok = False
    if any(e.get('txt') for e in evento_ativo(c, t, ('plantao',))):
        legenda_ok = False
    if any(e.get('rotulo') and not e.get('com_legenda') for e in evento_ativo(c, t, ('lado',))):
        legenda_ok = False
    # 'silencio': esconde a legenda (para não tampar um objeto/placa na cena) e mostra um texto no alto
    for e in evento_ativo(c, t, ('silencio',)):
        legenda_ok = False
        if e.get('txt'):
            dt, rest = t - e['ini'], e['fim'] - t
            a = ease_out(dt / 0.2) * ease_out(rest / 0.15)
            el = texto_simples(e['txt'], F_ANTON, e.get('tam', 104), AMARELO, contorno=6)
            colar(fr, el, W / 2, 420 + 30 * (1 - ease_out(dt / 0.25)), escala=0.9 + 0.1 * ease_back(dt / 0.35), alpha=a)
    if legenda_ok:
        ativos = [p for p in c['palavras'] if p['s'] - 0.02 <= t < p['e'] + 0.12]
        if ativos:
            p = ativos[-1]
            j = c['palavras'].index(p)
            limpa = p['w'].strip(',.?!').lower()
            pal_evt = set()
            for e in evento_ativo(c, t, ('atras',)):
                pal_evt |= e.get('pal', set())
            pal_evt |= {'proprietário'} if evento_ativo(c, t, ('placa',)) else set()
            if limpa not in pal_evt and not limpa.startswith('claude'):
                grupo = [p]
                if len(limpa) <= 3 and j + 1 < len(c['palavras']):
                    prox = c['palavras'][j + 1]
                    pl_ = prox['w'].strip(',.?!').lower()
                    if pl_ not in pal_evt and not pl_.startswith('claude'):
                        grupo.append(prox)
                elif j > 0 and len(c['palavras'][j - 1]['w'].strip(',.?!')) <= 3 and \
                        c['palavras'][j - 1]['e'] + 0.12 > t - 0.3:
                    ant = c['palavras'][j - 1]
                    if ant['w'].strip(',.?!').lower() not in pal_evt and len(c['palavras'][j - 1]['w']) > 0:
                        grupo.insert(0, ant)
                ws = [g['w'].strip(',.?!').upper() for g in grupo]
                ws = [TROCA_TEXTO.get(w, w) for w in ws]
                ws = [w for w in ws if w.strip()] or ['']
                txt = ' '.join(ws)
                img = legenda_img(txt, any((w.split() or [''])[-1] in DESTAQUE for w in ws))
                d = t - grupo[-1]['s'] if grupo[-1] is p else t - p['s']
                d = t - p['s']
                bl = 9 * (1 - ease_out(d / 0.12))
                el = img.filter(ImageFilter.GaussianBlur(bl)) if bl > 0.5 else img
                y = min(max(queixo + 300, 1060), 1480)
                colar(fr, el, W / 2 + 20, y + 18 * (1 - ease_out(d / 0.15)), alpha=ease_out(d / 0.1))

    # ------------- placa com o nome
    for e in evento_ativo(c, t, ('placa',)):
        dt, rest = t - e['ini'], e['fim'] - t
        pl = placa(e['txt'], e['sub'])
        x = 40 + pl.width / 2 - (1 - ease_out(dt / 0.35)) * (pl.width + 80) - (1 - ease_out(rest / 0.25)) * (pl.width + 80)
        y = min(max(queixo + 520, 1250), 1560)
        colar(fr, pl, x, y)

    # ------------- plantão de TV: giroflex vermelho/azul nas bordas + tarja "URGENTE"
    for e in evento_ativo(c, t, ('plantao',)):
        dt, rest = t - e['ini'], e['fim'] - t
        a = ease_out(dt / 0.25) * ease_out(rest / 0.25)
        if e.get('giroflex', True):
            fase = (dt * 2.6) % 1
            rgb = fr.convert('RGB')
            luz = Image.new('RGB', (W // 4, H // 4), (0, 0, 0))
            dl = ImageDraw.Draw(luz)
            for lado_, cor, on in ((0, (255, 20, 20), fase < 0.5), (1, (30, 90, 255), fase >= 0.5)):
                if on:
                    x_ = 0 if lado_ == 0 else W // 4
                    dl.ellipse((x_ - 170, -150, x_ + 170, 190), fill=cor)
                    dl.ellipse((x_ - 120, H // 4 - 170, x_ + 120, H // 4 + 110), fill=tuple(v // 2 for v in cor))
            luz = luz.filter(ImageFilter.GaussianBlur(40)).resize((W, H), Image.BILINEAR)
            forca = 0.85 * a * (0.75 + 0.25 * math.sin(dt * 33))
            luz = Image.eval(luz, lambda v: int(v * forca))
            fr = ImageChops.screen(rgb, luz).convert('RGBA')
        if e.get('txt'):
            y0 = e.get('y', 1490)
            ent = (1 - ease_out(dt / 0.35)) * W
            sai = (1 - ease_out(rest / 0.25)) * W
            tag = texto_simples(e.get('tag', 'URGENTE'), F_ANTON, 64, BRANCO, contorno=0, sombra=False)
            tw = tag.width + 50
            tam_t = 50
            txt = texto_simples(e['txt'], F_BLACK, tam_t, PRETO, contorno=0, sombra=False)
            while txt.width > W - 80 - tw - 20 and tam_t > 28:
                tam_t -= 2
                txt = texto_simples(e['txt'], F_BLACK, tam_t, PRETO, contorno=0, sombra=False)
            barra = Image.new('RGBA', (W - 80, 104), (0, 0, 0, 0))
            db = ImageDraw.Draw(barra)
            pisca = 255 if (dt * 2.2) % 1 < 0.75 else 205
            db.rectangle((0, 0, tw, 103), fill=(pisca, 20, 25, 255))
            db.rectangle((tw, 0, barra.width - 1, 103), fill=BRANCO + (245,))
            barra.alpha_composite(tag, (25, (104 - tag.height) // 2))
            barra.alpha_composite(txt, (tw + 28, (104 - txt.height) // 2))
            colar(fr, barra, W / 2 - ent + sai, y0, alpha=a)
            if e.get('sub'):
                tam_s = 40
                sb = texto_simples(e['sub'], F_BOLD, tam_s, BRANCO, contorno=0, sombra=False)
                while sb.width > W - 100 and tam_s > 24:
                    tam_s -= 2
                    sb = texto_simples(e['sub'], F_BOLD, tam_s, BRANCO, contorno=0, sombra=False)
                fx = Image.new('RGBA', (W - 80, 64), (15, 15, 18, 235))
                fx.alpha_composite(sb, (28, (64 - sb.height) // 2))
                colar(fr, fx, W / 2 + ent - sai, y0 + 84, alpha=ease_out((dt - 0.2) / 0.25) * a)

    # selinho da logo (sobre amarelo) a partir do 2º clipe
    # (some enquanto há palavra gigante atrás, para não ficar por cima dela)
    if c['t0'] > 0.1:
        vis = 1.0
        for e in evento_ativo(c, t, ('atras', 'celular')):
            vis = min(vis, 1 - ease_out((t - e['ini']) / 0.15) * ease_out((e['fim'] - t) / 0.15))
        if vis > 0.02:
            ch = logo_chip.copy()
            ch.putalpha(ch.getchannel('A').point(lambda v: int(v * vis)))
            fr.alpha_composite(ch, (40, 200))
    return fr.convert('RGB'), m


def cartao_final(cfg, logo, dt):
    fr = Image.new('RGB', (W, H), AMARELO)
    # textura: listras diagonais sutis + vinheta
    d = ImageDraw.Draw(fr)
    off = int(dt * 60) % 120
    for x in range(-H, W + H, 120):
        d.polygon([(x + off, 0), (x + off + 50, 0), (x + off + 50 - H, H), (x + off - H, H)], fill=(245, 200, 0))
    vin = Image.new('L', (W // 4, H // 4), 0)
    ImageDraw.Draw(vin).ellipse((-60, -40, W // 4 + 60, H // 4 + 40), fill=255)
    vin = vin.filter(ImageFilter.GaussianBlur(60)).resize((W, H))
    fr = Image.composite(fr, Image.eval(fr, lambda v: int(v * 0.82)), vin).convert('RGBA')
    e = ease_back(dt / 0.45)
    lw = int(980 * max(e, 0.01))
    lg = logo.resize((lw, int(lw * logo.height / logo.width)), Image.LANCZOS)
    fr.alpha_composite(lg, ((W - lg.width) // 2, 420 + (494 - lg.height) // 2))
    itens = [
        (1010 + 100 * k, texto_simples(t, F_ANTON, 92, PRETO, sombra=False)) for k, t in enumerate(CARTAO_LINHAS)
    ]
    for k, (y, el) in enumerate(itens):
        a = ease_out((dt - 0.3 - 0.1 * k) / 0.25)
        colar(fr, el, W / 2, y + 40 * (1 - a), alpha=a)
    # pílula do WhatsApp
    a = ease_back((dt - 0.6) / 0.35)
    if a > 0.01:
        pil = Image.new('RGBA', (900, 130), (0, 0, 0, 0))
        dp = ImageDraw.Draw(pil)
        dp.rounded_rectangle((0, 0, 899, 129), radius=65, fill=PRETO + (255,))
        dp.ellipse((22, 20, 112, 110), fill=(37, 211, 102, 255))
        dp.text((67, 66), '✆', font=F('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 56), fill=BRANCO,
                anchor='mm')
        dp.text((510, 66), cfg['whatsapp'], font=F(F_BLACK, 66), fill=BRANCO + (255,), anchor='mm')
        colar(fr, pil, W / 2, 1270, escala=max(a, 0.01))
    for k, (y, txt, tam) in enumerate([(1400, cfg['endereco'].upper(), 38), (1470, CARTAO_RODAPE, 46)]):
        a = ease_out((dt - 0.85 - 0.1 * k) / 0.25)
        colar(fr, texto_simples(txt, F_BLACK, tam, PRETO, sombra=False), W / 2, y, alpha=a)
    return fr.convert('RGB')


# ---------------------------------------------------------------- render em paralelo
def transicoes(clipes):
    return [(c['t0'], k) for k, c in enumerate(clipes) if k > 0]


def render_faixa(args):
    qs, saida = args
    plano, cfg, palavras = CTX
    clipes, dur = montar_linha(plano, palavras)
    enquadramentos(clipes)
    logo = Image.open(os.path.join(BASE, 'marca', 'logo-livre.png')).convert('RGBA')
    chip = Image.new('RGBA', (230, 130), (0, 0, 0, 0))
    ImageDraw.Draw(chip).rounded_rectangle((0, 0, 229, 129), radius=26, fill=AMARELO + (255,))
    lgp = logo.resize((206, int(206 * logo.height / logo.width)), Image.LANCZOS)
    chip.alpha_composite(lgp, ((230 - lgp.width) // 2, (130 - lgp.height) // 2))
    trs = transicoes(clipes)
    m_prev, c_prev = None, None
    for q in qs:
        t = q / FPS
        if t >= dur:
            fr = cartao_final(cfg, logo, t - dur)
            d = t - dur
            if d < 0.12:
                fr = Image.blend(fr, Image.new('RGB', (W, H), BRANCO), 0.7 * (1 - d / 0.12))
        else:
            c = next(x for x in clipes if x['t0'] <= t < x['t1'] + 1e-6)
            if c is not c_prev:
                m_prev = None
            fr, m_prev = quadro_clipe(c, q, t, cfg, chip, m_prev)
            c_prev = c
            # transições entre clipes
            for tt, k in trs:
                d = t - tt
                if k % 2 == 1:  # zoom blur + light leak
                    if -0.12 <= d < 0.22:
                        f = 1 - abs(d) / 0.22
                        fr = desfoque_zoom(fr, f)
                        fr = ImageChops.screen(fr, vazamento_luz((d + 0.12) / 0.34, 0.95 * f, lado=1 if k == 1 else -1))
                else:  # whip pan
                    if -0.13 <= d < 0.13:
                        f = 1 - abs(d) / 0.13
                        fr = desfoque_whip(fr, (180 * f) * (1 if d < 0 else -1))
                        fr = ImageChops.screen(fr, vazamento_luz(0.5, 0.35 * f))
            # flash curto nas palavras na frente / objeto
            for e in c['eventos']:
                d = t - e['ini']
                if e.get('flash') and 0 <= d < 0.22:
                    fr = Image.blend(fr, Image.new('RGB', (W, H), BRANCO), 0.9 * (1 - d / 0.22) ** 1.5)
                elif e['tipo'] in ('frente', 'objeto', 'celular') and 0 <= d < 0.08:
                    fr = Image.blend(fr, Image.new('RGB', (W, H), BRANCO), 0.35 * (1 - d / 0.08))
            # transição final para o cartão: zoom blur forte
            d = t - dur
            if -0.2 <= d < 0:
                fr = desfoque_zoom(fr, 1 - abs(d) / 0.2)
        a = np.asarray(fr).astype(np.float32) + grao(q)[..., None] * 0.09
        fr = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        fr.save(os.path.join(saida, f'{q:05d}.jpg'), quality=95)
    return len(qs)


CTX = None
TRAB = None


def main():
    global CTX, TRAB
    plano_p, TRAB, rnn = sys.argv[1:4]
    plano = json.load(open(plano_p, encoding='utf-8'))
    aplicar_plano(plano)
    cfg = json.load(open(os.path.join(BASE, 'config.json'), encoding='utf-8'))
    palavras = json.load(open(os.path.join(TRAB, 'words.json'), encoding='utf-8'))
    CTX = (plano, cfg, palavras)
    clipes, dur = montar_linha(plano, palavras)
    total = dur + CARTAO
    nq = int(round(total * FPS))
    sel = [a for a in sys.argv if a.startswith('--quadros=')]
    if sel:
        saida = os.path.join(TRAB, 'testes')
        os.makedirs(saida, exist_ok=True)
        qs = [int(round(float(x) * FPS)) for x in sel[0].split('=')[1].split(',')]
        render_faixa((qs, saida))
        print('\n'.join(os.path.join(saida, f'{q:05d}.jpg') for q in qs))
        return
    saida = os.path.join(TRAB, 'render')
    os.makedirs(saida, exist_ok=True)
    todos = [q for q in range(nq) if not os.path.exists(os.path.join(saida, f'{q:05d}.jpg'))]
    if todos:
        n = 4
        blocos = [todos[k * len(todos) // n:(k + 1) * len(todos) // n] for k in range(n)]
        with Pool(n) as p:
            print('quadros', sum(p.map(render_faixa, [(b, saida) for b in blocos])), flush=True)
    if '--so-video' in sys.argv:
        audio = None
    else:
        audio = montar_audio(plano, clipes, dur, total, rnn)
    final = os.path.join(TRAB, SAIDA)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(saida, '%05d.jpg')]
    if audio:
        cmd += ['-i', audio]
    cmd += ['-vf', 'eq=contrast=1.05:saturation=1.12,unsharp=5:5:0.35', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
            '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-r', str(FPS)]
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '256k', '-shortest']
    cmd += ['-movflags', '+faststart', final]
    subprocess.run(cmd, check=True)
    print(final)


def montar_audio(plano, clipes, dur, total, rnn):
    tmp = os.path.join(TRAB, 'audio')
    os.makedirs(tmp, exist_ok=True)
    partes = []
    for c in clipes:
        p = os.path.join(tmp, f"{c['id']}.wav")
        d = c['n'] / FPS
        a0 = max(0, c['ini'] - 0.4)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a0), '-t', f'{d + 0.8:.4f}', '-i', c['fonte'],
                        '-vn', '-ac', '1', '-ar', '48000', '-af',
                        f'highpass=f=80,arnndn=m={rnn}:mix=0.85,atrim={c["ini"] - a0:.4f}:{c["ini"] - a0 + d:.4f},'
                        f'asetpts=PTS-STARTPTS,afade=t=in:d=0.015,areverse,afade=t=in:d=0.03,areverse,volume={0 if c.get("mudo") else 1},apad,'
                        f'atrim=0:{d:.4f}', p], check=True)
        r = subprocess.run(['ffmpeg', '-i', p, '-af', 'volumedetect', '-f', 'null', '-'],
                           capture_output=True, text=True).stderr
        media = float(r.split('mean_volume:')[1].split('dB')[0])
        pico = float(r.split('max_volume:')[1].split('dB')[0])
        ganho = min(-23.0 - media, -1.0 - pico, 24.0)
        p2 = p.replace('.wav', '_n.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-af', f'volume={ganho:.2f}dB', p2], check=True)
        partes.append(p2)
    lista = os.path.join(tmp, 'lista.txt')
    open(lista, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    crua = os.path.join(tmp, 'voz_crua.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, crua], check=True)
    voz = os.path.join(tmp, 'voz.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', crua, '-af',
                    'equalizer=f=200:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.4:g=3,'
                    'equalizer=f=9000:t=q:w=1.5:g=1.5,deesser=i=0.35,'
                    'acompressor=threshold=-20dB:ratio=3:attack=6:release=120:makeup=3,'
                    'alimiter=limit=0.9,apad', '-t', f'{total:.3f}', voz], check=True)
    musica = os.path.join(tmp, 'musica.wav')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'musica.py'), musica, f'{total:.2f}'], check=True,
                   stdout=subprocess.DEVNULL)
    sfx = os.path.join(tmp, 'sfx')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'sfx.py'), sfx], check=True,
                   stdout=subprocess.DEVNULL)
    vols = {'boom': 0.42, 'caixa': 0.38, 'carimbo': 0.55, 'brilho': 0.35, 'clique': 0.4, 'tique': 0.35,
            'obturador': 0.42, 'whoosh': 0.4, 'swoosh_reverso': 0.4, 'pop': 0.32}
    ev = []
    for k, c in enumerate(clipes):
        if k > 0:
            ev.append(('whoosh' if k % 2 else 'swoosh_reverso', c['t0'] - 0.2, 0.42))
        for e in c['eventos']:
            if e['tipo'] in ('atras', 'frente'):
                ev.append(('whoosh' if e['tipo'] == 'atras' else 'swoosh_reverso', e['ini'] - 0.06, 0.28))
            if e['tipo'] == 'celular':
                ev.append(('riser', e['ini'] - 0.5, 0.2))
                ev.append(('clique', e['troca'], 0.55))
                ev.append(('ding', e['troca'] + 0.08, 0.3))
            if e['tipo'] == 'plantao' and e.get('giroflex', True):
                ev.append(('sirene', e['ini'] - 0.05, e.get('vol_sirene', 0.22)))
            if e.get('flash'):
                ev.append(('obturador', e['ini'], 0.5))
            if e['tipo'] == 'lado':
                ev.append(('pop', e['ini'] + 0.12, 0.3))
            if e['tipo'] == 'objeto':
                ev.append(('riser', e['ini'] - 0.5, 0.22))
                ev.append(('pop', e['ini'] + 0.15, 0.3))
            dl = 0.0 if e['som'] in ('boom', 'pop') else 0.12
            if e.get('carimbo'):
                dl = 0.14
            if e.get('som'):
                ev.append((e['som'], e['ini'] + dl, vols.get(e['som'], 0.38)))
            if e['som'] == 'tique':
                ev += [('tique', e['ini'] + 0.12 + 0.11 * j, 0.28) for j in range(1, 5)]
    ev += [('riser', dur - 1.0, 0.25), ('boom', dur, 0.45), ('ding', dur + 0.62, 0.35), ('pop', dur + 0.32, 0.3)]
    ent = ['-i', voz, '-i', musica]
    fil = ['[1:a]volume=0.12,lowpass=f=9000[mus]', '[0:a]aformat=channel_layouts=stereo,asplit=2[v1][vsc]',
           '[mus][vsc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=300[musd]']
    rot = ['[v1]', '[musd]']
    for j, (som, tt, vol) in enumerate(ev):
        ent += ['-i', os.path.join(sfx, som + '.wav')]
        ms = max(0, int(tt * 1000))
        fil.append(f'[{j + 2}:a]volume={vol},adelay={ms}|{ms},aformat=channel_layouts=stereo[e{j}]')
        rot.append(f'[e{j}]')
    fil.append(f"{''.join(rot)}amix=inputs={len(rot)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[o]")
    final = os.path.join(tmp, 'final.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex', ';'.join(fil), '-map', '[o]',
                    '-ar', '48000', '-ac', '2', '-t', f'{total:.3f}', final], check=True)
    return final


if __name__ == '__main__':
    main()
