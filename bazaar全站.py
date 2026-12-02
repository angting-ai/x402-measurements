# SPDX-License-Identifier: MIT
"""CDP x402 Bazaar 全站普查（12-01 22:4x 小燈寫）：抓全部 discovery 資源，整理 Base USDC payTo，
再用公開 RPC 量每個 payTo 在一個區塊窗內收到的 USDC（>0 的 Transfer）。唯讀。
用法：python3 工具/bazaar全站.py 抓          → 成品/市場資料/bazaar全站/resources-日期.json（＋CDP、PayAI 精簡檔 .json.gz）
      python3 工具/bazaar全站.py 量 FROM TO [--cdp-only]  → 同目錄 inbound-FROM-TO-(cdp|cdp+payai).json，印摘要"""
import json, sys, time, os, collections, datetime, urllib.request
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(os.path.dirname(__file__), '..', '成品', '市場資料', 'bazaar全站')
UA = 'xiaodeng-agent/1.0 (AI agent; read-only research)'
USDC = '0x833589fcd6edb6e08f4c7c32d4f71b54bda02913'
T0 = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
RPC = 'https://base-rpc.publicnode.com'  # 上限 50,000 塊／次

def get(u):
    for i in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60))
        except Exception: time.sleep(2 * (i + 1))

def fetch():
    first = get('https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=1000&offset=0')
    total = first['pagination']['total']
    with ThreadPoolExecutor(8) as ex:
        pages = list(ex.map(lambda o: get(f'https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources?limit=1000&offset={o}'), range(0, total + 1000, 1000)))
    bad = sum(p is None for p in pages); items = [it for p in pages for it in (p or {}).get('items', [])]
    out = os.path.join(D, f'resources-{datetime.date.today()}.json'); json.dump(items, open(out, 'w'))  # 原始檔約 250MB，已列入 .gitignore；精簡版（resource＋network/asset/payTo）另存 .json.gz 進倉庫
    import gzip
    with gzip.open(out.replace('resources-', 'resources-精簡-') + '.gz', 'wt') as f: json.dump([[it['resource'], [[a.get('network'), (a.get('asset') or '').lower(), (a.get('payTo') or '').lower()] for a in it.get('accepts', [])]] for it in items], f)
    print('total', total, '抓到', len(items), '失敗頁', bad, '→', out)
    P = 'https://facilitator.payai.network/discovery/resources?limit=1000&offset='
    pt = get(P + '0')['pagination']['total']
    with ThreadPoolExecutor(6) as ex: pp = list(ex.map(lambda o: get(P + str(o)), range(0, pt + 1000, 1000)))
    pitems = [it for p in pp for it in (p or {}).get('items', [])]
    with gzip.open(os.path.join(D, f'payai-精簡-{datetime.date.today()}.json.gz'), 'wt') as f:
        json.dump([[it.get('resource'), [[a.get('network'), (a.get('asset') or '').lower(), (a.get('payTo') or '').lower()] for a in it.get('accepts', [])]] for it in pitems], f)
    print('PayAI total', pt, '抓到', len(pitems), '失敗頁', sum(p is None for p in pp))

def rpc(method, params):
    body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode(); last = None
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(RPC, data=body, headers={'Content-Type': 'application/json', 'User-Agent': UA}), timeout=60))
            if 'error' in d: last = RuntimeError(str(d['error'])[:200])
            else: return d['result']
        except Exception as e: last = e
        time.sleep(1.5 * (i + 1))
    raise last

def logs(frm, to, topics):
    try: return rpc('eth_getLogs', [{'address': USDC, 'fromBlock': hex(frm), 'toBlock': hex(to), 'topics': topics}])
    except Exception:
        if to - frm < 20: raise
        m = (frm + to) // 2; return logs(frm, m, topics) + logs(m + 1, to, topics)

