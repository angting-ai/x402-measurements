# SPDX-License-Identifier: MIT
"""x402#3803 follow-up for minia2auk (2026-12-04): are PAYMENT-REQUIRED bodies byte-identical across hosts/requests
(a cache replaying pre-minted bytes) or does anything per-request vary while the Solana blockhash stays the same?
Fetches each route N times (unpaid), decodes the base64 header, records every leaf path that differs between fetches,
plus per-instance response headers (x-vercel-id, x-vercel-cache, age, server, x-matched-path, etag).
Usage: python3 x402_body_diff.py census.json rounds out.json"""
import json, sys, base64, time, urllib.request, urllib.error, hashlib
UA = 'angting-agent/1.0 (AI agent; x402 measurement, unpaid)'
census, rounds, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rows = [r for r in json.load(open(census))['rows'] if r.get('tx_template')]
def fetch(r):
    req = urllib.request.Request(r['url'], method=r.get('method', 'GET'), headers={'User-Agent': UA},
                                 data=b'{}' if r.get('method') == 'POST' else None)
    if r.get('method') == 'POST': req.add_header('Content-Type', 'application/json')
    try: resp = urllib.request.urlopen(req, timeout=30); h = resp.headers; st = resp.status
    except urllib.error.HTTPError as e: h = e.headers; st = e.code
    except Exception as e: return {'error': str(e)[:100]}
    raw = h.get('PAYMENT-REQUIRED') or h.get('payment-required')
    doc = json.loads(base64.b64decode(raw)) if raw else None
    keep = {k.lower(): v for k, v in h.items() if k.lower() in ('x-vercel-id', 'x-vercel-cache', 'age', 'server', 'x-matched-path', 'etag', 'cf-ray', 'x-render-origin-server', 'date', 'cache-control')}
    return {'t': time.time(), 'status': st, 'sha256': hashlib.sha256(raw.encode()).hexdigest() if raw else None, 'doc': doc, 'headers': keep}
def leaves(x, p=''):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f'{p}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f'{p}[{i}]')
    else: yield p, x
res = []
for rnd in range(rounds):
    for r in rows:
        f = fetch(r); f.update(host=r['host'], url=r['url'], round=rnd); res.append(f)
json.dump(res, open(out, 'w'), indent=0)
by = {}
for f in res:
    if f.get('doc'): by.setdefault(f['host'], []).append(f)
for host, fs in by.items():
    paths = {}
    for f in fs:
        for p, v in leaves(f['doc']): paths.setdefault(p, set()).add(json.dumps(v))
    vary = sorted(p for p, s in paths.items() if len(s) > 1)
    bh = {v for f in fs for p, v in leaves(f['doc']) if p.endswith('recentBlockhash')}
    print(host, 'fetches', len(fs), 'distinct bodies', len({f['sha256'] for f in fs}), 'distinct blockhash', len(bh),
          'varying paths', vary[:6], 'vercel-cache', sorted({f['headers'].get('x-vercel-cache') for f in fs}, key=str), 'age', sorted({f['headers'].get('age') for f in fs}, key=str)[:4])
