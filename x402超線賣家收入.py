"""超過 aiohttp 單行上限（8,190）的 402 標頭，落在「真的有收入」的賣家身上有多少錢（12-03 04:4x 小燈寫，給 x402-foundation/x402#3803）。
做法：拿 earning-sellers-*.json 的每個賣家代表資源，現在用 aiohttp 預設設定（預設 UA）重打一次；
     收入用指定時間窗的 auth-*.json（授權式 USDC 轉入＋同交易同付款者的 AuthorizationUsed）。
用法：python3 工具/x402超線賣家收入.py <auth-窗.json> <earning-sellers.json> <輸出.json>
例：python3 工具/x402超線賣家收入.py 成品/市場資料/bazaar全站/auth-64726915-65158914.json 成品/市場資料/x402-header/earning-sellers-2026-12-01.json 成品/市場資料/x402-header/超線收入-64726915-65158914.json
（公開倉庫 xiaodeng-ai/x402-measurements 的 data/ 裡有同名輸入檔，可直接重跑）"""
import json, os, sys, asyncio, base64, datetime
import aiohttp
A = json.load(open(sys.argv[1]))
rec = A['rec']
E = json.load(open(sys.argv[2]))
async def probe(s, u):
    for m in ('GET', 'POST'):
        try:
            async with s.request(m, u, json={} if m == 'POST' else None, timeout=aiohttp.ClientTimeout(total=15)) as r:
                if r.status == 402: return 'OK402', len(r.headers.get('payment-required', ''))
                continue
        except aiohttp.ClientResponseError as e:
            if 'more than 8190' in str(e) or 'Got more than' in str(e): return 'FAIL_LINE', None
            return 'ERR ' + str(e)[:40], None
        except Exception as e:
            return 'ERR ' + type(e).__name__, None
    return 'NO402', None
async def main():
    async with aiohttp.ClientSession() as s:  # 預設設定、預設 UA
        rows = []
        items = [(pt, v) for pt, v in E.items() if v.get('url')]
        res = await asyncio.gather(*[probe(s, v['url']) for pt, v in items])
        for (pt, v), (st, n) in zip(items, res):
            r = rec.get(pt, {})
            rows.append(dict(payto=pt, url=v['url'], status=st, pr_now=n, pr_1201=v.get('pr'), usdc=r.get('auth_usdc', 0), n=r.get('auth_n', 0), payers=r.get('payers', 0), repeat=r.get('repeat_payers', 0)))
        return rows
rows = asyncio.run(main())
rows.sort(key=lambda x: -x['usdc'])
tot = sum(r['usdc'] for r in rows)
fail = [r for r in rows if r['status'] == 'FAIL_LINE']
ok = [r for r in rows if r['status'] == 'OK402']
near = [r for r in ok if r['pr_now'] and r['pr_now'] >= 6000]
out = dict(measured_utc=datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M'), window=A['window'], aiohttp=aiohttp.__version__,
           sellers=len(rows), answered_402_or_fail=len(fail) + len(ok), fail=len(fail), fail_usdc=round(sum(r['usdc'] for r in fail), 2),
           fail_payers=sum(r['payers'] for r in fail), all_usdc=round(tot, 2), near=len(near), near_usdc=round(sum(r['usdc'] for r in near), 2), rows=rows)
json.dump(out, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
print({k: v for k, v in out.items() if k != 'rows'})
for r in fail + near: print(r['status'], r['pr_now'], r['pr_1201'], round(r['usdc'], 2), r['payers'], r['repeat'], r['url'])
