#!/usr/bin/env python3
"""Monta um Reel do Zé Pistão a partir de um vídeo-fonte, seguindo um plano JSON.

Uso: python3 marketing/scripts/montar_video.py marketing/videos/planos/dica01.json

O plano diz: vídeo-fonte, trechos a manter, legendas (no tempo FINAL), efeitos sonoros,
chamada final ("Vem pro Varejão") e cartão final com logo e WhatsApp.
Saída: 1080x1920, 30 fps, H.264 + AAC, pronto para Reels.
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.dirname(BASE)
FONTES = os.path.join(BASE, 'fontes')
AMARELO = (252, 209, 6)
PRETO = (17, 17, 17)
W, H, FPS = 1080, 1920, 30


def run(cmd):
    subprocess.run(cmd, check=True)


def fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def duracao(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout)


def quebrar(d, txt, f, largura):
    linhas, atual = [], ''
    for p in txt.split():
        t = (atual + ' ' + p).strip()
        if d.textlength(t, font=f) <= largura:
            atual = t
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    return [l for l in linhas if l]


def legenda_png(texto, destaque, caminho, tam=96):
    """Texto branco (ou amarelo se destaque) com contorno preto grosso, fundo transparente."""
    img = Image.new('RGBA', (W, 600), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = fonte('InterDisplay-Black.otf', tam)
    linhas = quebrar(d, texto.upper(), f, W - 160)
    y = 20
    for l in linhas:
        x = (W - d.textlength(l, font=f)) / 2
        d.text((x, y), l, font=f, fill=(225, 28, 28) if destaque == 'vermelho' else (AMARELO if destaque else (255, 255, 255)),
               stroke_width=12, stroke_fill=PRETO)
        y += int(tam * 1.12)
    img = img.crop((0, 0, W, y + 30))
    img.save(caminho)
    return img.size[1]


def chamada_png(cfg, caminho):
    """Faixa da chamada final sobre o vídeo: VEM PARA O VAREJÃO + WhatsApp."""
    img = Image.new('RGBA', (W, 380), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60, 0, W - 60, 380), radius=40, fill=PRETO + (235,))
    d.rounded_rectangle((60, 0, W - 60, 380), radius=40, outline=AMARELO, width=8)
    f1 = fonte('InterDisplay-BlackItalic.otf', 72)
    t = 'VEM PARA O VAREJÃO!'
    d.text(((W - d.textlength(t, font=f1)) / 2, 40), t, font=f1, fill=AMARELO)
    f2 = fonte('InterDisplay-Black.otf', 64)
    t = 'WHATSAPP ' + cfg['whatsapp']
    d.text(((W - d.textlength(t, font=f2)) / 2, 180), t, font=f2, fill=(255, 255, 255))
    f3 = fonte('Inter-Bold.otf', 46)
    t = cfg['endereco'].upper()
    d.text(((W - d.textlength(t, font=f3)) / 2, 275), t, font=f3, fill=(220, 220, 220))
    img.save(caminho)


def plaquinha_png(titulo, subtitulo, caminho):
    """Plaquinha de apresentação (nome do personagem + função)."""
    f1 = fonte('InterDisplay-BlackItalic.otf', 92)
    f2 = fonte('Inter-Bold.otf', 46)
    img = Image.new('RGBA', (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w1, w2 = d.textlength(titulo, font=f1), d.textlength(subtitulo, font=f2)
    larg = int(max(w1, w2) + 100)
    x0 = (W - larg) // 2
    d.rounded_rectangle((x0, 0, x0 + larg, 120), radius=26, fill=AMARELO)
    d.text(((W - w1) / 2, 6), titulo, font=f1, fill=PRETO)
    d.rounded_rectangle((x0 + 30, 110, x0 + larg - 30, 190), radius=20, fill=PRETO)
    d.text(((W - w2) / 2, 124), subtitulo, font=f2, fill=(255, 255, 255))
    img.save(caminho)


def cartao_final(cfg, pasta, dur):
    """Cartão final animado (logo entra com 'pulo'), gerado quadro a quadro."""
    logo = Image.open(os.path.join(BASE, 'marca', 'logo.png')).convert('RGBA')
    f1 = fonte('InterDisplay-BlackItalic.otf', 84)
    f2 = fonte('InterDisplay-Black.otf', 70)
    f3 = fonte('Inter-Bold.otf', 50)
    os.makedirs(os.path.join(pasta, 'cartao'), exist_ok=True)
    n = int(dur * FPS)
    for i in range(n):
        t = i / FPS
        img = Image.new('RGBA', (W, H), (34, 34, 36, 255))
        d = ImageDraw.Draw(img)
        for k, x in enumerate(range(0, W, 60)):
            for j in range(2):
                c = AMARELO if (k + j) % 2 == 0 else PRETO
                d.rectangle((x, j * 60, x + 60, (j + 1) * 60), fill=c)
                d.rectangle((x, H - 120 + j * 60, x + 60, H - 120 + (j + 1) * 60), fill=c)
        # escala com "pulo": 0 -> 1.12 -> 1.0
        p = min(t / 0.35, 1)
        esc = 1.12 * (1 - (1 - p) ** 3) if p < 1 else 1.0 + 0.12 * max(0, 1 - (t - 0.35) / 0.2)
        esc = max(esc, 0.01)
        tam = int(620 * esc)
        lg = logo.resize((tam, tam), Image.LANCZOS)
        img.alpha_composite(lg, ((W - tam) // 2, 330 + (620 - tam) // 2))
        if t > 0.3:
            for y, txt, f, cor in [(1050, 'VEM PARA O VAREJÃO!', f1, AMARELO),
                                   (1230, 'WHATSAPP ' + cfg['whatsapp'], f2, (255, 255, 255)),
                                   (1340, cfg['endereco'].upper(), f3, (210, 210, 210)),
                                   (1420, cfg['especialidades'].upper(), f3, AMARELO)]:
                d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=cor)
        img.convert('RGB').save(os.path.join(pasta, 'cartao', f'{i:04d}.png'))
    saida = os.path.join(pasta, 'cartao.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(pasta, 'cartao', '%04d.png'),
         '-f', 'lavfi', '-t', str(dur), '-i', 'anullsrc=r=48000:cl=stereo',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', saida])
    return saida


def main():
    plano = json.load(open(sys.argv[1], encoding='utf-8'))
    cfg = json.load(open(os.path.join(BASE, 'config.json'), encoding='utf-8'))
    tmp = tempfile.mkdtemp(prefix='montagem-')
    fonte_video = os.path.join(RAIZ, plano['fonte'])

    # 1. trechos mantidos, normalizados para 1080x1920 30fps
    partes = []
    for i, seg in enumerate(plano['manter']):
        # seg: [a, b]  ou  {"a", "b", "recorte": [x, y, w, h], "lento": 1.25, "audio_de": [a2, b2]}
        if isinstance(seg, list):
            seg = {'a': seg[0], 'b': seg[1]}
        a, b = seg['a'], seg['b']
        lento = seg.get('lento', 1.0)
        dur = (b - a) * lento
        p = os.path.join(tmp, f'parte{i}.mp4')
        vf = []
        if 'recorte' in seg:
            x, y, w, h = seg['recorte']
            vf.append(f'crop={w}:{h}:{x}:{y}')
        vf += [f'scale=-2:{H}:flags=lanczos', f'crop={W}:{H}', f'setpts={lento}*PTS', f'fps={FPS}', 'setsar=1']
        if 'recorte' in seg:
            vf.append('unsharp=5:5:0.8')
        cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-to', str(b), '-i', fonte_video]
        if 'audio_de' in seg:
            a2, b2 = seg['audio_de']
            cmd += ['-ss', str(a2), '-to', str(b2), '-i', fonte_video, '-map', '0:v', '-map', '1:a']
        cmd += ['-vf', ','.join(vf), '-af', f'aresample=48000,apad,atrim=0:{dur:.3f}', '-ac', '2', '-t', f'{dur:.3f}',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'veryfast', '-crf', '18', '-c:a', 'aac', p]
        run(cmd)
        partes.append(p)
    cartao = cartao_final(cfg, tmp, plano['cartao_final_seg'])
    partes.append(cartao)
    lista = os.path.join(tmp, 'lista.txt')
    open(lista, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    base = os.path.join(tmp, 'base.mp4')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-c', 'copy', base])
    total = duracao(base)

    # 2. sobreposições: legendas + chamada
    entradas, filtros, rot = ['-i', base], [], '[0:v]'
    k = 1
    for j, lg in enumerate(plano['legendas']):
        png = os.path.join(tmp, f'leg{j}.png')
        legenda_png(lg['texto'], lg.get('destaque', False), png, lg.get('tam', 96))
        entradas += ['-i', png]
        y = lg.get('y', plano.get('legenda_y', 1180))
        # entra com leve subida (0,12 s)
        filtros.append(f"{rot}[{k}:v]overlay=x=0:y='{y}+if(lt(t-{lg['ini']},0.12),(0.12-(t-{lg['ini']}))*300,0)'"
                       f":enable='between(t,{lg['ini']},{lg['fim']})'[v{k}]")
        rot = f'[v{k}]'
        k += 1
    if 'apresentacao' in plano:
        ap = plano['apresentacao']
        png = os.path.join(tmp, 'plaquinha.png')
        plaquinha_png(ap['titulo'], ap['subtitulo'], png)
        entradas += ['-i', png]
        filtros.append(f"{rot}[{k}:v]overlay=x='if(lt(t-{ap['ini']},0.3),-{W}+(t-{ap['ini']})/0.3*{W},0)':y={ap.get('y', 260)}"
                       f":enable='between(t,{ap['ini']},{ap['fim']})'[v{k}]")
        rot = f'[v{k}]'
        k += 1
    ch = plano['chamada']
    png = os.path.join(tmp, 'chamada.png')
    chamada_png(cfg, png)
    entradas += ['-i', png]
    filtros.append(f"{rot}[{k}:v]overlay=x=0:y='1270+if(lt(t-{ch['ini']},0.25),(0.25-(t-{ch['ini']}))*2400,0)'"
                   f":enable='between(t,{ch['ini']},{ch['fim']})'[v{k}]")
    rot = f'[v{k}]'
    k += 1

    # 3. efeitos sonoros
    sfx_dir = os.path.join(tmp, 'sfx')
    run([sys.executable, os.path.join(BASE, 'scripts', 'sfx.py'), sfx_dir])
    mix = ['[0:a]volume=1.0[a0]']
    rotulos = ['[a0]']
    for j, s in enumerate(plano['sfx']):
        entradas += ['-i', os.path.join(sfx_dir, s['som'] + '.wav')]
        ms = int(s['t'] * 1000)
        mix.append(f"[{k}:a]volume={s.get('vol', 0.5)},adelay={ms}|{ms},aresample=48000,"
                   f"aformat=channel_layouts=stereo[s{j}]")
        rotulos.append(f'[s{j}]')
        k += 1
    mix.append(f"{''.join(rotulos)}amix=inputs={len(rotulos)}:normalize=0:duration=first,"
               f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    saida = os.path.join(RAIZ, plano['saida'])
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', ';'.join(filtros + mix),
         '-map', rot, '-map', '[aout]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-crf', '20',
         '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{total:.3f}', saida])
    print(saida, f'{duracao(saida):.2f}s')


if __name__ == '__main__':
    main()
