#!/usr/bin/env python3
"""Normalize a layer by measurement (ffmpeg ebur128), output 48 kHz stereo WAV.

One-shot SFX:  trim leading silence, short fade-out, peak-normalize to -3 dBTP
  python3 sfx_normalize.py in.mp3 out.wav --peak -3 [--max-len 1.5]
Music bed:     gain to -20 LUFS integrated (true peak reported)
  python3 sfx_normalize.py in.mp3 out.wav --lufs -20 [--start 12.0 --max-len 30]
"""
import argparse, sys
from _common import ebur128, run

p = argparse.ArgumentParser()
p.add_argument("src"); p.add_argument("dst")
g = p.add_mutually_exclusive_group(required=True)
g.add_argument("--peak", type=float, help="target true peak dBTP (one-shots)")
g.add_argument("--lufs", type=float, help="target integrated LUFS (music bed)")
p.add_argument("--start", type=float, default=0.0, help="seconds to skip in source")
p.add_argument("--max-len", type=float, default=0.0, help="cut to this length (s)")
p.add_argument("--fade", type=float, default=0.05, help="fade-out length (s)")
a = p.parse_args()

pre = []
if a.peak is not None:   # one-shot: start exactly at the transient
    pre.append("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0")
if a.max_len:
    pre.append(f"atrim=0:{a.max_len}")
    pre.append(f"afade=t=out:st={max(0, a.max_len - a.fade)}:d={a.fade}")
pre.append("aformat=sample_rates=48000:channel_layouts=stereo")
chain = ",".join(pre)
tmp = a.dst + ".tmp.wav"
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + (["-ss", str(a.start)] if a.start else []) + \
      ["-i", a.src, "-af", chain, "-c:a", "pcm_s24le", tmp]
r = run(cmd)
if r.returncode: sys.exit(r.stderr)

m = ebur128(tmp)
gain = (a.peak - m["true_peak"]) if a.peak is not None else (a.lufs - m["lufs"])
r = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB",
         "-c:a", "pcm_s24le", a.dst])
if r.returncode: sys.exit(r.stderr)
run(["rm", "-f", tmp])
after = ebur128(a.dst)
print(f"{a.dst}: before I={m['lufs']:.1f} LUFS TP={m['true_peak']:.1f} dBTP | gain {gain:+.1f} dB | "
      f"after I={after['lufs']:.1f} LUFS TP={after['true_peak']:.1f} dBTP")
if a.lufs is not None and after["true_peak"] > -1.0:
    print("WARNING: music true peak above -1 dBTP after gain; the final limiter will catch it.")
