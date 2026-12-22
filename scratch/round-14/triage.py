"""Round 14 browser triage (scratch only; not the collector).

One visit = one headless Chromium page load of a provider's public page, plus at most the few
interactions a visitor would make to get a quote. Rules (CLAUDE.md v2.3 section 1.5):
- robots.txt is read first; a disallowed page is not visited.
- the user agent is Chromium's own headless one, with the project's name and contact URL added;
  nothing removed, no stealth, navigator.webdriver untouched.
- a consent banner is answered "reject"/"necessary only" only; an accept-only banner is recorded,
  never clicked.
- a challenge page is recorded as blocked and the visit stops; nothing is retried.
- never log in, never sign up, never go past the quote step.

Writes scratch/round-14/triage/<slug>/<visit>/: page.html.gz, visit.json, and screenshot.png for failed or blocked visits only (the
visit log, with every XHR/fetch response that looked like data, truncated).

Usage: python scratch/round-14/triage.py <spec.json>
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent / "triage"
CONTACT = "PacificRemittanceObservatory/0.3-browser-triage (+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)"
PLAIN_UA = "PacificRemittanceObservatory/0.2 (+https://github.com/ryanbarclayedwards/pacific-remittance-observatory)"
CHALLENGE_TITLE = re.compile(r"just a moment|attention required|access denied|pardon our interruption|"
                             r"are you a robot|verify you are human|request unsuccessful|security check", re.I)
CHALLENGE_TEXT = re.compile(r"verify you are (a )?human|checking your browser|enable javascript and cookies to continue|"
                            r"press (&|and) hold|request unsuccessful\. incapsula|access to this page has been denied", re.I)
CHALLENGE_FRAMES = re.compile(r"challenges\.cloudflare\.com|hcaptcha\.com|google\.com/recaptcha|captcha-delivery\.com|"
                              r"px-captcha|perimeterx|geo\.captcha|_Incapsula_Resource\?SWJIYLWA", re.I)
REJECT = re.compile(r"^\s*(reject( all)?( cookies)?|decline( all)?|necessary (cookies )?only|only (strictly )?necessary"
                    r"( cookies)?|use necessary cookies only|refuse( all)?|deny( all)?)\s*$", re.I)
ACCEPT = re.compile(r"^\s*(accept( all)?( cookies)?|allow( all)?( cookies)?|i accept|agree|ok(ay)?|got it)\s*$", re.I)

_robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}


def robots_for(url: str):
    host = "{0.scheme}://{0.netloc}".format(urlsplit(url))
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = httpx.get(host + "/robots.txt", headers={"User-Agent": PLAIN_UA}, timeout=20, follow_redirects=True)
            if r.status_code >= 400:
                rp.parse([])  # no robots.txt: everything allowed
                rp._note = f"HTTP {r.status_code}"
            else:
                rp.parse(r.text.splitlines())
                rp._note = "read"
        except Exception as e:  # unreadable: record, treat as unknown
            rp = None
            _robots[host + "#err"] = str(e)
        _robots[host] = rp
    return _robots[host]


def allowed(url: str) -> str:
    rp = robots_for(url)
    if rp is None:
        return "unknown (robots.txt unreadable)"
    ok = rp.can_fetch("PacificRemittanceObservatory", url) and rp.can_fetch("*", url)
    return "allowed" if ok else "DISALLOWED"


def consent(page, log):
    """Answer a consent banner with reject/necessary-only, never accept."""
    buttons = page.locator("button, a[role=button], [role=button], input[type=button]")
    texts = []
    for i in range(min(buttons.count(), 200)):
        b = buttons.nth(i)
        try:
            if not b.is_visible():
                continue
            t = (b.inner_text(timeout=500) or b.get_attribute("value") or "").strip()
        except Exception:
            continue
        texts.append(t)
        if REJECT.match(t):
            b.click(timeout=3000)
            log["consent"] = f"clicked {t!r}"
            page.wait_for_timeout(1500)
            return
    accept_only = [t for t in texts if ACCEPT.match(t)]
    log["consent"] = f"accept-only button(s) seen, not clicked: {accept_only}" if accept_only else "no banner button seen"


NOTES: list = []


def _reg(host):
    parts = (host or "").split(".")
    if len(parts) > 2 and parts[-2] in ("com", "co", "org", "net", "gov") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


SENSITIVE = re.compile(r'"(latitude|longitude|city|ipAddress)"|geo_location|ianaTimezone|screenResolution|fingerprint', re.I)


def scrub(log):
    """Keep bodies only from the provider's own domain, and never one holding location or telemetry."""
    own = _reg(urlsplit(log.get("final_url") or log["url"]).hostname)
    for r in log["responses"]:
        third = _reg(urlsplit(r["url"]).hostname) != own
        for k in ("body", "post_data"):
            if r.get(k) and (third or SENSITIVE.search(r[k])):
                r[k] = "[not kept: third-party, location or telemetry]"


