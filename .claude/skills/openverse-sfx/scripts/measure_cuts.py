#!/usr/bin/env python3
"""Find visual cut times in a video by per-frame mean abs pixel difference. usage: measure_cuts.py video [thresh]"""
import subprocess, sys, json, numpy as np
v = sys.argv[1]; th = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
fps = eval(subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip())
raw = subprocess.run(["ffmpeg","-v","error","-i",v,"-vf","scale=108:192,format=gray","-f","rawvideo","-"],capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, 192, 108).astype(np.float32)
d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))
cuts, last = [], -1
for i in np.flatnonzero(d > th):
    if i - last > 3: cuts.append({"t": round((i + 1) / fps, 3), "diff": round(float(d[i]), 1)})
    last = i
print(json.dumps(cuts))
