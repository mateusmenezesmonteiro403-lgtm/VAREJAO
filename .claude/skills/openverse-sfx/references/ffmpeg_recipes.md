# FFmpeg recipes for openverse-sfx

All layers should first be normalized with `scripts/sfx_normalize.py` (48 kHz stereo WAV).

## Place one-shots at exact times and mix over music

```bash
# music.wav = -20 LUFS bed, whoosh.wav / pop.wav = -3 dBTP one-shots
ffmpeg -y -i video.mp4 -i music.wav -i whoosh.wav -i pop.wav -filter_complex "
 [1:a]atrim=0:DUR,afade=t=out:st=DUR-1.5:d=1.5[m];
 [2:a]adelay=4098|4098,volume=-6dB[w1];
 [2:a]adelay=8104|8104,volume=-6dB[w2];
 [3:a]adelay=104|104,volume=-4dB[p1];
 [m][w1][w2][p1]amix=inputs=4:normalize=0:dropout_transition=0[mix];
 [mix]loudnorm=I=-16:TP=-5:LRA=11,alimiter=limit=0.6:level=false,aresample=48000[out]" \
 -map 0:v -map "[out]" -c:v copy -c:a aac -b:a 192k -shortest final.mp4
```

- `adelay` takes milliseconds per channel (`ms|ms`). One input label can only be used once: use `asplit=N` to reuse a one-shot several times (`[2:a]asplit=2[wa][wb]`).
- `amix ... normalize=0` keeps the levels you set (otherwise amix divides by input count).
- Re-encode video (`-c:v libx264 -crf 18 -pix_fmt yuv420p -r 30`) if the source is webm/VP8.

## Two-pass loudnorm (more exact -16 LUFS)

```bash
ffmpeg -i mix.wav -af loudnorm=I=-16:TP=-5:LRA=11:print_format=json -f null - 2> pass1.txt
# read measured_I, measured_TP, measured_LRA, measured_thresh, target_offset from pass1.txt
ffmpeg -i mix.wav -af loudnorm=I=-16:TP=-5:LRA=11:measured_I=..:measured_TP=..:measured_LRA=..:measured_thresh=..:offset=..:linear=true out.wav
```

## Duck music under voiceover (sidechain)

```bash
[music][vo]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[ducked]
# then amix [ducked][vo][sfx...]  (split vo with asplit so it is used twice)
```

## Measure

```bash
ffmpeg -i final.mp4 -map 0:a -af ebur128=peak=true -f null -    # Integrated + true peak (Summary)
ffmpeg -ss 4.1 -i final.mp4 -frames:v 1 cue.jpg                 # frame at a cue
ffmpeg -i final.mp4 -filter_complex showwavespic=s=1600x300 -frames:v 1 wave.png
```

True peak target is <= -4 dBTP: if loudnorm alone overshoots after AAC encoding, lower `TP` or the alimiter `limit` (0.6 ≈ -4.4 dBFS).