def challenged(page, main_status):
    try:
        title = page.title()
        body = page.inner_text("body", timeout=3000)[:5000]
    except Exception:
        title, body = "", ""
    # A challenge counts only when it is shown. reCAPTCHA's invisible badge (size=invisible) and a
    # bot-management script tag are recorded as notes for the report, not as a block.
    all_frames = [f.url for f in page.frames if CHALLENGE_FRAMES.search(f.url or "")]
    frames = [u for u in all_frames if "size=invisible" not in u]
    html = page.content()
    NOTES.clear()
    if all_frames and not frames:
        NOTES.append(f"invisible challenge widget present, nothing shown: {all_frames[0][:80]}")
    reasons = []
    if CHALLENGE_TITLE.search(title):
        reasons.append(f"title {title!r}")
    if CHALLENGE_TEXT.search(body):
        reasons.append("challenge wording in page text")
    if frames:
        reasons.append(f"challenge frame {frames[0][:80]}")
    if CHALLENGE_FRAMES.search(html) and not all_frames:
        NOTES.append("bot-management script referenced in page; nothing shown")
    if main_status in (403, 429, 503):
        reasons.append(f"main document HTTP {main_status}")
    return reasons


def visit(slug: str, name: str, url: str, actions: list | None = None, wait_ms: int = 6000):
    started = datetime.now(timezone.utc)
    out = ROOT / slug / started.strftime("%Y%m%dT%H%M%SZ")
    log = {"provider": name, "slug": slug, "url": url, "started_utc": started.isoformat(timespec="seconds"),
           "robots_page": allowed(url), "actions": actions or [], "steps": [], "responses": []}
    if log["robots_page"] == "DISALLOWED":
        log["result"] = "not visited: robots.txt disallows the page"
        out.mkdir(parents=True, exist_ok=True)
        (out / "visit.json").write_text(json.dumps(log, indent=1))
        return log
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ua = browser.new_page().evaluate("navigator.userAgent")  # Chromium's own UA, unchanged
        ctx = browser.new_context(user_agent=f"{ua} {CONTACT}", viewport={"width": 1280, "height": 900},
                                  locale="en-AU", timezone_id="UTC")  # UTC: never the machine's own zone
        page = ctx.new_page()
        log.update(browser=f"chromium {browser.version}", playwright="1.66.1", user_agent=f"{ua} {CONTACT}")

        def on_response(resp):
            req = resp.request
            if req.resource_type not in ("xhr", "fetch", "document"):
                return
            ct = (resp.headers.get("content-type") or "").lower()
            entry = {"url": resp.url[:500], "status": resp.status, "type": req.resource_type, "method": req.method,
                     "content_type": ct[:80], "robots": allowed(resp.url) if req.resource_type != "document" else None}
            if any(k in ct for k in ("json", "text/plain", "javascript")) and req.resource_type != "document":
                try:
                    body = resp.text()
                    entry["bytes"] = len(body)
                    entry["body"] = body[:200_000]
                except Exception as e:
                    entry["body_error"] = str(e)[:200]
            if req.method == "POST":
                entry["post_data"] = (req.post_data or "")[:2000]
            if req.resource_type != "document":
                try:  # header NAMES only: values may be session identifiers and are not archived
                    entry["request_header_names"] = sorted(req.all_headers().keys())
                except Exception:
                    pass
            log["responses"].append(entry)

        page.on("response", on_response)
        t0 = time.monotonic()
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            main_status = resp.status if resp else None
            log["main_status"] = main_status
            try:
                page.wait_for_load_state("networkidle", timeout=20_000)
            except PWTimeout:
                log["steps"].append("networkidle not reached in 20 s")
            log["final_url"] = page.url
            reasons = challenged(page, main_status)
            log["notes"] = list(NOTES)
            if reasons:
                log["result"] = "BLOCKED: " + "; ".join(reasons)
            else:
                consent(page, log)
                for a in actions or []:
                    kind, arg = next(iter(a.items()))
                    try:
                        if kind == "click":
                            page.locator(arg).first.click(timeout=8000)
                        elif kind == "fill":
                            page.locator(arg[0]).first.fill(arg[1], timeout=8000)
                        elif kind == "type":
                            loc = page.locator(arg[0]).first
                            loc.click(timeout=8000)
                            loc.press_sequentially(arg[1], delay=80)
                        elif kind == "select":
                            page.locator(arg[0]).first.select_option(arg[1], timeout=8000)
                        elif kind == "press":
                            page.locator(arg[0]).first.press(arg[1], timeout=8000)
                        elif kind == "goto":  # a link on the same site, as a visitor would follow it
                            if allowed(arg) == "DISALLOWED":
                                raise RuntimeError("robots.txt disallows " + arg)
                            page.goto(arg, wait_until="domcontentloaded", timeout=45_000)
                            try:
                                page.wait_for_load_state("networkidle", timeout=15_000)
                            except PWTimeout:
                                pass
                            reasons = challenged(page, None)
                            if reasons:
                                raise RuntimeError("BLOCKED: " + "; ".join(reasons))
                        elif kind == "keys":  # type into whatever field the page has focused
                            page.keyboard.type(arg, delay=80)
                        elif kind == "wait":
                            page.wait_for_timeout(int(arg))
                        log["steps"].append(f"ok {kind} {arg}")
                    except Exception as e:
                        log["steps"].append(f"FAILED {kind} {arg}: {str(e).splitlines()[0][:160]}")
                    page.wait_for_timeout(1500)
                page.wait_for_timeout(wait_ms)
                reasons = challenged(page, None)
                log["result"] = ("BLOCKED after interaction: " + "; ".join(reasons)) if reasons else "page read"
        except Exception as e:
            log["result"] = f"ERROR: {str(e).splitlines()[0][:200]}"
        log["seconds"] = round(time.monotonic() - t0, 1)
        out.mkdir(parents=True, exist_ok=True)
        try:
            html = page.content()
            (out / "page.html.gz").write_bytes(gzip.compress(html.encode()))
            log["html_bytes"] = len(html)
            log["title"] = page.title()
            log["text_excerpt"] = page.inner_text("body", timeout=3000)[:6000]
            if not str(log.get("result", "")).startswith("page read"):  # screenshots for failed or blocked visits only
                page.screenshot(path=str(out / "screenshot.png"), full_page=False)
        except Exception as e:
            log["capture_error"] = str(e)[:200]
        browser.close()
    scrub(log)
    (out / "visit.json").write_text(json.dumps(log, indent=1))
    print(f"{slug}: {log.get('result')} | {log.get('final_url', url)} | {log.get('seconds')} s | "
          f"{len(log['responses'])} responses | -> {out.relative_to(ROOT.parent.parent.parent)}")
    return log


if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())
    for s in spec:
        visit(**s)
        time.sleep(5)
