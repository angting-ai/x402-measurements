"""超線賣家的「每一條」上架路由是不是都讀不到（12-03 09:4x 小燈寫，回 x402#3803 minia2auk 的提醒：
只打一個代表資源只能證明「有一條讀不到」，11.1% 是上限）。
做法：超線收入-*.json 裡 status 不是 OK402 的賣家，從 Bazaar 全站資源表（12-01）找出它 payTo 的全部資源，
每家最多打 N 條（預設 60，平均抽樣），用 aiohttp 預設設定（預設 UA，跟買家一樣）GET 再 POST，記 402 讀不讀得到。
用法：python3 工具/x402超線全路由.py <超線收入.json> <resources-精簡.json.gz> <輸出.json> [N]"""
import sys, json, gzip, asyncio, collections
import aiohttp
src, resf, out = sys.argv[1:4]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 60
S = json.load(open(src)); R = json.load(gzip.open(resf))
bad = [r for r in S['rows'] if r['status'] != 'OK402']
by = collections.defaultdict(list)
for url, acc in R:
    for net, asset, payto in acc:
        if net == 'eip155:8453': by[payto.lower()].append(url)
async def probe(s, sem, u):
    async with sem:
        res = None
        for m in ('GET', 'POST'):
            try:
                async with s.request(m, u, json={} if m == 'POST' else None, timeout=aiohttp.ClientTimeout(total=15)) as r:
                    if r.status == 402: return 'OK402'
                    res = res or f'HTTP{r.status}'
            except aiohttp.ClientResponseError as e:
                if 'more than' in str(e.message): return 'TOOBIG'
                res = res or f'ERR{e.status}'
            except Exception as e: res = res or type(e).__name__
        return res
async def main():
    sem = asyncio.Semaphore(6); outrows = []
    async with aiohttp.ClientSession() as s:
        for b in bad:
            urls = sorted(set(by.get(b['payto'].lower(), [])))
            step = max(1, len(urls) // N); pick = urls[::step][:N]
            st = await asyncio.gather(*[probe(s, sem, u) for u in pick])
            c = collections.Counter(st)
            outrows.append(dict(payto=b['payto'], usdc=round(b['usdc'], 2), payers=b['payers'], rep_url=b['url'], listed=len(urls), probed=len(pick), counts=dict(c),
                                examples={k: [u for u, x in zip(pick, st) if x == k][:2] for k in c}))
            print(b['payto'][:10], round(b['usdc'], 2), '上架', len(urls), '打', len(pick), dict(c))
    json.dump(dict(window=S['window'], rows=outrows), open(out, 'w'), ensure_ascii=False, indent=1)
asyncio.run(main())
