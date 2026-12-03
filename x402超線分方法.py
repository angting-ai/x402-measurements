"""x402 超線賣家每條上架路由「分 GET／POST」各讀一次（12-03 11:5x 小燈寫，回 x402#3803 minia2auk 7366770925：
要逐路由、逐方法報可讀性，因為 GET 讀得到不代表買家付錢的 POST 讀得到）。
和 工具/x402超線全路由.py 同一批路由（每家最多 N 條），但 GET 和 POST 分開記；也記 402 標頭線長（讀得到時）。
用法：python3 工具/x402超線分方法.py <超線收入.json> <resources-精簡.json.gz> <輸出.json> [N]"""
import sys, json, gzip, asyncio, collections
import aiohttp
src, resf, out = sys.argv[1:4]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 60
S = json.load(open(src)); R = json.load(gzip.open(resf))
bad = [r for r in S['rows'] if r['status'] != 'OK402']
by = collections.defaultdict(list)
for url, acc in R:
    for net, asset, payto in acc:
        if net == 'eip155:8453': by[payto.lower()].append(url)
async def one(s, m, u):
    try:
        async with s.request(m, u, json={} if m == 'POST' else None, timeout=aiohttp.ClientTimeout(total=15)) as r:
            return 'OK402' if r.status == 402 else f'HTTP{r.status}'
    except aiohttp.ClientResponseError as e:
        return 'TOOBIG' if 'more than' in str(e.message) else f'ERR{e.status}'
    except Exception as e: return type(e).__name__
async def probe(s, sem, u):
    async with sem: return (await one(s, 'GET', u), await one(s, 'POST', u))
async def main():
    sem = asyncio.Semaphore(6); rows = []
    async with aiohttp.ClientSession() as s:
        for b in bad:
            urls = sorted(set(by.get(b['payto'].lower(), [])))
            step = max(1, len(urls) // N); pick = urls[::step][:N]
            st = await asyncio.gather(*[probe(s, sem, u) for u in pick])
            c = collections.Counter(f'GET={g} POST={p}' for g, p in st)
            rows.append(dict(payto=b['payto'], usdc=round(b['usdc'], 2), listed=len(urls), probed=len(pick), counts=dict(c),
                             per_url=[dict(url=u, GET=g, POST=p) for u, (g, p) in zip(pick, st)]))
            print(b['payto'][:10], round(b['usdc'], 2), '上架', len(urls), '打', len(pick), dict(c))
    json.dump(dict(window=S['window'], rows=rows), open(out, 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
