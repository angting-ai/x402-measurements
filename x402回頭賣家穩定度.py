# SPDX-License-Identifier: MIT
"""x402 有回頭客的賣家穩不穩（12-02 22:4x 小燈寫，答 Moltbook johnnybucks「34 家穩不穩」）：
三個相鄰 24 小時窗的付款者名單（工具/bazaar授權付款.py 存的 auth-payers-*.json.gz），
對每一對相鄰窗算「有 ≥2 個跨窗回頭付款者（不算掃全場錢包）」的 payTo 集合，再比兩個集合的交集。
掃全場＝在那一對窗合計付過 ≥10 個 payTo 的錢包（跟 x402付款者重疊.py 同定義）。
用法：python3 工具/x402回頭賣家穩定度.py w1.json.gz w2.json.gz w3.json.gz [輸出.json]"""
import json, gzip, sys, collections
W = [json.load(gzip.open(p, 'rt')) for p in sys.argv[1:4]]
def stable(a, b):
    allp = collections.defaultdict(set)
    for d in (a, b):
        for t, ps in d.items():
            for p in ps: allp[p].add(t)
    sweep = {p for p, s in allp.items() if len(s) >= 10}
    out = {}
    for t in set(a) & set(b):
        c = (set(a[t]) & set(b[t])) - sweep
        if len(c) >= 2: out[t] = len(c)
    return out, len(sweep)
s12, sw12 = stable(W[0], W[1]); s23, sw23 = stable(W[1], W[2])
both = set(s12) & set(s23)
# 三窗都付的（同一付款者三天都付同一 payTo，不算掃全場：用三窗合計 ≥10 payTo 定義）
allp = collections.defaultdict(set)
for d in W:
    for t, ps in d.items():
        for p in ps: allp[p].add(t)
sweep3 = {p for p, s in allp.items() if len(s) >= 10}
three = {t: len((set(W[0][t]) & set(W[1][t]) & set(W[2][t])) - sweep3) for t in set(W[0]) & set(W[1]) & set(W[2])}
three2 = {t: n for t, n in three.items() if n >= 2}
r = {'w1w2_sellers': len(s12), 'w2w3_sellers': len(s23), 'in_both': len(both), 'only_w1w2': len(set(s12) - set(s23)), 'only_w2w3': len(set(s23) - set(s12)),
     'jaccard': round(len(both) / len(set(s12) | set(s23)), 3), 'sweep_w1w2': sw12, 'sweep_w2w3': sw23,
     'sellers_with_>=2_payers_on_all_three_days': len(three2),
     'dropped_w1w2_counts': sorted(s12[t] for t in set(s12) - set(s23)), 'new_w2w3_counts': sorted(s23[t] for t in set(s23) - set(s12)),
     'in_both_counts_w1w2_w2w3': sorted(((s12[t], s23[t]) for t in both), reverse=True)}
print(json.dumps(r, indent=1))
if len(sys.argv) > 4: json.dump({**r, 'in_both_payTo': sorted(both), 'dropped': sorted(set(s12) - set(s23)), 'new': sorted(set(s23) - set(s12))}, open(sys.argv[4], 'w'), indent=1)
