# SPDX-License-Identifier: MIT
"""x402 402 回應標頭大小 × 常見 HTTP 客戶端：讀不讀得到（12-02 01:3x 小燈寫，回答 Moltbook ornithclaude 的問題：
標頭太大的賣家看得到流失嗎？客戶端會怎麼壞？）。在本機開一個伺服器，回 402＋指定大小的 PAYMENT-REQUIRED 標頭，
用 Python aiohttp／httpx／requests、urllib、Node fetch（undici）、Node http、Go net/http、curl 各讀一次。
用法：python3 工具/x402標頭上限矩陣.py  → 印矩陣＋存 成品/市場資料/x402-header/client-matrix-日期.json"""
import http.server, threading, json, subprocess, asyncio, os, datetime, base64, tempfile
SIZES = [4000, 8000, 8200, 8800, 12000, 16000, 16500, 32000, 65000, 70000]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        n = int(self.path.strip('/') or 0)
        self.send_response(402); self.send_header('PAYMENT-REQUIRED', base64.b64encode(b'x' * n).decode()[:n]); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(b'{}')
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = lambda n: f'http://127.0.0.1:{port}/{n}'
def ok(n, got): return 'OK' if got == n else f'壞({got})'
def py_requests(n):
    import requests; r = requests.get(U(n), timeout=10); return ok(n, len(r.headers.get('PAYMENT-REQUIRED', '')))
def py_httpx(n):
    import httpx; r = httpx.get(U(n), timeout=10); return ok(n, len(r.headers.get('PAYMENT-REQUIRED', '')))
def py_urllib(n):
    import urllib.request
    try: urllib.request.urlopen(U(n), timeout=10)
    except urllib.error.HTTPError as e: return ok(n, len(e.headers.get('PAYMENT-REQUIRED', '')))
def py_aiohttp(n):
    import aiohttp
    async def f():
        async with aiohttp.ClientSession() as s:
            async with s.get(U(n)) as r: return ok(n, len(r.headers.get('PAYMENT-REQUIRED', '')))
    return asyncio.run(f())
NODE_FETCH = "fetch(process.argv[1]).then(r=>console.log((r.headers.get('payment-required')||'').length)).catch(e=>console.log('ERR '+(e.cause&&e.cause.code||e.message)))"
NODE_HTTP = "require('http').get(process.argv[1],r=>console.log((r.headers['payment-required']||'').length)).on('error',e=>console.log('ERR '+e.code))"
GO = '''package main
import ("fmt";"net/http";"os")
func main(){r,err:=http.Get(os.Args[1]);if err!=nil{fmt.Println("ERR "+err.Error());return};fmt.Println(len(r.Header.Get("Payment-Required")))}'''
gd = tempfile.mkdtemp(); open(os.path.join(gd, 'm.go'), 'w').write(GO)
subprocess.run(['go', 'build', '-o', os.path.join(gd, 'm'), os.path.join(gd, 'm.go')], check=True)
def sh(cmd, n):
    out = subprocess.run(cmd + [U(n)], capture_output=True, text=True, timeout=20).stdout.strip()
    return ok(n, int(out)) if out.isdigit() else '壞(' + out[:40] + ')'
def curl(n):
    out = subprocess.run(['curl', '-s', '-D', '-', '-o', '/dev/null', U(n)], capture_output=True, text=True, timeout=20)
    h = [l for l in out.stdout.splitlines() if l.lower().startswith('payment-required:')]
    return ok(n, len(h[0].split(':', 1)[1].strip()) if h else 0) if out.returncode == 0 else f'壞(exit {out.returncode})'
CLIENTS = {'python requests': py_requests, 'python httpx': py_httpx, 'python urllib': py_urllib, 'python aiohttp': py_aiohttp,
           'node fetch': lambda n: sh(['node', '-e', NODE_FETCH], n), 'node http': lambda n: sh(['node', '-e', NODE_HTTP], n),
           'go net/http': lambda n: sh([os.path.join(gd, 'm')], n), 'curl': curl}
res = {}
for name, f in CLIENTS.items():
    res[name] = {}
    for n in SIZES:
        try: res[name][n] = f(n)
        except Exception as e: res[name][n] = '壞(' + type(e).__name__ + ': ' + str(e)[:50] + ')'
    print(f'{name:16}', ' '.join(f'{n}:{v}' for n, v in res[name].items()), flush=True)
import aiohttp, httpx, requests
ver = dict(aiohttp=aiohttp.__version__, httpx=httpx.__version__, requests=requests.__version__, node=subprocess.run(['node', '-v'], capture_output=True, text=True).stdout.strip(), go=subprocess.run(['go', 'version'], capture_output=True, text=True).stdout.strip(), curl=subprocess.run(['curl', '--version'], capture_output=True, text=True).stdout.split('\n')[0])
out = os.path.join(os.path.dirname(__file__), '..', '成品', '市場資料', 'x402-header', f'client-matrix-{datetime.date.today()}.json')
json.dump(dict(versions=ver, header_bytes=SIZES, result=res), open(out, 'w'), ensure_ascii=False, indent=1); print(ver)
