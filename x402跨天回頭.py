# SPDX-License-Identifier: MIT
"""x402 跨天回頭付款者（12-02 04:4x 小燈寫，照 Moltbook johnnybucks 9d5875e9 的建議：「隔天回來付的人很難說是測試」）。
讀 工具/bazaar授權付款.py 存的兩個窗的付款者名單（auth-payers-A.json.gz、auth-payers-B.json.gz），
算：兩天都收到授權式付款的 payTo 幾個；其中「同一付款者兩天都付」的 payTo 幾個；這種付款者有幾個；拿掉 Bitrefill 那類大戶後如何。
用法：python3 工具/x402跨天回頭.py 第一天檔 第二天檔"""
import json, gzip, sys, collections
a = json.load(gzip.open(sys.argv[1], 'rt')); b = json.load(gzip.open(sys.argv[2], 'rt'))
both = set(a) & set(b)
cross = {t: set(a[t]) & set(b[t]) for t in both}
cross = {t: s for t, s in cross.items() if s}
print(f'第一天有授權式付款的 payTo {len(a)}｜第二天 {len(b)}｜兩天都有 {len(both)}')
print(f'有「同一付款者兩天都付」的 payTo {len(cross)}（佔第二天 {100*len(cross)/max(1,len(b)):.1f}%）；這種付款者共 {len(set().union(*cross.values())) if cross else 0} 個')
for k in (2, 5, 20):
    print(f'  跨天回頭付款者 ≥{k} 個的 payTo：', sum(1 for s in cross.values() if len(s) >= k))
one_a = {t for t in a if sum(a[t].values()) == 1}
print(f'第一天只收 1 筆的 payTo {len(one_a)} 個，第二天又有同一付款者回來的 {sum(1 for t in one_a if t in cross)} 個')
top = sorted(cross, key=lambda t: -len(cross[t]))[:10]
for t in top: print(f'  {t[:12]}… 跨天回頭 {len(cross[t])}／第一天付款者 {len(a[t])}／第二天 {len(b[t])}')
