#!/usr/bin/env python3
"""Aumenta a resolução de quadros com Real-ESRGAN General x4v3 (ONNX, CPU), em blocos de 128 px.

Uso: python upscale.py modelo.onnx pasta_entrada pasta_saida [largura_final]
Processa todos os PNG da pasta de entrada (pula os que já existem na saída).
"""
import glob
import os
import sys

import numpy as np
import onnxruntime as ort
from PIL import Image

T, PAD = 128, 12  # bloco e sobreposição (cada lado)


def upscale(sess, img):
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255.0
    h, w, _ = a.shape
    passo = T - 2 * PAD
    ny, nx = -(-h // passo), -(-w // passo)
    # borda refletida para os blocos das extremidades
    ap = np.pad(a, ((PAD, ny * passo - h + PAD), (PAD, nx * passo - w + PAD), (0, 0)), mode='reflect')
    out = np.zeros((ny * passo * 4, nx * passo * 4, 3), np.float32)
    blocos, pos = [], []
    for j in range(ny):
        for i in range(nx):
            blocos.append(ap[j * passo:j * passo + T, i * passo:i * passo + T].transpose(2, 0, 1))
            pos.append((j, i))
    nome = sess.get_inputs()[0].name
    for b, (j, i) in zip(blocos, pos):
        r = sess.run(None, {nome: b[None]})[0][0].transpose(1, 2, 0)
        out[j * passo * 4:(j + 1) * passo * 4, i * passo * 4:(i + 1) * passo * 4] = \
            r[PAD * 4:PAD * 4 + passo * 4, PAD * 4:PAD * 4 + passo * 4]
    out = np.clip(out[:h * 4, :w * 4], 0, 1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8))


def main():
    modelo, ent, sai = sys.argv[1:4]
    larg = int(sys.argv[4]) if len(sys.argv) > 4 else None
    os.makedirs(sai, exist_ok=True)
    so = ort.SessionOptions()
    so.intra_op_num_threads = os.cpu_count()
    sess = ort.InferenceSession(modelo, so, providers=['CPUExecutionProvider'])
    arquivos = sorted(glob.glob(os.path.join(ent, '*.png')))
    for k, f in enumerate(arquivos):
        destino = os.path.join(sai, os.path.basename(f))
        if os.path.exists(destino):
            continue
        im = upscale(sess, Image.open(f))
        if larg:
            im = im.resize((larg, round(im.height * larg / im.width)), Image.LANCZOS)
        im.save(destino, compress_level=1)
        if k % 50 == 0:
            print(f'{k}/{len(arquivos)}', flush=True)
    print('ok')


if __name__ == '__main__':
    main()
