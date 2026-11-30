#!/usr/bin/env python3
"""Detect the kick-drum beat grid of a music file with librosa.

Writes beats.json (tempo, beat times, downbeats, bar length) and beatgrid.png.
  python3 beat_grid.py sfx/music.mp3 [--start 0 --dur 40 --out .]
"""
import argparse, json, os
import numpy as np, librosa, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("src"); p.add_argument("--start", type=float, default=0.0)
p.add_argument("--dur", type=float, default=None); p.add_argument("--out", default=".")
a = p.parse_args()

y, sr = librosa.load(a.src, sr=22050, mono=True, offset=a.start, duration=a.dur)
hop = 256
# kick emphasis: onset strength restricted to the low band of the percussive part
yp = librosa.effects.percussive(y)
S = librosa.feature.melspectrogram(y=yp, sr=sr, hop_length=hop, n_mels=64, fmax=8000)
mel_f = librosa.mel_frequencies(n_mels=64, fmax=8000)
low = librosa.power_to_db(S[mel_f <= 160])
kick = np.maximum(0, np.diff(low, axis=1, prepend=low[:, :1])).mean(axis=0)
kick = kick / (kick.max() or 1)
full = librosa.onset.onset_strength(y=yp, sr=sr, hop_length=hop)
env = 0.7 * kick + 0.3 * full / (full.max() or 1)

tempo, beats = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop, units="frames", tightness=120)
tempo = float(np.atleast_1d(tempo)[0])
# snap each beat to the strongest kick transient within +-40 ms
w = int(0.04 * sr / hop)
snapped = []
for b in beats:
    lo, hi = max(0, b - w), min(len(kick), b + w + 1)
    snapped.append(lo + int(np.argmax(kick[lo:hi])))
bt = librosa.frames_to_time(np.array(snapped), sr=sr, hop_length=hop) + a.start
# downbeat phase: the 4-beat phase whose beats carry the most kick energy
strength = kick[np.array(snapped)]
phase = int(np.argmax([strength[i::4].sum() for i in range(4)])) if len(bt) >= 8 else 0
down = bt[phase::4]
period = float(np.median(np.diff(bt))) if len(bt) > 1 else 60 / tempo
jitter_ms = float(np.std(np.diff(bt)) * 1000) if len(bt) > 2 else 0.0

res = {"source": a.src, "tempo_bpm": round(60 / period, 2), "librosa_tempo": round(tempo, 2),
       "beat_period_s": round(period, 4), "bar_s": round(4 * period, 4), "interval_jitter_ms": round(jitter_ms, 1),
       "downbeat_phase": phase, "beats": [round(float(t), 4) for t in bt],
       "downbeats": [round(float(t), 4) for t in down]}
os.makedirs(a.out, exist_ok=True)
json.dump(res, open(os.path.join(a.out, "beats.json"), "w"), indent=1)

t = np.arange(len(y)) / sr + a.start
fig, ax = plt.subplots(2, 1, figsize=(14, 5), sharex=True)
ax[0].plot(t, y, lw=0.3, color="#555"); ax[0].set_title(f"{os.path.basename(a.src)}  ~{res['tempo_bpm']} BPM")
te = librosa.frames_to_time(np.arange(len(kick)), sr=sr, hop_length=hop) + a.start
ax[1].plot(te, kick, lw=0.6, color="#c2410c", label="kick onset (<160 Hz)")
for x in bt: ax[0].axvline(x, color="#2563eb", lw=0.4, alpha=.6); ax[1].axvline(x, color="#2563eb", lw=0.4, alpha=.6)
for x in down: ax[0].axvline(x, color="red", lw=1); ax[1].axvline(x, color="red", lw=1)
ax[1].legend(loc="upper right"); ax[1].set_xlabel("s (blue = beat, red = downbeat)")
plt.tight_layout(); plt.savefig(os.path.join(a.out, "beatgrid.png"), dpi=110)
print(f"tempo ~{res['tempo_bpm']} BPM, {len(bt)} beats, bar {res['bar_s']} s, interval jitter {jitter_ms:.1f} ms, "
      f"first downbeat {res['downbeats'][0] if len(down) else None} s -> {a.out}/beats.json, beatgrid.png")
