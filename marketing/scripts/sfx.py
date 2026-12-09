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


def riser(dur=0.9):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 200 * (12 ** (t / dur))
    tom = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4
    ruido = np.random.default_rng(5).standard_normal(n) * 0.5
    return (tom + ruido * (t / dur)) * (t / dur) ** 2


def swoosh_reverso(dur=0.5):
    return whoosh(dur)[::-1] * np.linspace(0.3, 1, int(SR * dur))


def clique(dur=0.05):
    n = int(SR * dur)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.random.default_rng(6).standard_normal(n)) * np.exp(-t * 160)


def caixa_registradora(dur=1.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = np.zeros(n)
    # "ká": batida metálica + "tching": sino brilhante
    x[:int(0.08 * SR)] += clique(0.08)[:int(0.08 * SR)] * 1.2
    i = int(0.1 * SR)
    tt = t[: n - i]
    sino = sum(a * np.sin(2 * np.pi * f * tt) for f, a in ((2093, 1), (2637, .6), (3136, .4), (4186, .25)))
    x[i:] += sino * np.exp(-tt * 4) * 0.7
    return x


def obturador(dur=0.18):
    n = int(SR * dur)
    r = np.random.default_rng(7).standard_normal(n)
    t = np.arange(n) / SR
    e = np.exp(-t * 90) + 0.8 * np.exp(-np.maximum(t - 0.07, 0) * 120) * (t > 0.07)
    return r * e


def glitch(dur=0.3):
    n = int(SR * dur)
    rng = np.random.default_rng(8)
    x = np.zeros(n)
    for _ in range(8):
        a = rng.integers(0, n - 800)
        b = a + rng.integers(300, 1500)
        f = rng.choice([180, 360, 720, 1440])
        tt = np.arange(b - a) / SR
        x[a:b] += np.sign(np.sin(2 * np.pi * f * tt)) * 0.5
    return x * np.linspace(1, 0.4, n)


def carimbo(dur=0.4):
    n = int(SR * dur)
    t = np.arange(n) / SR
    grave = np.sin(2 * np.pi * (90 + 120 * np.exp(-t * 40)) * t) * np.exp(-t * 14)
    madeira = np.random.default_rng(9).standard_normal(n) * np.exp(-t * 60) * 0.7
    return grave + madeira


def brilho(dur=0.8):
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = np.zeros(n)
    rng = np.random.default_rng(10)
    for k in range(9):
        i = int(k * 0.06 * SR)
        f = rng.choice([2637, 3136, 3520, 3951, 4699])
        tt = t[: n - i]
        x[i:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 12) * 0.4
    return x


def boom(dur=1.4):
    n = int(SR * dur)
    t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * (35 + 60 * np.exp(-t * 6)) * t) * np.exp(-t * 2.2)
    ruido = np.random.default_rng(11).standard_normal(n) * np.exp(-t * 25) * 0.5
    return sub + ruido


def tique(dur=0.06):
    n = int(SR * dur)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1600 * t) * np.exp(-t * 120)


def sirene(dur=1.6):
    """Sirene de dois tons (estilo viatura), com leve vibrato e entrada/saída suaves."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = np.where((t * 2.6) % 1 < 0.5, 960, 770) * (1 + 0.004 * np.sin(2 * np.pi * 6 * t))
    fase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(fase) + 0.35 * np.sin(2 * fase) + 0.15 * np.sin(3 * fase)
    a = np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.35, 0, 1)
    return x * a


if __name__ == '__main__':
    pasta = sys.argv[1]
    os.makedirs(pasta, exist_ok=True)
    for nome, fn in [('whoosh', whoosh), ('pop', pop), ('ding', ding), ('alerta', alerta), ('impacto', impacto),
                     ('riser', riser), ('swoosh_reverso', swoosh_reverso), ('clique', clique),
                     ('caixa', caixa_registradora), ('obturador', obturador), ('glitch', glitch),
                     ('carimbo', carimbo), ('brilho', brilho), ('boom', boom), ('tique', tique), ('sirene', sirene)]:
        salvar(os.path.join(pasta, nome + '.wav'), fn())
        print(nome)
