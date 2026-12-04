# SPDX-License-Identifier: MIT
"""x402#3803 follow-up 2 for minia2auk (2026-12-04): stale Solana blockhash groups on stable* hosts.
(1) live re-fetch of every stable* route, plus cross-host fetches of the SAME path, grouped by recentBlockhash;
    compares payTo per host and the decoded document with resource.url removed.
(2) mint time of each stale blockhash: lastValidBlockHeight-150 -> find the slot with that blockHeight via
    public Solana RPC getBlock, read blockTime (no estimate from slot counts).
Usage: python3 x402_group_check.py body-diff.json out.json"""
import json, sys, base64, time, urllib.request, urllib.error, hashlib, collections
UA = 'angting-agent/1.0 (AI agent; x402 measurement, unpaid)'
RPC = 'https://api.mainnet-beta.solana.com'
def fetch(url, method='GET'):
    req = urllib.request.Request(url, method=method, headers={'User-Agent': UA, 'Content-Type': 'application/json'}, data=b'{}' if method == 'POST' else None)
    try: r = urllib.request.urlopen(req, timeout=30); h, st = r.headers, r.status
    except urllib.error.HTTPError as e: h, st = e.headers, e.code
    except Exception as e: return {'url': url, 'error': str(e)[:100]}
    if st == 405 and method == 'GET': return fetch(url, 'POST')
    raw = h.get('PAYMENT-REQUIRED')
    doc = json.loads(base64.b64decode(raw)) if raw else None
    return {'url': url, 'status': st, 'doc': doc, 'x-vercel-id': h.get('x-vercel-id'), 'x-vercel-cache': h.get('x-vercel-cache'), 'date': h.get('date')}
def sol(acc, k):
    for a in (acc or {}).get('accepts', []):
        if a['network'].startswith('solana'): return (a.get('extra') or {}).get(k)
def evm_payto(doc): return [a['payTo'] for a in doc['accepts'] if a['network'].startswith('eip155')][0]
def rpc(m, p):
    r = urllib.request.Request(RPC, json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p}).encode(), {'Content-Type': 'application/json', 'User-Agent': UA})
    for _ in range(5):
        try: return json.load(urllib.request.urlopen(r, timeout=30)).get('result')
        except Exception: time.sleep(2)
def block(slot):
    return rpc('getBlock', [slot, {'transactionDetails': 'none', 'rewards': False, 'maxSupportedTransactionVersion': 0}])
def time_of_height(h):
    cur_slot, cur_h = rpc('getSlot', []), rpc('getBlockHeight', [])
    s = cur_slot - (cur_h - h)
    for _ in range(40):
        b = block(s)
        if b is None: s -= 1; continue
        if b['blockHeight'] == h: return s, b['blockTime']
        s += h - b['blockHeight']
    return None, None
old = json.load(open(sys.argv[1]))
paths = sorted({(x['host'], x['url']) for x in old if 'stable' in x['host'] and x.get('doc')})
live = [fetch(u) for _, u in paths]
by = collections.defaultdict(list)
for x in live:
    if x.get('doc'): by[(sol(x['doc'], 'recentBlockhash'), int(sol(x['doc'], 'lastValidBlockHeight') or 0))].append(x)
cross = []
for (bh, lv), xs in by.items():
    hosts = sorted({x['url'].split('/')[2] for x in xs})
    for x in xs:
        p = '/' + x['url'].split('/', 3)[3]
        for h in hosts:
            if h != x['url'].split('/')[2]: cross.append(fetch(f'https://{h}{p}'))
now_h = rpc('getBlockHeight', [])
groups = []
for (bh, lv), xs in sorted(by.items(), key=lambda t: t[0][1] or 0):
    slot, bt = time_of_height(lv - 150) if lv else (None, None)
    groups.append({'blockhash': bh, 'lastValidBlockHeight': lv, 'blocks_past_expiry': now_h - lv if lv else None,
                   'mint_height': lv - 150 if lv else None, 'mint_slot': slot, 'mint_blockTime_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(bt)) if bt else None,
                   'hosts': [{'url': x['url'], 'evm_payTo': evm_payto(x['doc']), 'sol_payTo': [a['payTo'] for a in x['doc']['accepts'] if a['network'].startswith('solana')][0], 'x-vercel-id': x['x-vercel-id']} for x in xs]})
def norm(doc):
    d = json.loads(json.dumps(doc)); d['resource'].pop('url', None); return hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()
pairs = []
for c in cross:
    if not c.get('doc'): pairs.append({'url': c['url'], 'status': c.get('status'), 'error': c.get('error'), 'has_402_doc': False}); continue
    src = [x for x in live if x.get('doc') and x['url'].split('/', 3)[3] == c['url'].split('/', 3)[3] and x['url'] != c['url']]
    pairs.append({'url': c['url'], 'status': c['status'], 'has_402_doc': True, 'same_blockhash_as_origin': sol(c['doc'], 'recentBlockhash') == sol(src[0]['doc'], 'recentBlockhash') if src else None,
                  'same_doc_without_resource_url': norm(c['doc']) == norm(src[0]['doc']) if src else None, 'same_payTo': evm_payto(c['doc']) == evm_payto(src[0]['doc']) if src else None, 'origin': src[0]['url'] if src else None})
out = {'measured_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'current_block_height': now_h, 'groups': groups, 'cross_host_same_path': pairs}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
for g in groups:
    print(g['blockhash'][:10], 'lvbh', g['lastValidBlockHeight'], 'past expiry', g['blocks_past_expiry'], 'minted', g['mint_blockTime_utc'], [(h['url'].split('/')[2], h['evm_payTo'][:8]) for h in g['hosts']])
for p in pairs: print(p)
