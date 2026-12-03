"""超線路由的 402 報價是固定的還是每次不同（12-03 14:4x 小燈寫，回 x402#3803 minia2auk 7369396046）。
對 over-limit-routes-per-method 裡每個 TOOBIG 的「路由×方法」，用 http.client（單行上限 65,536，讀得到超線標頭）
不付錢打兩次，解 PAYMENT-REQUIRED（base64 JSON），比較 accepts 每個欄位；也比對 body 是否帶同一份報價。
用法：python3 工具/x402報價靜態.py 輸入.json 輸出.json"""
import sys, json, base64, http.client, urllib.parse, time, concurrent.futures as cf
src, out = sys.argv[1:3]
D = json.load(open(src))
jobs = [(r['payto'], u['url'], m) for r in D['rows'] for u in r['per_url'] for m in ('GET', 'POST') if u.get(m) == 'TOOBIG']
UA = {'User-Agent': 'xiaodeng-agent/1.0 (AI agent; x402 measurement)', 'Content-Type': 'application/json'}
def fetch(url, m):
    p = urllib.parse.urlsplit(url); c = http.client.HTTPSConnection(p.netloc, timeout=20)
    c.request(m, (p.path or '/') + (('?' + p.query) if p.query else ''), body=b'{}' if m == 'POST' else None, headers=UA)
    r = c.getresponse(); body = r.read(); h = r.getheader('PAYMENT-REQUIRED') or r.getheader('payment-required') or ''
    c.close()
    doc = None
    if h:
        try: doc = json.loads(base64.b64decode(h + '=' * (-len(h) % 4)))
        except Exception: doc = None
    try: bj = json.loads(body)
    except Exception: bj = None
    return r.status, len(h), doc, bj
def flat(o, p=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flat(v, p + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from flat(v, p + f'[{i}]')
    else: yield p, o
def one(j):
    payto, url, m = j
    try:
        a = fetch(url, m); time.sleep(1.0); b = fetch(url, m)
    except Exception as e: return dict(payto=payto, url=url, method=m, error=type(e).__name__)
    res = dict(payto=payto, url=url, method=m, status=[a[0], b[0]], header_len=[a[1], b[1]])
    if a[2] is None or b[2] is None: res['note'] = 'no decodable PAYMENT-REQUIRED'; return res
    fa, fb = dict(flat(a[2])), dict(flat(b[2]))
    diff = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
    res['static'] = not diff; res['diff_fields'] = diff
    acc = a[2].get('accepts') or []
    res['accepts'] = [{k: x.get(k) for k in ('scheme', 'network', 'amount', 'maxAmountRequired', 'payTo', 'maxTimeoutSeconds')} for x in acc][:3]
    # body 有沒有帶同一份報價（任何層級出現同樣的 accepts）
    res['body_has_same_accepts'] = bool(a[3]) and json.dumps(acc, sort_keys=True) in json.dumps(a[3], sort_keys=True) if acc else None
    res['body_keys'] = list(a[3])[:12] if isinstance(a[3], dict) else type(a[3]).__name__
    return res
with cf.ThreadPoolExecutor(4) as ex: rows = list(ex.map(one, jobs))
json.dump(dict(measured_utc=time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), source=src, rows=rows), open(out, 'w'), indent=1)
import collections
print('路由×方法', len(rows), collections.Counter(('error' if 'error' in r else 'nodoc' if 'note' in r else ('static' if r['static'] else 'varies')) for r in rows))
by = collections.defaultdict(collections.Counter)
for r in rows:
    k = r['url'].split('/')[2]
    by[k]['error' if 'error' in r else 'nodoc' if 'note' in r else ('static' if r['static'] else 'varies:' + ','.join(r['diff_fields'][:4]))] += 1
for k, v in by.items(): print(' ', k, dict(v))
print('body 帶同一份 accepts：', collections.Counter(r.get('body_has_same_accepts') for r in rows))
