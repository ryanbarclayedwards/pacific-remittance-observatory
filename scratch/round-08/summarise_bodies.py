"""Round 8 triage: summarise a saved body -- rate statements, candidate data endpoints, scripts."""
import json, re, sys, glob, html
for f in sys.argv[1:]:
    b = open(f, encoding="utf-8", errors="replace").read()
    m = json.load(open(f.replace(".body", ".meta.json")))
    print(f"== {m['url']} -> {m['status']} {len(b)}b")
    rates = sorted(set(re.findall(r'1\s*(?:AUD|NZD)\s*=\s*[\d.,]+\s*(?:FJD|TOP|WST|VUV)', html.unescape(b))))
    print("   rate statements:", rates[:6])
    eps = sorted(set(re.findall(r'["\'`](https?://[^"\'`\s]*(?:/api/|/gateway/|/v[1-4]/|quote|pricing|price|comparison|rates?\b|/fx)[^"\'`\s]*)["\'`]', b, re.I)))
    eps += sorted(set(re.findall(r'["\'`](/(?:api|gateway|v[1-4])/[^"\'`\s]{3,})["\'`]', b)))
    print("   endpoint-like:", [e[:140] for e in eps][:25])
    print("   scripts:", len(re.findall(r'<script[^>]+src=', b)), "| inline JSON blobs:", len(re.findall(r'<script[^>]*type="application/(?:ld\+)?json"', b)))
