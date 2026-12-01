#!/usr/bin/env python3
"""Gera o carrossel final (direção B — Placar do clássico) em HTML e renderiza 1080x1350.

Uso: python3 marketing/artes/2026-12-01-promo30-carrossel/gerar_final.py
"""
import os
import subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.relpath(os.path.join(AQUI, '..', '..', 'design-kit'), os.path.join(AQUI, 'final'))
MARCA = os.path.relpath(os.path.join(AQUI, '..', '..', 'marca'), os.path.join(AQUI, 'final'))
RENDER = os.path.join(AQUI, '..', '..', 'design-kit', 'render.js')

CSS = """
.foto{position:absolute;width:1410px;left:-196px;top:-430px;filter:saturate(1.12) contrast(1.06) brightness(.95)}
.grad{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,0) 22%,rgba(252,209,6,0) 46%,rgba(252,209,6,.92) 60%,var(--amarelo) 66%)}
.logo{position:absolute;left:50%;transform:translateX(-50%);top:40px;width:330px;font-size:330px}
.placar{position:absolute;left:66px;right:66px;height:340px;border-radius:36px;background:#0b0b0b;
  box-shadow:0 0 0 10px #111,0 0 0 17px var(--amarelo),0 0 0 22px #111,0 34px 60px rgba(0,0,0,.55);overflow:hidden}
.placar::before{content:"";position:absolute;inset:0;background:radial-gradient(circle,rgba(255,255,255,.08) 1.3px,transparent 1.7px) 0 0/9px 9px}
.placar::after{content:"";position:absolute;left:0;right:0;top:0;height:46%;background:linear-gradient(180deg,rgba(255,255,255,.10),rgba(255,255,255,0))}
.time{position:absolute;left:50%;transform:translateX(-50%);top:26px;padding:6px 34px;border-radius:12px;
  font-family:Anton;font-size:58px;letter-spacing:.06em;white-space:nowrap}
.dig{position:absolute;left:0;right:0;top:100px;text-align:center;font-family:Anton;font-size:206px;line-height:1;color:#FFD84A;
  text-shadow:0 0 14px rgba(255,205,50,.95),0 0 38px rgba(255,170,0,.65),0 0 80px rgba(255,150,0,.35);white-space:nowrap}
.dig small{font-size:100px;margin-left:10px}
.sub{position:absolute;left:0;width:100%;text-align:center;font-family:Anton;color:#111;white-space:nowrap}
.pincel-faixa{position:absolute;left:40px;width:1000px}
.galo{background:#111;color:#fff;box-shadow:0 0 0 4px #fff}
.cruzeiro{background:#1a3fb0;color:#fff;box-shadow:0 0 0 4px #fff}
.empate{background:var(--amarelo);color:#111}
.tom{position:absolute;inset:0;background:rgba(252,209,6,.16);mix-blend-mode:multiply;pointer-events:none}
.moldura{position:absolute;inset:0;box-shadow:inset 0 0 0 26px var(--amarelo),inset 0 0 0 32px #111;pointer-events:none}
"""


def pagina(corpo, foto_css='', logo_css=''):
    return f"""<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="{KIT}/marca.css">
<style>{CSS}</style></head><body><div class="peca grao">
<img class="foto" src="../foto-hd.jpg" style="{foto_css}"><div class="tom"></div><div class="grad"></div><div class="moldura"></div>
<img class="logo logo-hero" src="{MARCA}/logo.png" style="{logo_css}">
{corpo}
</div></body></html>"""


def slide_time(classe, nome):
    return pagina(f"""
<div class="placar" style="top:790px"><div class="time {classe}">{nome}</div>
  <div class="dig">30% <small>OFF</small></div></div>
<div class="sub" style="top:1185px;font-size:64px">EM TODA A LOJA · ATÉ NO PARCELADO</div>""")


def slide_empate():
    # pai deslocado para a direita e mais alto; logo à esquerda (o placar não pode cobrir o rosto)
    return pagina("""
<div class="placar" style="top:600px;height:290px"><div class="time empate" style="top:20px">EMPATE!</div>
  <div class="dig" style="top:100px;font-size:128px">30% PRA TODOS</div>
  <div style="position:absolute;left:0;right:0;top:232px;text-align:center;font-family:Anton;font-size:32px;color:#fff;letter-spacing:.05em">ENVIAMOS PARA TODO O BRASIL</div></div>
<div class="sub" style="top:928px;font-size:50px">MOTOR · CÂMBIO · LATARIA · SUSPENSÃO · FAROL</div>
<div class="sub" style="top:990px;font-size:40px;font-family:InterDisplay;font-weight:900">À VISTA OU PARCELADO · ATÉ 01/01/2027</div>
<div class="pincel pincel-faixa" style="top:1040px;height:196px"></div>
<div class="sub" style="top:1062px;font-size:44px;color:#FCD106">COMO GARANTIR SEUS 30%:</div>
<div class="sub" style="top:1116px;font-size:40px;color:#fff;font-family:InterDisplay;font-weight:900">SIGA @VAREJAO_PECAS_USADAS</div>
<div class="sub" style="top:1166px;font-size:34px;color:#fff;font-family:InterDisplay;font-weight:900">E COMPROVE NO BALCÃO OU NO WHATSAPP</div>
<div style="position:absolute;left:50%;transform:translateX(-50%);top:1246px;background:var(--verde-wpp);border-radius:50px;
  padding:6px 46px;box-shadow:0 0 0 5px #111,0 10px 20px rgba(0,0,0,.3);white-space:nowrap">
  <span class="anton" style="font-size:60px;color:#fff;-webkit-text-stroke:2px #0b6b33">(38) 99956-9604</span></div>""",
        foto_css='left:-20px;top:-600px', logo_css='left:40px;transform:none;top:40px;width:300px;font-size:300px')


def main():
    os.makedirs(os.path.join(AQUI, 'final'), exist_ok=True)
    pecas = [('slide1', slide_time('galo', 'ATLETICANO')),
             ('slide2', slide_time('cruzeiro', 'CRUZEIRENSE')),
             ('slide3', slide_empate())]
    for nome, html in pecas:
        h = os.path.join(AQUI, 'final', nome + '.html')
        open(h, 'w', encoding='utf-8').write(html)
        subprocess.run(['node', RENDER, h, os.path.join(AQUI, 'final', nome + '.png'), '1080', '1350'], check=True)


if __name__ == '__main__':
    main()
