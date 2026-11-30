#!/usr/bin/env python3
"""Verify an exported MP4 by measurement.

Checks integrated loudness (target -16 LUFS +-1), true peak (<= -4 dBTP), A/V duration match,
and for each --cue: the strongest audio transient near the cue (offset in ms) plus a frame grab.
Writes <out>/waveform.png, <out>/cues.png, <out>/cue_<t>.jpg and <out>/report.json.

  python3 verify_mix.py final.mp4 --cue 2.40 --cue 5.10 --out verify
"""
import argparse, json, os, sys
import numpy as np, librosa, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from _common import ebur128, run

p = argparse.ArgumentParser()
p.add_argument("video"); p.add_argument("--cue", type=float, action="append", default=[])
p.add_argument("--target", type=float, default=-16.0); p.add_argument("--tol", type=float, default=1.0)
p.add_argument("--max-tp", type=float, default=-4.0); p.add_argument("--max-offset-ms", type=float, default=40)
p.add_argument("--out", default="verify")
a = p.parse_args()
os.makedirs(a.out, exist_ok=True)

probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", a.video]).stdout)
st = {s["codec_type"]: s for s in probe["streams"]}
if "audio" not in st: sys.exit("FAIL: no audio stream in " + a.video)
vdur, adur = float(st["video"].get("duration", 0)), float(st["audio"].get("duration", 0))

m = ebur128(a.video)
wav = os.path.join(a.out, "_mix.wav")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, "-map", "0:a:0", "-ac", "1", "-ar", "22050", wav])
y, sr = librosa.load(wav, sr=22050); os.remove(wav)
hop = 128
env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
te = librosa.frames_to_time(np.arange(len(env)), sr=sr, hop_length=hop)

cues = []
for c in a.cue:
    sel = (te >= c - 0.12) & (te <= c + 0.15)
    if not sel.any(): continue
    i = np.flatnonzero(sel)[np.argmax(env[sel])]
    off = (te[i] - c) * 1000
    ctx = env[(te >= c - 1) & (te <= c + 1)]
    prom = float(env[i] / (np.median(ctx) + 1e-9))
    jpg = os.path.join(a.out, f"cue_{c:06.2f}.jpg")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{c:.3f}", "-i", a.video, "-frames:v", "1", "-q:v", "3", jpg])
    cues.append({"cue": c, "onset_at": round(float(te[i]), 3), "offset_ms": round(off, 1),
                 "prominence": round(prom, 1), "frame": jpg, "ok": abs(off) <= a.max_offset_ms})

t = np.arange(len(y)) / sr
fig, ax = plt.subplots(figsize=(14, 3.2))
ax.plot(t, y, lw=0.3, color="#444")
for c in cues: ax.axvline(c["cue"], color="red", lw=0.8)
ax.set_title(f"{os.path.basename(a.video)}  I={m['lufs']:.1f} LUFS  TP={m['true_peak']:.1f} dBTP  (red = cues)")
ax.set_xlim(0, t[-1]); ax.set_ylim(-1, 1); plt.tight_layout(); plt.savefig(os.path.join(a.out, "waveform.png"), dpi=110)
if cues:
    n = len(cues); cols = min(n, 4); rows = (n + cols - 1) // cols
    fig, axs = plt.subplots(rows, cols, figsize=(3.6 * cols, 2.4 * rows), squeeze=False)
    for k, c in enumerate(cues):
        x = axs[k // cols][k % cols]; s = (te >= c["cue"] - .4) & (te <= c["cue"] + .4)
        x.plot((te[s] - c["cue"]) * 1000, env[s], color="#c2410c", lw=.8); x.axvline(0, color="red", lw=.8)
        x.set_title(f"cue {c['cue']:.2f}s  {c['offset_ms']:+.0f} ms", fontsize=9); x.tick_params(labelsize=7)
    for k in range(n, rows * cols): axs[k // cols][k % cols].axis("off")
    plt.tight_layout(); plt.savefig(os.path.join(a.out, "cues.png"), dpi=100)

checks = {"loudness": abs(m["lufs"] - a.target) <= a.tol, "true_peak": m["true_peak"] <= a.max_tp,
          "av_duration": abs(vdur - adur) <= 0.1, "cues": all(c["ok"] for c in cues)}
rep = {"file": a.video, "integrated_lufs": m["lufs"], "true_peak_dbtp": m["true_peak"], "video_s": vdur,
       "audio_s": adur, "cues": cues, "checks": checks, "pass": all(checks.values())}
json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1)
print(f"Integrated {m['lufs']:.1f} LUFS (target {a.target}±{a.tol})  {'OK' if checks['loudness'] else 'FAIL'}")
print(f"True peak  {m['true_peak']:.1f} dBTP (max {a.max_tp})      {'OK' if checks['true_peak'] else 'FAIL'}")
print(f"Duration   video {vdur:.2f}s / audio {adur:.2f}s        {'OK' if checks['av_duration'] else 'FAIL'}")
for c in cues:
    print(f"  cue {c['cue']:7.2f}s  transient at {c['onset_at']:.3f}s  offset {c['offset_ms']:+6.1f} ms  "
          f"prominence x{c['prominence']}  {'OK' if c['ok'] else 'FAIL'}")
print("PASS" if rep["pass"] else "FAIL", "->", a.out)
