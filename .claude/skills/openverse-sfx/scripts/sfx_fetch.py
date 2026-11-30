#!/usr/bin/env python3
"""Download an Openverse audio file by id and record its attribution.

Writes the file to <out>/<role>_<title>.<ext>, appends to <out>/attributions.json and
regenerates credits.txt (attribution text verbatim from Openverse).

  python3 sfx_fetch.py --id <openverse-id> --role whoosh --out sfx --credits credits.txt
"""
import argparse, json, os, sys
from _common import api, http_get, license_ok, slug

p = argparse.ArgumentParser()
p.add_argument("--id", required=True)
p.add_argument("--role", default="sfx", help="what it is used for, e.g. music, whoosh, pop")
p.add_argument("--out", default="sfx")
p.add_argument("--credits", default="credits.txt")
a = p.parse_args()

it = api(a.id + "/")
if not license_ok(it):
    sys.exit(f"REFUSED: license={it.get('license')} source={it.get('source')} is not cc0/by/pdm from freesound/jamendo")

url = it["url"]
ext = (it.get("filetype") or os.path.splitext(url.split("?")[0])[1].lstrip(".") or "mp3").lower()
os.makedirs(a.out, exist_ok=True)
path = os.path.join(a.out, f"{slug(a.role, 20)}_{slug(it.get('title'), 30)}.{ext}")
data = http_get(url, binary=True, timeout=120)
open(path, "wb").write(data)

reg_path = os.path.join(a.out, "attributions.json")
reg = json.load(open(reg_path)) if os.path.exists(reg_path) else []
reg = [r for r in reg if r["id"] != it["id"]]
reg.append({"id": it["id"], "role": a.role, "file": path, "title": it.get("title"), "creator": it.get("creator"),
            "license": it.get("license"), "license_version": it.get("license_version"),
            "license_url": it.get("license_url"), "landing": it.get("foreign_landing_url"),
            "attribution": it.get("attribution")})
json.dump(reg, open(reg_path, "w"), indent=1, ensure_ascii=False)

lines = ["AUDIO CREDITS", "All audio sourced via Openverse (https://openverse.org).", ""]
for r in reg:
    lines += [f"[{r['role']}] {os.path.basename(r['file'])}", r["attribution"] or
              f'"{r["title"]}" by {r["creator"]} ({r["license"]} {r["license_version"]}) {r["license_url"]}',
              f"Source: {r['landing']}", ""]
open(a.credits, "w").write("\n".join(lines))
print(f"saved {path} ({len(data)//1024} KB)  license={it['license']}  -> {a.credits}")
