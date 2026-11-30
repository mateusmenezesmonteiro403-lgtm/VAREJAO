"""Shared helpers for the openverse-sfx scripts."""
import json, os, re, ssl, subprocess, urllib.parse, urllib.request

API = "https://api.openverse.org/v1/audio/"
ALLOWED_LICENSES = ("cc0", "by", "pdm")
ALLOWED_SOURCES = ("freesound", "jamendo")
UA = "openverse-sfx/1.0 (video sound design script)"


def _ctx():
    ca = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    return ssl.create_default_context(cafile=ca) if ca and os.path.exists(ca) else ssl.create_default_context()


def http_get(url, binary=False, timeout=60, tries=5):
    import time, urllib.error
    headers = {"User-Agent": UA}
    if os.environ.get("OPENVERSE_TOKEN") and url.startswith(API):
        headers["Authorization"] = "Bearer " + os.environ["OPENVERSE_TOKEN"]
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout, context=_ctx()) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503) or k == tries - 1:
                raise
            wait = min(90, int(e.headers.get("Retry-After") or 5 * 2 ** k)) + 1
            print(f"HTTP {e.code}, retrying in {wait}s ...", file=__import__("sys").stderr)
            time.sleep(wait)


def api(path="", **params):
    q = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    return http_get(API + path + ("?" + q if q else ""))


def license_ok(item):
    return item.get("license") in ALLOWED_LICENSES and item.get("source") in ALLOWED_SOURCES


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", (s or "audio").lower()).strip("-")[:n] or "audio"


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def ebur128(path, extra_filter=None):
    """Integrated loudness (LUFS) and true peak (dBTP) measured by ffmpeg's ebur128."""
    af = (extra_filter + "," if extra_filter else "") + "ebur128=peak=true"
    out = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-map", "0:a:0", "-af", af, "-f", "null", "-"]).stderr
    summ = out[out.rfind("Summary:"):]
    I = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summ)
    P = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ)
    f = lambda m: float("-inf") if (not m or m.group(1) == "-inf") else float(m.group(1))
    return {"lufs": f(I), "true_peak": f(P)}
