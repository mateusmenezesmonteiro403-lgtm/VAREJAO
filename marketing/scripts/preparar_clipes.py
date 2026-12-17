#!/usr/bin/env python3
"""Prepara clipes 4K verticais para o render_institucional_v3: extrai os quadros do trecho usado
(1620x2880, folga para punch-in sem perder nitidez) e calcula a máscara da pessoa (MODNet 576x1024),
mantendo só a maior mancha (tira pedaços soltos de carro que o modelo confunde).

Uso: preparar_clipes.py <plano.json> <pasta_trabalho> <modnet.onnx>
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

PW, PH = 1620, 2880


def maior_mancha(a):
    from scipy import ndimage
    lab, n = ndimage.label(a > 0.5)
    if n <= 1:
        return a
    tam = ndimage.sum(np.ones_like(a), lab, range(1, n + 1))
    keep = lab == (np.argmax(tam) + 1)
    keep = ndimage.binary_dilation(keep, iterations=6)
    return a * keep


def main():
    plano = json.load(open(sys.argv[1], encoding='utf-8'))
    trab, modelo = sys.argv[2], sys.argv[3]
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    sess = ort.InferenceSession(modelo, so, providers=['CPUExecutionProvider'])
    for c in plano['clipes']:
        pasta = os.path.join(trab, 'quadros', c['id'])
        os.makedirs(pasta, exist_ok=True)
        if not os.path.exists(os.path.join(pasta, '00000.jpg')):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(c['ini']), '-i', c['fonte'],
                            '-t', f"{c['fim'] - c['ini']:.3f}", '-vf', f'scale={PW}:{PH}:flags=lanczos,fps=30',
                            '-q:v', '2', '-start_number', '0', os.path.join(pasta, '%05d.jpg')], check=True)
        mp = os.path.join(trab, 'mascaras', c['id'])
        os.makedirs(mp, exist_ok=True)
        fs = sorted(f for f in os.listdir(pasta) if f.endswith('.jpg'))
        for f in fs:
            alvo = os.path.join(mp, f.replace('.jpg', '.png'))
            if os.path.exists(alvo):
                continue
            im = Image.open(os.path.join(pasta, f)).convert('RGB')
            x = (np.asarray(im.resize((576, 1024), Image.BILINEAR)).astype(np.float32) / 255 - 0.5) / 0.5
            o = sess.run(None, {'input': x.transpose(2, 0, 1)[None]})[0][0, 0]
            o = maior_mancha(np.clip(o, 0, 1))
            Image.fromarray((o * 255).astype(np.uint8)).save(alvo)
        print(c['id'], len(fs), flush=True)


if __name__ == '__main__':
    main()
