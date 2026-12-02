import sys,asyncio,warnings;warnings.filterwarnings('ignore')
sys.path.insert(0,sys.argv[1]); from classify import classify_x402_failure as C
import requests,httpx,aiohttp
from x402 import x402Client,x402ClientSync
from x402.http.clients import x402_requests,wrapHttpxWithPayment
EXP={18003:'oversized_402',18004:'oversized_402',18007:'oversized_402',18006:'seller_hung_up',18999:'seller_unreachable',18002:None}
async def aio(u):
    async with aiohttp.ClientSession() as s:
        async with s.get(u) as r: return r.status
async def hx(u):
    async with httpx.AsyncClient() as c: return (await c.get(u)).status_code
async def x4hx(u):
    async with wrapHttpxWithPayment(x402Client()) as c: return (await c.get(u)).status_code
CL={'requests':lambda u:requests.get(u,timeout=5),'x402-requests':lambda u:x402_requests(x402ClientSync()).get(u,timeout=5),
    'httpx':lambda u:asyncio.run(hx(u)),'x402-httpx':lambda u:asyncio.run(x4hx(u)),'aiohttp':lambda u:asyncio.run(aio(u))}
ok=tot=0
for p,exp0 in EXP.items():
  for n,f in CL.items():
    try: f(f'http://127.0.0.1:{p}/'); got=None
    except Exception as ex: e=ex; got=C(ex)
    # 期望：庫真的失敗時要分對；庫沒失敗（例如 requests 對 17 KB）就不算
    if got is None: continue
    exp=exp0
    if type(e).__name__=='PaymentError': exp='other'   # 包裝讀到了 402（只是沒註冊付款方式）＝不是傳輸層錯
    elif exp is None: exp='oversized_402'               # 8.3 KB 只有 aiohttp 會壞
    tot+=1; ok+=(got==exp)
    if got!=exp: print('錯',p,n,got,exp)
print(f'python 分類：{ok}/{tot}')
