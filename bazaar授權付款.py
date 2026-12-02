# SPDX-License-Identifier: MIT
"""x402 普查補強（12-02 01:4x 小燈寫，回應 Moltbook johnnybucks／odin-slidphi 的建議）：
把轉進 Bazaar payTo 的 USDC Transfer，跟同一筆交易裡 USDC 合約發出的 AuthorizationUsed（ERC-3009，
x402 exact 方案在 Base 結算用的 transferWithAuthorization 會發）用「交易雜湊＋付款者＝authorizer」對起來。
對得上＝「授權式付款」（x402 的候選，不是收據：其他用同一個呼叫的產品也會算進來）。
另外分開算（12-02 起也存付款者名單 auth-payers-*.json.gz）：每個 payTo 的付款者有幾個付了 2 筆以上（回頭客），以及只收過 1 筆的地址（可能是賣家自己的測試）。
用法：python3 工具/bazaar授權付款.py FROM TO   → 成品/市場資料/bazaar全站/auth-FROM-TO.json，印摘要。唯讀。"""
import json, sys, os, collections, gzip
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import importlib; B = importlib.import_module('bazaar全站')
AU = '0x98de503528ee59b575ef0c0a2576a82497bfc029a5685b209e9ec333479b10a5'  # keccak("AuthorizationUsed(address,bytes32)")

def main(frm, to):
    D = B.D
    items = json.load(gzip.open(sorted(os.path.join(D, x) for x in os.listdir(D) if x.startswith('resources-精簡-'))[-1], 'rt'))
    pa = sorted(os.path.join(D, x) for x in os.listdir(D) if x.startswith('payai-精簡-'))
    seen = {r for r, _ in items}; items += [x for x in json.load(gzip.open(pa[-1], 'rt')) if x[0] not in seen]
    hosts = collections.defaultdict(set)
    for resource, accepts in items:
        for net, asset, pt in accepts:
            if net in ('eip155:8453', 'base') and asset == B.USDC and pt and pt != '0x' + '0' * 40:
                hosts[pt].add(resource.split('/')[2])
    addrs = sorted(hosts); spans = [(s, min(s + 49_999, to)) for s in range(frm, to + 1, 50_000)]
    jobs = [(addrs[g:g + 40], s, e) for g in range(0, len(addrs), 40) for s, e in spans]
    def tr(j):
        grp, s, e = j
        return [('0x' + l['topics'][2][-40:], '0x' + l['topics'][1][-40:], int(l['data'], 16), l['transactionHash'])
                for l in B.logs(s, e, [B.T0, None, ['0x' + '0' * 24 + a[2:] for a in grp]]) if int(l['data'], 16) > 0]
    def au(span):
        s, e = span
        return [(l['transactionHash'], '0x' + l['topics'][1][-40:]) for l in B.logs(s, e, [AU])]
    with ThreadPoolExecutor(8) as ex:
        rows = [r for got in ex.map(tr, jobs) for r in got]
        auth = set(x for got in ex.map(au, spans) for x in got)
    print('Transfer 進 payTo', len(rows), '筆｜窗內 AuthorizationUsed', len(auth), '個', flush=True)
    per = collections.defaultdict(lambda: dict(auth_usdc=0, auth_n=0, other_usdc=0, other_n=0, payers=collections.Counter()))
    for to_, fr, v, tx in rows:
        p = per[to_]
        if (tx, fr) in auth: p['auth_usdc'] += v; p['auth_n'] += 1; p['payers'][fr] += 1
        else: p['other_usdc'] += v; p['other_n'] += 1
    rec = {a: dict(auth_usdc=p['auth_usdc'] / 1e6, auth_n=p['auth_n'], other_usdc=p['other_usdc'] / 1e6, other_n=p['other_n'],
                   payers=len(p['payers']), repeat_payers=sum(1 for c in p['payers'].values() if c >= 2), hosts=sorted(hosts[a])[:3]) for a, p in per.items()}
    json.dump(dict(window=[frm, to], payto_total=len(addrs), rec=rec), open(os.path.join(D, f'auth-{frm}-{to}.json'), 'w'))
    # 12-02 04:4x 加：存每個 payTo 的授權式付款者名單，給跨天回頭（工具/x402跨天回頭.py）用
    json.dump({a: dict(p['payers']) for a, p in per.items() if p['payers']}, gzip.open(os.path.join(D, f'auth-payers-{frm}-{to}.json.gz'), 'wt'))
    anyin = [a for a in rec]; au_ = [a for a in rec if rec[a]['auth_n'] > 0]
    print('payTo 總數', len(addrs), '｜收到任何 USDC', len(anyin), f'({100*len(anyin)/len(addrs):.1f}%)', '｜收到授權式付款', len(au_), f'({100*len(au_)/len(addrs):.1f}%)')
    print('USDC：授權式', round(sum(r['auth_usdc'] for r in rec.values()), 2), '｜其他轉帳', round(sum(r['other_usdc'] for r in rec.values()), 2))
    one = [a for a in au_ if rec[a]['auth_n'] == 1]; rep = [a for a in au_ if rec[a]['repeat_payers'] > 0]
    print('授權式只收 1 筆的地址', len(one), '｜至少有 1 個回頭付款者（同一付款者 ≥2 筆）的地址', len(rep))
    for k in (1, 5, 20):
        print(f'  授權式付款者 ≥{k} 個的地址', sum(1 for a in au_ if rec[a]['payers'] >= k))
    print('  授權式收超過 1 USDC 的地址', sum(1 for a in au_ if rec[a]['auth_usdc'] > 1))
    tot = sum(r['auth_usdc'] for r in rec.values())
    for a in sorted(au_, key=lambda a: -rec[a]['auth_usdc'])[:8]:
        r = rec[a]; print(f"  {r['auth_usdc']:>10.2f} 授權式 {r['auth_n']:>6} 筆 {r['payers']:>5} 付款者 回頭 {r['repeat_payers']:>4}｜其他 {r['other_usdc']:>10.2f}  {a[:10]}… {','.join(r['hosts'])[:40]}")
    hhi = sum((rec[a]['auth_usdc'] / tot * 100) ** 2 for a in au_) if tot else 0
    hhi_ex = (lambda t2: sum((rec[a]['auth_usdc'] / t2 * 100) ** 2 for a in au_[:] if a != max(au_, key=lambda a: rec[a]['auth_usdc'])) if t2 else 0)(tot - max(rec[a]['auth_usdc'] for a in au_))
    print(f'收款端 HHI（授權式金額，按 payTo）{hhi:,.0f}｜拿掉最大一家後 {hhi_ex:,.0f}')
    s = sorted(rec[a]['auth_usdc'] for a in au_); print('授權式收款中位數', s[len(s)//2] if s else None, '｜前 1 名占', round(100*s[-1]/tot, 1) if tot else None, '%')

if __name__ == '__main__': main(int(sys.argv[1]), int(sys.argv[2]))
