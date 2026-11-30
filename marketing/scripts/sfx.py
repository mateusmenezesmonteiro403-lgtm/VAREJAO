#!/usr/bin/env python3
"""Efeitos sonoros sintetizados (originais, sem direitos de terceiros).

Uso: python3 marketing/scripts/sfx.py <pasta_saida>
Gera: whoosh.wav, pop.wav, ding.wav, alerta.wav, impacto.wav (48 kHz, mono)
"""
import os
import sys
import wave

import numpy as np

SR = 48000


def salvar(nome, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
    with wave.open(nome, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def env(n, ataque, queda):
    t = np.linspace(0, 1, n)
    a = np.clip(t / ataque, 0, 1)
    return a * np.exp(-np.maximum(t - ataque, 0) / queda)


def whoosh(dur=0.45):
    n = int(SR * dur)
    ruido = np.random.default_rng(1).standard_normal(n)
    # filtro passa-banda com centro subindo (varredura)
    saida = np.zeros(n)
    f = np.linspace(400, 3500, n)
    y1 = y2 = 0.0
    for i in range(n):
        w0 = 2 * np.pi * f[i] / SR
        r = 0.97
        y = ruido[i] + 2 * r * np.cos(w0) * y1 - r * r * y2
        y2, y1 = y1, y
        saida[i] = y
    t = np.linspace(0, 1, n)
    return saida * np.sin(np.pi * t) ** 2


def pop(dur=0.09):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 250
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.03, 0.25)


def ding(dur=1.2):
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * 1318.5 * k * t) for k, a in [(1, 1), (2, .35), (3, .15), (4.2, .08)])
    x += 0.6 * np.sin(2 * np.pi * 1760 * t) * (t > 0.09)
    return x * env(n, 0.005, 0.22)


def alerta(dur=0.35):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = np.where(t < dur / 2, 880, 660)
    return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 * env(n, 0.02, 0.6)


def impacto(dur=0.5):
    n = int(SR * dur)
    t = np.arange(n) / SR
    grave = np.sin(2 * np.pi * (60 + 80 * np.exp(-t * 25)) * t) * np.exp(-t * 8)
    ruido = np.random.default_rng(2).standard_normal(n) * np.exp(-t * 40) * 0.4
    return grave + ruido


if __name__ == '__main__':
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    for nome, fn in [('whoosh', whoosh), ('pop', pop), ('ding', ding), ('alerta', alerta), ('impacto', impacto)]:
        salvar(os.path.join(pasta, nome + '.wav'), fn())
        print(nome)
