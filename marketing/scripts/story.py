#!/usr/bin/env python3
"""Gera o Story diário do Varejão (1080x1920 JPEG).

Uso:
  python3 marketing/scripts/story.py                 # data de hoje (fuso do config)
  python3 marketing/scripts/story.py --data 2026-12-01
  python3 marketing/scripts/story.py --saida caminho.jpg

Imprime o caminho do arquivo gerado e o modo (bomdia | promocao | fechado).
No modo "fechado" (dia fora de dias_abertos) não gera nada.
"""
import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.join(BASE, 'fontes')
AMARELO = (252, 209, 6)
PRETO = (17, 17, 17)
GRAFITE = (34, 34, 36)
BRANCO = (255, 255, 255)
W, H = 1080, 1920
DIAS = ['seg', 'ter', 'qua', 'qui', 'sex', 'sab', 'dom']
NOME_DIA = ['SEGUNDA', 'TERÇA', 'QUARTA', 'QUINTA', 'SEXTA', 'SÁBADO', 'DOMINGO']

# Uma chamada diferente para cada dia da semana (segunda = 0).
CHAMADAS = [
    ('Semana nova, carro rodando!', 'Precisando de peça? Fala com a gente.'),
    ('Motor, câmbio ou lataria?', 'Peça usada com qualidade e preço baixo.'),
    ('Peça boa não precisa ser cara.', 'Vem conferir nosso estoque.'),
    ('Carro parado é prejuízo!', 'A peça que você precisa pode estar aqui.'),
    ('Sextou com o carro em dia!', 'Garanta sua peça antes do fim de semana.'),
    ('Feliz fim de semana a todos!', 'Hoje abrimos até meio-dia. Corre pra cá!'),
    ('Bom domingo!', 'Peça de confiança é aqui.'),
]


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def texto_centro(d, y, txt, f, cor, largura_max=W - 120):
    txt = txt.upper()  # regra da marca: todo texto em caixa alta
    # reduz a fonte até caber na largura
    tam = f.size
    while d.textlength(txt, font=f) > largura_max and tam > 20:
        tam -= 4
        f = ImageFont.truetype(f.path, tam)
    x = (W - d.textlength(txt, font=f)) / 2
    d.text((x, y), txt, font=f, fill=cor)
    return y + f.size


