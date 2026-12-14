"""Round 11 evidence helper (copied from Round 10) (copied from Round 8 triage.py, output path changed) (evidence only; not part of the collector).

    python -m scratch.round-09.triage  (not importable by that name -- run as a script:)
    python scratch/round-10/triage.py <slug> <url> [<url> ...]

For every URL: check robots.txt first (rules for our User-Agent token, ClaudeBot and "*"; if
any disallows the path, the URL is NOT fetched and the refusal is recorded), then one plain GET
with the collector's honest User-Agent, no cookies carried between requests, no retries. Saves
the response body and headers under scratch/round-10/triage/<slug>/ with its sha256, flags any
known bot-challenge marker (collect.archive.detect_challenge), and appends a line to
scratch/round-10/triage/log.tsv. At least 3 seconds between requests to the same host.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from collect.archive import USER_AGENT, detect_challenge  # noqa: E402

OUT = ROOT / "scratch" / "round-11" / "triage"
UA_TOKENS = ["PacificRemittanceObservatory", "ClaudeBot", "*"]
_last_hit: dict[str, float] = {}
_robots: dict[str, tuple[urllib.robotparser.RobotFileParser | None, str]] = {}


def _wait(host: str) -> None:
    gap = time.time() - _last_hit.get(host, 0)
    if gap < 3:
        time.sleep(3 - gap)
    _last_hit[host] = time.time()


def _get(client: httpx.Client, url: str) -> httpx.Response | Exception:
    _wait(urlsplit(url).netloc)
    try:
        return client.get(url)
    except Exception as exc:  # noqa: BLE001
        return exc


def robots_for(client: httpx.Client, url: str, slug_dir: Path):
    parts = urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if base in _robots:
        return _robots[base]
    r = _get(client, base + "/robots.txt")
    if isinstance(r, Exception):
        _robots[base] = (None, f"robots.txt fetch failed: {type(r).__name__}: {r}")
    elif r.status_code >= 400:
        _robots[base] = (None, f"robots.txt HTTP {r.status_code} (treated as no restrictions)")
        (slug_dir / f"robots-{parts.netloc}.txt").write_bytes(r.content)
    else:
        (slug_dir / f"robots-{parts.netloc}.txt").write_bytes(r.content)
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(r.text.splitlines())
        _robots[base] = (rp, f"robots.txt HTTP {r.status_code}, {len(r.content)} bytes")
    return _robots[base]


def fetch(slug: str, url: str, client: httpx.Client) -> dict:
    slug_dir = OUT / slug
    slug_dir.mkdir(parents=True, exist_ok=True)
    rp, rnote = robots_for(client, url, slug_dir)
    rec = {"slug": slug, "url": url, "at": datetime.now(timezone.utc).isoformat(), "robots": rnote}
    if rp is not None:
        blocked = [t for t in UA_TOKENS if not rp.can_fetch(t, url)]
        if blocked:
            rec.update(result="NOT FETCHED: robots.txt disallows", disallowed_for=blocked)
            return rec
    r = _get(client, url)
    if isinstance(r, Exception):
        rec.update(result=f"connection error: {type(r).__name__}: {r}")
        return rec
    sha = hashlib.sha256(r.content).hexdigest()
    n = len(list(slug_dir.glob("*.body")))
    stem = f"{n:02d}-{sha[:12]}"
    (slug_dir / f"{stem}.body").write_bytes(r.content)
    (slug_dir / f"{stem}.meta.json").write_text(json.dumps(
        {"url": url, "final_url": str(r.url), "status": r.status_code, "headers": dict(r.headers),
         "sha256": sha, "fetched_at": rec["at"], "user_agent": USER_AGENT}, indent=1))
    try:
        challenge = detect_challenge(r.text)
    except Exception:  # noqa: BLE001
        challenge = None
    rec.update(result=f"HTTP {r.status_code}", bytes=len(r.content), sha256=sha, file=f"{slug}/{stem}.body",
               content_type=r.headers.get("content-type", ""), challenge=challenge, final_url=str(r.url))
    return rec


def main(argv: list[str]) -> int:
    slug, urls = argv[0], argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30, follow_redirects=True) as client:
        for url in urls:
            rec = fetch(slug, url, client)
            with (OUT / "log.tsv").open("a") as f:
                f.write(json.dumps(rec) + "\n")
            print(f"{slug}\t{rec['result']}\t{rec.get('bytes', '')}\t{rec.get('challenge') or ''}\t{url}\t[{rec['robots']}]"
                  + (f"\tdisallowed_for={rec.get('disallowed_for')}" if rec.get("disallowed_for") else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
