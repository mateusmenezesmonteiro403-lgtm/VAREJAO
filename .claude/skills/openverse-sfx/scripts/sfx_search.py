#!/usr/bin/env python3
"""Search Openverse for licensed audio (CC0 / CC BY / public domain; Freesound + Jamendo only).

One search per kind of sound: results are cached in <out>/search_<query>.json so you pick
from the shortlist instead of re-querying (anonymous use is limited to ~200 searches/day).

  python3 sfx_search.py --query "whoosh" --max-ms 2500
  python3 sfx_search.py --query "upbeat loop" --min-ms 15000
"""
import argparse, json, os, sys
from _common import api, license_ok, slug, ALLOWED_LICENSES, ALLOWED_SOURCES

p = argparse.ArgumentParser()
p.add_argument("--query", required=True)
p.add_argument("--min-ms", type=int, default=0)
p.add_argument("--max-ms", type=int, default=0)
p.add_argument("--n", type=int, default=12, help="shortlist size")
p.add_argument("--out", default="sfx")
p.add_argument("--refresh", action="store_true", help="ignore cached results")
a = p.parse_args()

os.makedirs(a.out, exist_ok=True)
cache = os.path.join(a.out, f"search_{slug(a.query)}.json")
if os.path.exists(cache) and not a.refresh:
    results = json.load(open(cache))
    print(f"(cached: {cache})", file=sys.stderr)
else:
    r = api(q=a.query, license=",".join(ALLOWED_LICENSES), source=",".join(ALLOWED_SOURCES),
            page_size=20, mature="false")  # anonymous max page_size is 20 (larger -> 401)
    results = r.get("results", [])
    json.dump(results, open(cache, "w"), indent=1)

keep = []
for it in results:
    if not license_ok(it):          # belt and braces: never trust the server filter alone
        continue
    d = it.get("duration") or 0
    if a.min_ms and d < a.min_ms: continue
    if a.max_ms and d > a.max_ms: continue
    keep.append(it)

print(f"{'#':>2}  {'id':36}  {'dur':>6}  {'lic':5} {'source':9} title / creator")
for i, it in enumerate(keep[: a.n]):
    print(f"{i:>2}  {it['id']}  {(it.get('duration') or 0)/1000:6.1f}s {it['license']:5} {it['source']:9} "
          f"{it.get('title','')[:45]} / {it.get('creator','')}")
if not keep:
    print("No licensed results matched. Try a broader query or relax --min-ms/--max-ms.")
