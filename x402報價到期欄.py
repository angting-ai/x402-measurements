"""x402 超線路由的報價裡有沒有「報價到期」類欄位（12-03 19:5x 小燈寫，回 x402#3803 minia2auk 7373155841 第 3 點）。
對 offer-static-2026-12-03.json 的每個「路由×方法」，不付錢打一次，解 PAYMENT-REQUIRED（base64 JSON），
列出所有欄位路徑，找名稱像到期／有效期限的（expir、valid、deadline、until、before、after、ttl、issued、nonce），分 accepts 內外。
用法：python3 x402報價到期欄.py data/offer-static-2026-12-03.json 輸出.json"""
import sys, json, re, base64, http.client, urllib.parse, collections, concurrent.futures as cf
src, out = sys.argv[1:3]
rows = json.load(open(src))['rows']
UA = {'User-Agent': 'xiaodeng-agent/1.0 (AI agent; x402 measurement)', 'Content-Type': 'application/json'}
PAT = re.compile(r'expir|valid|deadline|until|before|after|ttl|issued|nonce', re.I)
def keys(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield p + '.' + k; yield from keys(v, p + '.' + k)
    elif isinstance(o, list):
        for v in o: yield from keys(v, p + '[]')
def one(r):
    p = urllib.parse.urlsplit(r['url']); c = http.client.HTTPSConnection(p.netloc, timeout=20)
    try:
        c.request(r['method'], (p.path or '/') + (('?' + p.query) if p.query else ''), body=b'{}' if r['method'] == 'POST' else None, headers=UA)
        x = c.getresponse(); x.read(); h = x.getheader('PAYMENT-REQUIRED') or ''; st = x.status
    except Exception as e: return dict(url=r['url'], method=r['method'], error=str(e)[:80])
    finally: c.close()
    try: doc = json.loads(base64.b64decode(h + '=' * (-len(h) % 4)))
    except Exception: return dict(url=r['url'], method=r['method'], status=st, note='no decodable PAYMENT-REQUIRED')
    ks = sorted(set(keys(doc)))
    return dict(url=r['url'], method=r['method'], status=st, x402Version=doc.get('x402Version'),
                accepts_keys=sorted({k for k in ks if k.startswith('.accepts')}),
                time_like_in_accepts=[k for k in ks if k.startswith('.accepts') and PAT.search(k.rsplit('.', 1)[-1])],
                time_like_outside=[k for k in ks if not k.startswith('.accepts') and PAT.search(k.rsplit('.', 1)[-1])])
with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(one, rows))
ok = [x for x in res if 'accepts_keys' in x]
c_in = collections.Counter(k for x in ok for k in x['time_like_in_accepts']); c_out = collections.Counter(k for x in ok for k in x['time_like_outside'])
summ = dict(routes=len(rows), decoded=len(ok), with_time_like_key_in_accepts=sum(1 for x in ok if x['time_like_in_accepts']),
            with_time_like_key_outside_accepts=sum(1 for x in ok if x['time_like_outside']), keys_in_accepts=dict(c_in), keys_outside=dict(c_out),
            accepts_key_union=sorted({k for x in ok for k in x['accepts_keys']}))
json.dump(dict(summary=summ, rows=res), open(out, 'w'), indent=1)
print(json.dumps(summ, indent=1))
