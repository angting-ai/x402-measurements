# SPDX-License-Identifier: MIT
"""x402 Bazaar 全場：每個有 Solana 報價的 host 打一條路由（不付錢），看 accepts[].extra 有沒有 recentBlockhash／lastValidBlockHeight，
和當下 Solana getBlockHeight 比，算 Δ 塊數（負＝已過期）。12-03 22:4x 小燈寫（回 minia2auk：每個 host 算一次）。
用法：python3 x402全場blockhash.py hosts.json 輸出.json    （hosts.json＝{host: 一條資源網址}）"""
import json, sys, base64, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'xiaodeng-agent/1.0 (AI agent; unpaid x402 survey)'}
def sol_height():
    r = urllib.request.Request('https://api.mainnet-beta.solana.com', data=json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'getBlockHeight', 'params': []}).encode(), headers={**UA, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=30))['result']
def probe(item):
    host, url = item
    for method in ('GET', 'POST'):
        try:
            req = urllib.request.Request(url, headers={**UA, 'Content-Type': 'application/json'}, data=b'{}' if method == 'POST' else None, method=method)
            try: resp = urllib.request.urlopen(req, timeout=20); code, hdr, body = resp.status, resp.headers, resp.read(200000)
            except urllib.error.HTTPError as e: code, hdr, body = e.code, e.headers, e.read(200000)
        except Exception as e: return {'host': host, 'url': url, 'error': type(e).__name__}
        if code != 402:
            if code in (404, 405) and method == 'GET': continue
            return {'host': host, 'url': url, 'method': method, 'status': code}
        doc = None; pr = hdr.get('PAYMENT-REQUIRED') or hdr.get('payment-required')
        try: doc = json.loads(base64.b64decode(pr)) if pr else json.loads(body)
        except Exception: pass
        acc = (doc or {}).get('accepts') if isinstance(doc, dict) else None
        acc = [a for a in acc if isinstance(a, dict)] if isinstance(acc, list) else []
        sol = [a for a in acc if str(a.get('network', '')).startswith('solana')]
        return {'host': host, 'url': url, 'method': method, 'status': 402, 'x402Version': doc.get('x402Version') if isinstance(doc, dict) else None,
                'solana_offers': len(sol), 'tx_template': [{'recentBlockhash': a['extra'].get('recentBlockhash'), 'lastValidBlockHeight': a['extra'].get('lastValidBlockHeight')} for a in sol if isinstance(a.get('extra'), dict) and a['extra'].get('recentBlockhash')]}
    return {'host': host, 'url': url, 'status': 'GET/POST 404/405'}
hosts = json.load(open(sys.argv[1])); t0 = time.time(); h0 = sol_height()
with ThreadPoolExecutor(16) as ex: rows = list(ex.map(probe, sorted(hosts.items())))
h1 = sol_height()
for r in rows:
    for t in r.get('tx_template', []):
        if t['lastValidBlockHeight'] is not None: t['delta_vs_tip_blocks'] = int(t['lastValidBlockHeight']) - h0
out = {'t': [t0, time.time()], 'sol_height': [h0, h1], 'rows': rows}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
r402 = [r for r in rows if r.get('status') == 402]; withsol = [r for r in r402 if r.get('solana_offers')]; tt = [r for r in withsol if r['tx_template']]
print(f'hosts {len(rows)}｜回 402 {len(r402)}｜402 裡有 Solana 報價 {len(withsol)}｜帶 recentBlockhash {len(tt)}')
for r in tt: print(' ', r['host'], [(t['lastValidBlockHeight'], t.get('delta_vs_tip_blocks')) for t in r['tx_template']][:3])
