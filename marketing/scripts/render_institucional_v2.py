#!/usr/bin/env python3
"""Vídeo institucional do Varejão, versão 2 (estilo das referências do dono).

- Recorte da pessoa em cada quadro (MODNet): textos gigantes e hologramas ficam ATRÁS dela;
  nada passa na frente do rosto.
- Palavras de impacto gigantes que entram girando 360°, com fundo desfocado e zoom forte.
- Legenda pequena, 1–2 palavras por vez, sempre abaixo do rosto.
- Flash de luz quente + desfoque de zoom nas trocas de cena; cortes secos com "punch-in".
- Voz limpa com RNNoise, trilha suave com ducking e efeitos sonoros.

Uso: python3 render_institucional_v2.py <pasta_trabalho> <modnet.onnx> <rnnoise.rnnn> [--preview]
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_institucional import (AMARELO, BASE, BRANCO, CIANO, FPS, H, PRETO, RAIZ, W,  # noqa: E402
                                  cartao_final, colar, ease_back, ease_out, fonte, holograma, inclinar, painel)

ENQ = {'v1': ((0.50, 0.42), 1.00), 'v2': ((0.43, 0.55), 2.45), 'v3': ((0.47, 0.55), 1.55)}
F_LEG = fonte('InterDisplay-Black.otf', 70)
F_GIG = 'InterDisplay-BlackItalic.otf'

# palavras de impacto: (segmento, palavra-gatilho, texto grande, subtítulo, desfocar fundo)
IMPACTOS = [  # (seg, gatilho, palavra grande, texto em cima, desfoque, tarja embaixo, som)
    # desfoque: 'tela' = imagem inteira desfocada; 'fundo' = só o fundo/laterais, a pessoa fica nítida
    ('s01', 'maior', 'DESMANCHE', 'O MAIOR', 'tela', 'DO NOROESTE MINEIRO', 'boom'),
    ('s04', '5', '5 ANOS', 'HÁ', 'fundo', 'NO MERCADO', 'tique'),
    ('s08', 'qualidade', 'QUALIDADE', None, 'fundo', None, 'brilho'),
    ('s09', 'eficiência', 'EFICIÊNCIA', None, 'fundo', None, 'clique'),
    ('s10', 'preço', 'PREÇO JUSTO', None, 'tela', None, 'caixa'),
    ('s11', 'confiança', 'CONFIANÇA', None, 'fundo', None, 'brilho'),
    ('s14', 'peça', 'PEÇA CERTA', 'A', 'fundo', None, 'clique'),
    ('s17', 'Detran', 'DETRAN', 'CREDENCIADA NO', 'tela', None, 'carimbo'),
    ('s19', 'nota', 'NOTA FISCAL', 'COM', 'fundo', 'DOS MOTORES', 'obturador'),
    ('s20', 'transparência', 'TRANSPARÊNCIA', None, 'fundo', None, 'brilho'),
    ('s21', 'legalizadas', 'LEGALIZADAS', 'PEÇAS', 'tela', None, 'carimbo'),
    ('s22', 'economizar', 'ECONOMIZAR?', 'QUER', 'fundo', None, 'caixa'),
    ('s23', 'Vem', 'VAREJÃO!', 'VEM PRO', 'tela', None, 'boom'),
]


# ---------------------------------------------------------------- recorte da pessoa
class Recorte:
    def __init__(self, modelo, cache):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = 2
        self.s = ort.InferenceSession(modelo, so, providers=['CPUExecutionProvider'])
        self.cache = cache
        os.makedirs(cache, exist_ok=True)

    def mascara(self, chave, img_crop):
        """Máscara 288x512 da pessoa no recorte canônico do trecho (cache em disco)."""
        p = os.path.join(self.cache, chave + '.png')
        if os.path.exists(p):
            return Image.open(p)
        b = (np.asarray(img_crop.resize((288, 512), Image.BILINEAR)).astype(np.float32) / 255 - 0.5) / 0.5
        o = self.s.run(None, {'input': b.transpose(2, 0, 1)[None]})[0][0, 0]
        m = Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8))
        m.save(p)
        return m


def caixa(img, src, zoom_extra):
    (cx, cy), z = ENQ[src]
    z *= zoom_extra
    iw, ih = img.size
    cw, ch = iw / z, ih / z
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return x0, y0, cw, ch


def cabeca(m):
    """Retorna (y_base_da_cabeça, x_centro) em coordenadas 1080x1920 a partir da máscara final."""
    a = np.asarray(m.resize((108, 192))) > 128
    linhas = np.where(a.any(1))[0]
    if len(linhas) == 0:
        return 900, W / 2, 500
    topo, base = linhas[0], linhas[-1]
    alt = base - topo
    yb = topo + max(18, int(alt * 0.22))
    cols = np.where(a[topo:yb].any(0))[0]
    xc = cols.mean() if len(cols) else 54
    return yb * 10, xc * 10, topo * 10


# ---------------------------------------------------------------- efeitos
def texto_gigante(txt, sub, ang, desfoque=0.0, rodape=None, larg_max=1000):
    """Palavra de impacto no estilo da referência: fonte principal grossa e alta (Anton) +
    palavra cursiva (Great Vibes) sobreposta com contorno escuro; gira no eixo Y e surge do desfoque."""
    tam = 300
    f = fonte('Anton-Regular.ttf', tam)
    d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    while d0.textlength(txt, font=f) > larg_max and tam > 90:
        tam -= 10
        f = fonte('Anton-Regular.ttf', tam)
    tw = max(int(d0.textlength(txt, font=f)) + 80, 600)
    topo = 120 if sub else 20
    alt = topo + int(tam * 1.25) + (110 if rodape else 20)
    img = Image.new('RGBA', (tw, alt), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    yc = topo + tam * 0.62
    sombra = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).text((tw / 2 + 6, yc + 10), txt, font=f, fill=(0, 0, 0, 170), anchor='mm')
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(10)))
    d.text((tw / 2, yc), txt, font=f, fill=(255, 236, 170), anchor='mm')
    if sub:
        fs_t = 92
        fs = fonte('InterDisplay-Black.otf', fs_t)
        while d.textlength(sub, font=fs) > tw * 0.9 and fs_t > 44:
            fs_t -= 6
            fs = fonte('InterDisplay-Black.otf', fs_t)
        d.text((tw / 2, topo - 10), sub.upper(), font=fs, fill=AMARELO, anchor='mm', stroke_width=8,
               stroke_fill=(20, 20, 20))
    if rodape:
        fr_ = fonte('Anton-Regular.ttf', 66)
        d.text((tw / 2, alt - 60), rodape, font=fr_, fill=BRANCO, anchor='mm', stroke_width=5,
               stroke_fill=(20, 20, 20))
    if desfoque > 0.3:
        img = img.filter(ImageFilter.GaussianBlur(desfoque))
    c = math.cos(ang)
    if abs(c) < 0.03:
        return None
    img = img.resize((max(2, int(tw * abs(c))), alt), Image.BICUBIC)
    if c < 0:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    return inclinar(img, math.sin(ang) * 0.9)


def vazamento_luz(t, forca):
    """Flash de luz quente (laranja/amarelo) que atravessa a tela."""
    img = Image.new('RGB', (W // 4, H // 4), (0, 0, 0))
    d = ImageDraw.Draw(img)
    x = int((-0.3 + 1.6 * t) * W / 4)
    for r, cor in ((170, (255, 120, 20)), (110, (255, 190, 60)), (60, (255, 240, 200))):
        d.ellipse((x - r, 120 - r, x + r, 120 + r), fill=cor)
        d.ellipse((x - r // 2 - 60, 330 - r, x + r // 2 - 60, 330 + r), fill=cor)
    img = img.filter(ImageFilter.GaussianBlur(45)).resize((W, H), Image.BILINEAR)
    return Image.eval(img, lambda v: int(v * forca))


def desfoque_zoom(fr, forca):
    if forca <= 0.02:
        return fr
    acc = np.asarray(fr).astype(np.float32)
    n = 1
    for k in (1, 2, 3):
        s = 1 + 0.035 * k * forca
        cw, ch = W / s, H / s
        z = fr.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        acc += np.asarray(z).astype(np.float32)
        n += 1
    return Image.fromarray((acc / n).astype(np.uint8))


def legenda(fr, palavras, t, y):
    ativa = [p for p in palavras if p['s'] - 0.03 <= t < p['e'] + 0.08]
    if not ativa:
        return
    p = ativa[-1]
    i = palavras.index(p)
    grupo = [p]
    # junta palavra curta seguinte/anterior (ex.: "DO", "E") para 2 palavras por vez
    if len(p['w']) <= 3 and i + 1 < len(palavras):
        grupo.append(palavras[i + 1])
    txt = ' '.join(g['w'].strip(',.?!') for g in grupo).upper()
    txt = ' '.join('CLAUDENIR' if w.startswith('CLAUDE') else w for w in txt.split())
    if 'CLAUDENIR' in txt:  # o nome já aparece na plaquinha
        return
    pop = 1 + 0.18 * (1 - ease_out((t - p['s']) / 0.1))
    f = ImageFont.truetype(F_LEG.path, int(F_LEG.size * pop))
    d = ImageDraw.Draw(fr)
    destaque = any(len(g['w']) > 6 for g in grupo)
    d.text((W / 2, y), txt, font=f, fill=AMARELO if destaque else BRANCO, anchor='mm',
           stroke_width=9, stroke_fill=PRETO)


# ---------------------------------------------------------------- principal
def main():
    trab, modelo, rnn = sys.argv[1:4]
    preview = '--preview' in sys.argv
    plano = json.load(open(os.path.join(RAIZ, 'marketing/videos/planos/institucional.json'), encoding='utf-8'))
    cfg = json.load(open(os.path.join(BASE, 'config.json'), encoding='utf-8'))
    palavras = json.load(open(os.path.join(trab, 'words.json'), encoding='utf-8'))
    rec = Recorte(modelo, os.path.join(trab, 'mascaras'))

    segs, t = [], 0.0
    for k, s in enumerate(plano['segmentos']):
        n = len([f for f in os.listdir(os.path.join(trab, 'frames', s['id'])) if f.endswith('.png')])
        ws = [dict(w=p['w'], s=p['s'] - s['a'] + t, e=min(p['e'], s['b']) - s['a'] + t)
              for p in palavras[s['src'][1]] if s['a'] - 0.05 <= p['s'] < s['b'] - 0.05]
        segs.append(dict(s, k=k, ini=t, n=n, fim=t + n / FPS, palavras=ws))
        t += n / FPS
    dur_fala, dur_cartao = t, 3.2
    total = dur_fala + dur_cartao
    T = {s['id']: s for s in segs}

    # momentos de impacto com tempo da palavra-gatilho
    imps = []
    for sid, gat, txt, sub, modo, rodape, som in IMPACTOS:
        s = T[sid]
        w = next((p for p in s['palavras'] if p['w'].strip(',.?!').lower() == gat.lower()), None)
        ini = (w['s'] if w else s['ini']) - 0.04
        imps.append(dict(sid=sid, ini=max(ini, s['ini']), fim=s['fim'], txt=txt, sub=sub, blur=(modo == 'tela'),
                         rodape=rodape, som=som))
    # junta impactos de segmentos colados (ex.: s22+s23 ficam em sequência)
    trocas = [s['ini'] for s in segs[1:] if s['src'] != segs[s['k'] - 1]['src']]

    logo = Image.open(os.path.join(BASE, 'marca', 'logo.png')).convert('RGBA')
    logo_peq = logo.resize((140, 140), Image.LANCZOS)
    pasta = os.path.join(trab, 'render2_prev' if preview else 'render2')
    os.makedirs(pasta, exist_ok=True)
    passo = 2 if preview else 1
    nq = int(total * FPS)
    m_suave = None
    so = [float(a.split('=')[1]) for a in sys.argv if a.startswith('--quadro=')]
    faixa = [int(x * FPS) for x in so] if so else range(0, nq, passo)
    if so:
        passo = 1
    for q in faixa:
        t = q / FPS
        if so:  # o enquadramento suaviza a máscara com o quadro anterior; aqui não há anterior
            m_suave = None
        if t >= dur_fala:
            fr = cartao_final(cfg, logo, t - dur_fala).convert('RGB')
        else:
            s = next(x for x in segs if x['ini'] <= t < x['fim'] + 1e-6)
            i = min(int((t - s['ini']) * FPS), s['n'] - 1)
            up = os.path.join(trab, 'all_up', f"{s['id']}_{i:05d}.png")
            base = Image.open(up if os.path.exists(up) else
                              os.path.join(trab, 'frames', s['id'], f'{i:05d}.png')).convert('RGB')
            imp = next((m for m in imps if m['ini'] <= t < m['fim']), None)
            prog = (t - s['ini']) / max(s['fim'] - s['ini'], 0.1)
            zoom = (1.0, 1.12)[s['k'] % 2] * (1 + 0.04 * prog)
            if imp:  # punch-in forte no impacto
                zoom *= 1 + 0.16 * ease_out((t - imp['ini']) / 0.18)
            # recorte canônico (zoom base) -> máscara; recorte atual -> quadro
            xb, yb, wb, hb = caixa(base, s['src'], 1.0)
            crop_b = base.resize((288 * 2, 512 * 2), Image.BILINEAR, box=(xb, yb, xb + wb, yb + hb))
            mb = rec.mascara(f"{s['id']}_{i:05d}", crop_b)
            x0, y0, cw, ch = caixa(base, s['src'], zoom)
            fr = base.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
            sx, sy = mb.width / wb, mb.height / hb
            m = mb.resize((W, H), Image.BILINEAR,
                          box=((x0 - xb) * sx, (y0 - yb) * sy, (x0 - xb + cw) * sx, (y0 - yb + ch) * sy))
            m = m.filter(ImageFilter.GaussianBlur(2))
            # suavização temporal da máscara (evita tremido)
            if m_suave is not None and m_suave.size == m.size and not any(abs(t - tt) < 0.04 for tt in trocas):
                m = Image.blend(m_suave, m, 0.6)
            m_suave = m
            pessoa = fr.copy()
            yb_cab, xc_cab, topo_cab = cabeca(m)

            fundo = fr
            if imp and not imp['blur']:  # desfoca só o fundo (a pessoa continua nítida)
                a = ease_out((t - imp['ini']) / 0.2)
                fundo = Image.blend(fr, fr.filter(ImageFilter.GaussianBlur(12)), a)
            fundo = fundo.convert('RGBA')
            if s['id'] in ('s06', 's07'):
                colar(fundo, holograma('motor', t - T['s06']['ini'], 440), 860, 760)
                colar(fundo, holograma('engrenagem', t - T['s06']['ini'] + 1, 300, AMARELO), 210, 820)
            if s['id'] in ('s15', 's16', 's18'):
                colar(fundo, holograma('escudo', t, 400), 220, 560)
            if s['id'] == 's05':
                colar(fundo, holograma('estrela', t, 380, AMARELO), 860, 700)
            # pessoa na frente do fundo e dos hologramas
            fundo.paste(pessoa, (0, 0), m)
            fr = fundo
            if imp and imp['blur']:  # impacto forte: desfoca a imagem inteira e escurece
                a = ease_out((t - imp['ini']) / 0.2)
                bl = fr.convert('RGB').filter(ImageFilter.GaussianBlur(20))
                bl = Image.eval(bl, lambda v: int(v * 0.7))
                fr = Image.blend(fr.convert('RGB'), bl, a).convert('RGBA')

            # camada da frente (sempre abaixo da cabeça)
            y_leg = int(min(max(1260, yb_cab + 260), 1500))
            if not imp:
                legenda(fr, s['palavras'], t, y_leg)
            else:  # palavra de impacto na altura da barriga, girando e surgindo do desfoque
                dt = t - imp['ini']
                ang = (1 - ease_out(dt / 0.45)) * 2 * math.pi + math.sin(dt * 2.2) * 0.1
                g = texto_gigante(imp['txt'], imp['sub'], ang, 14 * (1 - ease_out(dt / 0.3)), imp['rodape'])
                if g is not None:
                    esc = 0.7 + 0.3 * ease_back(dt / 0.35)
                    yy = 1080 if imp['blur'] else min(max(yb_cab + 420, 1150), 1380)
                    colar(fr, g, W / 2, yy, esc)
            if s['id'] == 's03':
                dt = t - s['ini'] - 0.25
                if dt > 0:
                    el = painel('CLAUDENIR', 'Proprietário · Varejão Peças Usadas')
                    colar(fr, el, -500 + (W / 2 + 500) * ease_out(dt / 0.35), min(1620, y_leg + 210))
            if t >= T['s01']['fim']:
                fr.alpha_composite(logo_peq, (40, 150))
            fr = fr.convert('RGB')
            # transições: desfoque de zoom + vazamento de luz
            for tt in trocas:
                d = t - tt
                if -0.1 <= d < 0.25:
                    fr = desfoque_zoom(fr, 1 - abs(d - 0.0) / 0.25)
                    fr = ImageChops.screen(fr, vazamento_luz((d + 0.1) / 0.35, 0.9 * (1 - abs(d) / 0.25)))
            for im_ in imps:  # flash curtinho em cada impacto com fundo desfocado
                d = t - im_['ini']
                if im_['blur'] and 0 <= d < 0.1:
                    fr = Image.blend(fr, Image.new('RGB', (W, H), (255, 255, 255)), 0.5 * (1 - d / 0.1))
        if preview:
            fr = fr.resize((W // 2, H // 2), Image.BILINEAR)
        if so:
            fr.save(os.path.join(trab, f'quadro_{t:.2f}.png'))
            continue
        fr.save(os.path.join(pasta, f'{q // passo:05d}.jpg'), quality=93)
        if q % 150 == 0:
            print(f'quadro {q}/{nq}', flush=True)

    if so:
        return
    audio = montar_audio(trab, segs, dur_fala, total, trocas, imps, rnn)
    nome = 'preview2.mp4' if preview else 'final2.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS / passo), '-i',
                    os.path.join(pasta, '%05d.jpg'), '-i', audio,
                    '-vf', 'eq=contrast=1.07:saturation=1.2:gamma=0.98,unsharp=5:5:0.4',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'veryfast' if preview else 'slow',
                    '-crf', '23' if preview else '16', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    '-movflags', '+faststart', os.path.join(trab, nome)], check=True)
    print(os.path.join(trab, nome))


def montar_audio(trab, segs, dur_fala, total, trocas, imps, rnn):
    tmp = os.path.join(trab, 'audio2')
    os.makedirs(tmp, exist_ok=True)
    partes = []
    for s in segs:
        p = os.path.join(tmp, f"{s['id']}.wav")
        dur = s['n'] / FPS
        # limpeza com IA (RNNoise) no trecho com 0,4 s de folga, depois corta
        a0 = max(0, s['a'] - 0.4)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a0), '-t', f'{dur + 0.8:.4f}', '-i',
                        os.path.join(RAIZ, f"marketing/videos/fontes/pai/{s['src']}.mov"), '-vn', '-ac', '1',
                        '-ar', '48000', '-af', f'highpass=f=80,arnndn=m={rnn},atrim={s["a"] - a0:.4f}:'
                        f'{s["a"] - a0 + dur:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,areverse,'
                        f'afade=t=in:d=0.02,areverse,apad,atrim=0:{dur:.4f}', p], check=True)
        r = subprocess.run(['ffmpeg', '-i', p, '-af', 'volumedetect', '-f', 'null', '-'],
                           capture_output=True, text=True).stderr
        media = float(r.split('mean_volume:')[1].split('dB')[0])
        pico = float(r.split('max_volume:')[1].split('dB')[0])
        ganho = min(-25.0 - media, -1.0 - pico, 20.0)
        p2 = p.replace('.wav', '_n.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-af', f'volume={ganho:.2f}dB', p2], check=True)
        partes.append(p2)
    lista = os.path.join(tmp, 'lista.txt')
    open(lista, 'w').write(''.join(f"file '{p}'\n" for p in partes))
    crua = os.path.join(tmp, 'voz_crua.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, crua], check=True)
    voz = os.path.join(tmp, 'voz.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', crua, '-af',
                    'equalizer=f=220:t=q:w=1.2:g=-3,equalizer=f=3000:t=q:w=1.4:g=3.5,'
                    'equalizer=f=9000:t=q:w=1.5:g=2,deesser=i=0.4,'
                    'acompressor=threshold=-20dB:ratio=3:attack=6:release=110:makeup=3,'
                    'alimiter=limit=0.9,apad', '-t', f'{total:.3f}', voz], check=True)
    musica = os.path.join(tmp, 'musica.wav')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'musica.py'), musica, f'{total:.2f}'], check=True,
                   stdout=subprocess.DEVNULL)
    sfx = os.path.join(tmp, 'sfx')
    subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'sfx.py'), sfx], check=True,
                   stdout=subprocess.DEVNULL)
    trans = ['whoosh', 'glitch', 'swoosh_reverso', 'whoosh']
    ev = [('boom', 0.0, 0.45), ('riser', max(0, imps[0]['ini'] - 0.85), 0.3)]
    ev += [(trans[j % len(trans)], tt - 0.2, 0.45) for j, tt in enumerate(trocas)]
    for j, im in enumerate(imps):
        ev.append(('swoosh_reverso' if j % 2 else 'whoosh', im['ini'] - 0.08, 0.3))
        vol = {'boom': 0.45, 'caixa': 0.4, 'carimbo': 0.55, 'brilho': 0.35, 'clique': 0.45, 'tique': 0.4,
               'obturador': 0.45}.get(im['som'], 0.4)
        ev.append((im['som'], im['ini'] + 0.3, vol))
        if im['som'] == 'tique':  # contagem 1..5
            ev += [('tique', im['ini'] + 0.3 + 0.12 * k, 0.3) for k in range(1, 5)]
    T = {s['id']: s['ini'] for s in segs}
    ev += [('pop', T['s03'] + 0.25, 0.3), ('clique', T['s05'] + 0.4, 0.3), ('brilho', T['s06'] + 0.3, 0.25),
           ('riser', dur_fala - 0.9, 0.25), ('whoosh', dur_fala - 0.1, 0.45), ('boom', dur_fala + 0.05, 0.4),
           ('ding', dur_fala + 0.5, 0.35)]
    ent = ['-i', voz, '-i', musica]
    fil = ['[1:a]volume=0.13,lowpass=f=9000[mus]', '[0:a]aformat=channel_layouts=stereo,asplit=2[v1][vsc]',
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
