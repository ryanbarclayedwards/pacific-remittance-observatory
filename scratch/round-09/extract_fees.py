"""Round 9: pull every sentence mentioning a fee from saved OrbitRemit bodies (evidence aid only)."""
import glob, json, re, sys, html
out = []
for meta in sorted(glob.glob('triage/orbitremit/*.meta.json')):
    m = json.load(open(meta)); body = meta.replace('.meta.json', '.body')
    raw = open(body, encoding='utf-8', errors='replace').read()
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', raw, re.S)
    txt = raw + '\n' + ''.join(chunks).encode().decode('unicode_escape', errors='ignore').encode('latin-1', errors='ignore').decode('utf-8', errors='ignore')
    txt = re.sub(r'<[^>]+>', ' ', txt)
    sents = set()
    for s in re.split(r'(?<=[.!?])\s+|"[,\]}]', txt):
        s = html.unescape(s).strip(' "{}[],')
        if re.search(r'\bfees?\b|\$\s?\d', s, re.I) and 15 < len(s) < 400 and 'sx' not in s and 'http' not in s:
            sents.add(re.sub(r'\s+', ' ', s))
    out.append(f"## {m['url']} -> {m['final_url']} HTTP {m['status']} sha256 {m['sha256']}")
    out += sorted(sents) + ['']
open('orbitremit-fee-statements.txt', 'w').write('\n'.join(out))