def quebrar(d, txt, f, largura_max):
    linhas, atual = [], ''
    for p in txt.split():
        teste = (atual + ' ' + p).strip()
        if d.textlength(teste, font=f) <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def xadrez(d, y, alto, cor_a, cor_b, lado=40):
    for i, x in enumerate(range(0, W, lado)):
        for j in range(alto // lado):
            c = cor_a if (i + j) % 2 == 0 else cor_b
            d.rectangle((x, y + j * lado, x + lado, y + (j + 1) * lado), fill=c)


def logo(img, tam, y):
    lg = Image.open(os.path.join(BASE, 'marca', 'logo.png')).convert('RGBA').resize((tam, tam), Image.LANCZOS)
    sombra = Image.new('RGBA', (tam + 80, tam + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse((40, 52, tam + 40, tam + 52), fill=(0, 0, 0, 150))
    sombra = sombra.filter(ImageFilter.GaussianBlur(18))
    x = (W - tam) // 2
    img.alpha_composite(sombra, (x - 40, y - 40))
    img.alpha_composite(lg, (x, y))
    return y + tam


def rodape(img, d, cfg, fundo, cor_txt):
    d.rectangle((0, H - 400, W, H), fill=fundo)
    xadrez(d, H - 400, 40, PRETO if fundo == AMARELO else AMARELO, fundo)
    y = H - 320
    y = texto_centro(d, y, cfg['especialidades'].upper(), fonte('InterDisplay-Black.otf', 46), cor_txt) + 22
    y = texto_centro(d, y, cfg['endereco'], fonte('Inter-Bold.otf', 40), cor_txt) + 18
    if cfg.get('whatsapp'):
        texto_centro(d, y, 'WhatsApp ' + cfg['whatsapp'], fonte('Inter-Bold.otf', 40), cor_txt)


def bom_dia(cfg, data):
    img = Image.new('RGBA', (W, H), GRAFITE + (255,))
    d = ImageDraw.Draw(img)
    # faixas de velocidade ao fundo
    for i in range(14):
        y = 120 + i * 120
        d.polygon([(0, y), (W, y - 260), (W, y - 230), (0, y + 30)], fill=(40, 40, 43))
    xadrez(d, 0, 80, AMARELO, PRETO)
    y = logo(img, 560, 170) + 60
    y = texto_centro(d, y, 'BOM DIA!', fonte('InterDisplay-BlackItalic.otf', 190), AMARELO) + 40
    f_ab = fonte('InterDisplay-Black.otf', 76)
    d.rounded_rectangle((90, y, W - 90, y + 130), radius=24, fill=AMARELO)
    texto_centro(d, y + 22, 'JÁ ESTAMOS ABERTOS', f_ab, PRETO, W - 220)
    y += 130 + 70
    l1, l2 = CHAMADAS[data.weekday()]
    if data.isoformat() in cfg.get('teaser_dias', []):  # véspera de lançamento: suspense
        teasers = [('VEM NOVIDADE POR AÍ!', 'Acompanhe o perfil @' + cfg['instagram']),
                   ('EM BREVE: NOVIDADE CHEGANDO!', 'Guarde essa e fique de olho no perfil'),
                   ('VEM NOVIDADE GIGANTE AÍ!', 'Siga o perfil pra não perder'),
                   ('SEMANA QUE VEM TEM NOVIDADE!', 'Ative as notificações do perfil')]
        l1, l2 = teasers[cfg['teaser_dias'].index(data.isoformat()) % len(teasers)]
    y = texto_centro(d, y, l1, fonte('InterDisplay-Black.otf', 62), BRANCO) + 24
    y = texto_centro(d, y, l2, fonte('Inter-Bold.otf', 48), (210, 210, 210)) + 40
    texto_centro(d, y, NOME_DIA[data.weekday()] + ' · ' + data.strftime('%d/%m'), fonte('Inter-Bold.otf', 38), AMARELO)
    rodape(img, d, cfg, AMARELO, PRETO)
    return img


def promocao(cfg, data, p):
    img = Image.new('RGBA', (W, H), AMARELO + (255,))
    d = ImageDraw.Draw(img)
    for i in range(14):
        y = 120 + i * 120
        d.polygon([(0, y), (W, y - 260), (W, y - 230), (0, y + 30)], fill=(245, 196, 0))
    xadrez(d, 0, 80, PRETO, AMARELO)
    y = logo(img, 400, 140) + 40
    y = texto_centro(d, y, 'BOM DIA! JÁ ESTAMOS ABERTOS', fonte('Inter-Bold.otf', 44), PRETO) + 40
    d.rounded_rectangle((70, y, W - 70, y + 190), radius=28, fill=PRETO)
    texto_centro(d, y + 22, 'PROMOÇÃO', fonte('InterDisplay-BlackItalic.otf', 150), AMARELO, W - 200)
    y += 190 + 50
    f_t = fonte('InterDisplay-Black.otf', 92)
    for linha in quebrar(d, p['titulo'].upper(), f_t, W - 140)[:3]:
        y = texto_centro(d, y, linha, f_t, PRETO) + 12
    y += 20
    if p.get('detalhe'):
        f_d = fonte('Inter-Bold.otf', 50)
        for linha in quebrar(d, p['detalhe'], f_d, W - 160)[:3]:
            y = texto_centro(d, y, linha, f_d, GRAFITE) + 10
    fim = dt.date.fromisoformat(p['fim'])
    falta = (fim - data).days
    aviso = 'ÚLTIMO DIA! CORRE!' if falta == 0 else f'SÓ ATÉ {fim.strftime("%d/%m")}! CORRE!'
    y += 40
    d.rounded_rectangle((140, y, W - 140, y + 110), radius=55, fill=(200, 20, 20))
    texto_centro(d, y + 22, aviso, fonte('InterDisplay-Black.otf', 60), BRANCO, W - 320)
    rodape(img, d, cfg, PRETO, AMARELO)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data')
    ap.add_argument('--saida')
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(BASE, 'config.json'), encoding='utf-8'))
    data = dt.date.fromisoformat(a.data) if a.data else dt.datetime.now(ZoneInfo(cfg['fuso_horario'])).date()
    if DIAS[data.weekday()] not in cfg['dias_abertos']:
        print('modo: fechado (nenhum story gerado)')
        return
    promos = json.load(open(os.path.join(BASE, 'promocoes.json'), encoding='utf-8'))['promocoes']
    ativa = next((p for p in promos
                  if dt.date.fromisoformat(p['inicio']) <= data <= dt.date.fromisoformat(p['fim'])), None)
    if data.weekday() == 5:  # sábado: só o "feliz fim de semana" (pedido do dono)
        ativa = None
    img = promocao(cfg, data, ativa) if ativa else bom_dia(cfg, data)
    saida = a.saida or os.path.join(BASE, 'stories', f'story-{data.isoformat()}.jpg')
    img.convert('RGB').save(saida, 'JPEG', quality=90, optimize=True)
    print(saida)
    print('modo:', 'promocao' if ativa else 'bomdia')


if __name__ == '__main__':
    sys.exit(main())