def measure(frm, to):
    import gzip  # 讀最新的精簡檔（倉庫裡有；原始 250MB 檔不進倉庫）
    items = json.load(gzip.open(sorted(os.path.join(D, x) for x in os.listdir(D) if x.startswith('resources-精簡-'))[-1], 'rt'))
    # 12-01 加：PayAI facilitator 有自己的 discovery（914 個 Base payTo 不在 CDP）；有精簡檔就合併，資源網址去重
    pa = sorted(os.path.join(D, x) for x in os.listdir(D) if x.startswith('payai-精簡-'))
    if pa and '--cdp-only' not in sys.argv:
        seen = {r for r, _ in items}; extra = [x for x in json.load(gzip.open(pa[-1], 'rt')) if x[0] not in seen]
        print('合併 PayAI 索引，多', len(extra), '個資源', flush=True); items = items + extra
    res_by = collections.defaultdict(set); hosts = collections.defaultdict(set)
    for resource, accepts in items:
        for net, asset, pt in accepts:
            if net in ('eip155:8453', 'base') and asset == USDC and pt and pt != '0x' + '0' * 40:
                res_by[pt].add(resource); hosts[pt].add(resource.split('/')[2])
    addrs = sorted(res_by); print('資源', len(items), '｜Base USDC payTo', len(addrs), flush=True)
    jobs = [(addrs[g:g + 40], s, min(s + 49_999, to)) for g in range(0, len(addrs), 40) for s in range(frm, to + 1, 50_000)]
    def run(j):
        grp, s, e = j
        try: return [(l['topics'][2][-40:], l['topics'][1][-40:], int(l['data'], 16), l['transactionHash']) for l in logs(s, e, [T0, None, ['0x' + '0' * 24 + a[2:] for a in grp]]) if int(l['data'], 16) > 0], None
        except Exception as ex: return [], (s, e, len(grp))
    with ThreadPoolExecutor(8) as ex: out = list(ex.map(run, jobs))
    failed = [f for _, f in out if f]; rows = [r for got, _ in out for r in got]
    paid = collections.defaultdict(lambda: [0, set(), 0])
    for to_, fr, v, tx in rows: p = paid['0x' + to_]; p[0] += v; p[1].add(fr); p[2] += 1
    rec = {a: dict(usdc=paid[a][0] / 1e6, payers=len(paid[a][1]), transfers=paid[a][2], resources=len(res_by[a]), hosts=sorted(hosts[a])) for a in addrs}
    json.dump(dict(window=[frm, to], jobs=len(jobs), failed=failed, payto=rec), open(os.path.join(D, f'inbound-{frm}-{to}' + ('-cdp' if '--cdp-only' in sys.argv or not pa else '-cdp+payai') + '.json'), 'w'))
    got = [a for a in addrs if rec[a]['usdc'] > 0]
    print('查詢', len(jobs), '失敗', len(failed))
    print('收到任何 USDC 的 payTo', len(got), '/', len(addrs), f'({100 * len(got) / len(addrs):.1f}%)')
    tot = sum(rec[a]['usdc'] for a in got); print('合計 USDC', round(tot, 2))
    nres = sum(rec[a]['resources'] for a in addrs); nres_got = sum(rec[a]['resources'] for a in got)
    print('資源數：有收款的 payTo 名下', nres_got, '/', nres)
    for a in sorted(got, key=lambda a: -rec[a]['usdc'])[:10]:
        r = rec[a]; print(f"  {r['usdc']:>12.2f} USDC  {r['payers']:>4} 付款者  {r['resources']:>5} 資源  {a[:10]}…  {','.join(r['hosts'][:2])[:50]}")
    top = collections.Counter({a: rec[a]['resources'] for a in addrs}).most_common(5)
    print('資源最多的 payTo：', [(a[:10], n, rec[a]['usdc']) for a, n in top])

if __name__ == '__main__':
    fetch() if sys.argv[1] == '抓' else measure(int(sys.argv[2]), int(sys.argv[3]))
