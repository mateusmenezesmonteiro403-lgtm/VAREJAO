---
name: openverse-sfx
description: 'Add a licensed soundtrack to any video for $0 with beat-matched music, Openverse sound effects, -16 LUFS mastering, and FFmpeg verification. Searches 5.2M free CC0/CC-BY/public-domain audio files (no API key), aligns cuts to the kick-drum beat grid with librosa, peak-normalizes SFX one-shots, verifies the exported MP4 with ebur128 and cue frame grabs, and auto-writes credits.txt.
Trigger when the user says "add sound to this video", "add music to my video", "add sound effects", "find free SFX", "sound design this clip", "my video needs audio", "add audio to my ad", "coloca som nesse vídeo", "coloca música", "coloca efeitos sonoros".'
author: farizanjum
version: 1.0.0
---

# openverse-sfx: Free Licensed Sound Design for Video, Verified by Measurement

You cannot hear. Every decision in this skill is made by measurement (librosa, ffmpeg ebur128, waveform plots) and verified on the exported file - never by feel, and never tell the user it sounds good. Hand them a short list of timestamps to check with headphones instead.

All audio comes from Openverse (https://api.openverse.org): 5.2M free audio files, no API key, $0. Never synthesize music or sound effects in code - no sine-wave beeps, no noise bursts. Use real licensed recordings only.

Only work on a video the user provides or explicitly asks for. Do not touch the website (index.html) for this skill.

`S=.claude/skills/openverse-sfx/scripts` below. Run the scripts from the video's working folder.

---

## Critical Rules

1. License filter is mandatory. Only use Openverse results with license=cc0,by,pdm and source=freesound,jamendo. `$S/sfx_search.py` and `$S/sfx_fetch.py` enforce this - do not bypass them.
2. One search per kind of sound. Anonymous Openverse use is rate limited (100/min burst, 1000/day, possibly shared with other users of the same IP). Search once per sound kind and pick from the cached shortlist (`sfx/search_<query>.json`).
3. credits.txt is not optional. CC BY audio is only legal to use with credit. `$S/sfx_fetch.py` writes every downloaded file's attribution verbatim into credits.txt.
4. Prerequisites first. If missing, install ffmpeg and `pip install librosa matplotlib numpy scipy`.
5. Measure the exported MP4, never the pre-export WAV.

## Environment notes (learned)

- Network hosts needed: `api.openverse.org`, `cdn.freesound.org`, `prod-1.storage.jamendo.com` (already allowed in the VAREJAO cloud environment).
- Anonymous `page_size` max is 20; larger returns HTTP 401. The scripts already use 20 and retry 429s honouring Retry-After.

---

## Workflow

### Step 1 - Music
Use a track the user gave you, or search Openverse for one:
`python3 $S/sfx_search.py --query "upbeat loop" --min-ms 15000`

Download it: `python3 $S/sfx_fetch.py --id <id> --role music --out sfx --credits credits.txt`.
If unsure between candidates, fetch 2 and pick by measurement (steady beat grid, not brick-walled).

### Step 2 - Beat Grid
`python3 $S/beat_grid.py sfx/<music_file>` writes beats.json (tempo, beats, downbeats) and beatgrid.png. Look at the PNG.

### Step 3 - Put Big Moves on the Beat
Align scene cuts, titles and animations with beats.json downbeats (or offset the music so its downbeats land on existing cuts).
Measure where the cuts really are: `python3 $S/measure_cuts.py video.mp4 [threshold]` (frame-difference; scdet misses subtle UI cuts).

### Step 4 - One Ready-Made SFX per Cut and Big Move
Use the project's existing sound library first. Otherwise, search for:
- Whoosh for movement.
- Pop for appearing elements.
- Click for clicks.
- Typing sounds for typing.

Search with `--max-ms 2500` for one-shots and download with `$S/sfx_fetch.py --role whoosh` etc.

### Step 5 - Mix with the Right Hierarchy

- Voiceover is the loudest layer.
- Music drops while someone talks (sidechain / volume automation).
- Sound effects sit above the music.
- Normalize every layer by measurement with `$S/sfx_normalize.py`:
  - SFX one-shots peak-normalized to -3 dBTP: `--peak -3 --max-len 1.5`
  - Music bed to -20 LUFS: `--lufs -20 [--start s --max-len s]`
- Target -16 LUFS integrated and true peak below -4 dBFS on the exported MP4.
- Read references/ffmpeg_recipes.md before writing FFmpeg commands.

### Step 6 - Verify the Export

`python3 $S/verify_mix.py final.mp4 --cue <t1> --cue <t2> --out verify`

Checks loudness, true peak, A/V duration, and each cue's transient offset (<= 40 ms) with frame grabs; writes waveform.png, cues.png, report.json. Look at the images.

Give the user 5 timestamps to check with headphones and the path to credits.txt.

Never claim that the audio sounds good without human listening.

---

## Scripts

- scripts/sfx_search.py: Openverse search and license filtering (cached per query).
- scripts/sfx_fetch.py: Downloads audio and records attribution in sfx/attributions.json + credits.txt.
- scripts/sfx_normalize.py: Normalizes SFX (peak) or music (LUFS) by ebur128 measurement.
- scripts/beat_grid.py: Detects the kick-drum beat grid, writes beats.json and beatgrid.png.
- scripts/measure_cuts.py: Measures visual cut times in a video.
- scripts/verify_mix.py: Verifies the exported MP4.

## References

- references/ffmpeg_recipes.md
