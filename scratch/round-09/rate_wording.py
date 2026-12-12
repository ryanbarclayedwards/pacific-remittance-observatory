"""Round 9: every sentence about promotional/standard rates and new/returning customers, from
archived OrbitRemit converter payloads and the saved promo-rates page (evidence aid only)."""
import gzip, glob, json, re, html, sys
KW = re.compile(r'promo|standard rate|new customer|existing customer|returning|first transfer|first \$500|effective rate|blended', re.I)
def text_of(raw):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', raw, re.S)
    t = raw + ''.join(chunks).encode().decode('unicode_escape', 'ignore').encode('latin-1', 'ignore').decode('utf-8', 'ignore')
    t = re.sub(r'<[^>]+>', ' ', t)
    return {re.sub(r'\s+', ' ', html.unescape(s)).strip(' "{}[],\\') for s in re.split(r'(?<=[.!?])\s+|"[,\]}]', t)}
out = []
paths = sys.argv[1:]
for p in paths:
    raw = gzip.open(p, 'rt', errors='replace').read() if p.endswith('.gz') else open(p, errors='replace').read()
    if p.endswith('.json.gz'):
        try: raw = json.loads(raw).get('body', raw)
        except Exception: pass
    out.append(f'## {p}')
    out += sorted(s for s in text_of(raw) if KW.search(s) and 10 < len(s) < 500 and 'sx' not in s and 'http' not in s)
    out.append('')
open('scratch/round-09/orbitremit-rate-wording.txt', 'w').write('\n'.join(out))
