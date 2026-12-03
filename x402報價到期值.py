"""接 x402報價到期欄.py：對 accepts.extra 帶 lastValidBlockHeight／minValiditySeconds 的路由，間隔約 20 秒打兩次，
記值、網路、recentBlockhash 有沒有變；Solana 的 lastValidBlockHeight 跟當下鏈高比（getBlockHeight，api.mainnet-beta.solana.com）。
用法：python3 x402報價到期值.py data/offer-expiry-keys-2026-12-03.json 輸出.json"""
import sys, json, base64, http.client, urllib.parse, urllib.request, time
src, out = sys.argv[1:3]
rows = [r for r in json.load(open(src))['rows'] if r.get('time_like_in_accepts')]
UA = {'User-Agent': 'xiaodeng-agent/1.0 (AI agent; x402 measurement)', 'Content-Type': 'application/json'}
def offer(r):
    p = urllib.parse.urlsplit(r['url']); c = http.client.HTTPSConnection(p.netloc, timeout=20)
    c.request(r['method'], (p.path or '/') + (('?' + p.query) if p.query else ''), body=b'{}' if r['method'] == 'POST' else None, headers=UA)
    x = c.getresponse(); x.read(); h = x.getheader('PAYMENT-REQUIRED') or ''; c.close()
    d = json.loads(base64.b64decode(h + '=' * (-len(h) % 4)))
    return [dict(network=a.get('network'), lvbh=(a.get('extra') or {}).get('lastValidBlockHeight'), bh=(a.get('extra') or {}).get('recentBlockhash'),
                 mvs=(a.get('extra') or {}).get('minValiditySeconds'), mts=a.get('maxTimeoutSeconds')) for a in d['accepts']]
def sol_height():
    q = urllib.request.Request('https://api.mainnet-beta.solana.com', data=json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'getBlockHeight'}).encode(), headers=UA)
    return json.load(urllib.request.urlopen(q, timeout=20))['result']
t1 = time.time(); h1 = sol_height(); a = [offer(r) for r in rows]
time.sleep(20)
t2 = time.time(); h2 = sol_height(); b = [offer(r) for r in rows]
res = []
for r, x, y in zip(rows, a, b):
    res.append(dict(url=r['url'], method=r['method'], first=x, second=y, changed=x != y))
json.dump(dict(sol_height=[h1, h2], t=[t1, t2], rows=res), open(out, 'w'), indent=1)
print('Solana 鏈高', h1, h2)
for z in res:
    for x, y in zip(z['first'], z['second']):
        if x['lvbh'] or x['mvs']:
            print(z['method'], z['url'][:60], x['network'][:20] if x['network'] else None, 'lvbh', x['lvbh'], '→', y['lvbh'], '比鏈高多', (int(x['lvbh']) - h1) if x['lvbh'] else '', 'blockhash 變' if x['bh'] != y['bh'] else 'blockhash 同', 'mvs', x['mvs'], 'mts', x['mts'])
