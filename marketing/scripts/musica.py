#!/usr/bin/env python3
"""Trilha original sintetizada (batida animada, 100 BPM) para vídeos do Varejão.

Uso: python3 musica.py saida.wav duracao_seg
Composição própria: bumbo, palmas, chimbal, baixo e acordes em Lá menor (Am-F-C-G).
"""
import sys
import wave

import numpy as np

SR = 48000
BPM = 100
BEAT = 60 / BPM


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def clap():
    n = int(0.25 * SR)
    r = np.random.default_rng(3).standard_normal(n)
    r = np.convolve(r, [1, -0.9], 'same')
    e = np.zeros(n)
    for o in (0, 0.012, 0.024):
        i = int(o * SR)
        e[i:] += np.exp(-np.arange(n - i) / SR / 0.05)
    return r * e * 0.5


def hat(aberto=False):
    n = int((0.18 if aberto else 0.05) * SR)
    r = np.random.default_rng(4).standard_normal(n)
    r = np.diff(np.concatenate([[0], r]))
    return r * env(n, 0.001, 0.06 if aberto else 0.015) * 0.25


def nota(freq, dur, tipo='baixo'):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if tipo == 'baixo':
        x = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * 2 * freq * t)
        return x * env(n, 0.005, dur * 0.8) * 0.6
    # acorde/pad: dente de serra suave
    x = sum(np.sin(2 * np.pi * freq * k * t) / k for k in range(1, 6))
    return x * env(n, 0.02, dur * 0.6) * 0.12


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


def trilha(dur):
    n = int(dur * SR) + SR
    mix = np.zeros(n)

    def put(x, t):
        i = int(t * SR)
        j = min(n, i + len(x))
        if j > i:
            mix[i:j] += x[:j - i]

    acordes = [(57, [69, 72, 76]), (53, [69, 72, 77]), (48, [67, 72, 76]), (55, [67, 71, 74])]  # Am F C G
    k, c, h, ho = kick(), clap(), hat(), hat(True)
    compasso = 4 * BEAT
    t = 0.0
    idx = 0
    while t < dur:
        raiz, acorde = acordes[idx % 4]
        for b in range(4):
            tb = t + b * BEAT
            put(k * 0.9, tb)
            if b in (1, 3):
                put(c, tb)
            put(h, tb + BEAT / 2)
            put(ho if b == 3 else h, tb + BEAT * 0.75 if b == 3 else tb)
            # baixo em colcheias com oitava
            put(nota(mtof(raiz - 12), BEAT * 0.45), tb)
            put(nota(mtof(raiz), BEAT * 0.4), tb + BEAT / 2)
        for m in acorde:
            put(nota(mtof(m), compasso * 0.95, 'pad'), t)
        t += compasso
        idx += 1
    mix = mix[:int(dur * SR)]
    # fade in/out
    f = int(0.4 * SR)
    mix[:f] *= np.linspace(0, 1, f)
    mix[-f * 2:] *= np.linspace(1, 0, f * 2)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.8


if __name__ == '__main__':
    saida, dur = sys.argv[1], float(sys.argv[2])
    x = trilha(dur)
    st = np.stack([x, x], 1)
    with wave.open(saida, 'w') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    print(saida)
