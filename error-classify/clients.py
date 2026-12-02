import asyncio,json,sys,warnings
warnings.filterwarnings('ignore')
import requests,httpx,aiohttp
from x402 import x402Client,x402ClientSync
from x402.http.clients import x402_requests,wrapHttpxWithPayment
CASES={'402 header 4 KB':18001,'402 header 8.3 KB':18002,'402 header 17 KB':18003,'402 header 70 KB':18004,'402 header 130 KB':18007,'seller 503':18005,'seller closes socket':18006,'seller down (refused)':18999}
def sig(e): 
    m=str(e).replace('\n',' ')[:110]
    return f'{type(e).__module__.split(".")[0]}.{type(e).__name__}: {m}'
def run_sync(f,url):
    try: r=f(url); return f'status {r.status_code}'
    except Exception as e: return 'EXC '+sig(e)
async def run_async(f,url):
    try: r=await f(url); return f'status {r}'
    except Exception as e: return 'EXC '+sig(e)
async def aio(url):
    async with aiohttp.ClientSession() as s:
        async with s.get(url) as r: return r.status
async def hx(url):
    async with httpx.AsyncClient() as c: return (await c.get(url)).status_code
async def x4hx(url):
    async with wrapHttpxWithPayment(x402Client()) as c: return (await c.get(url)).status_code
out={}
for name,p in CASES.items():
    u=f'http://127.0.0.1:{p}/'
    row={}
    row['requests']=run_sync(lambda u: requests.get(u,timeout=5),u)
    row['x402 requests (official SDK 2.29.0)']=run_sync(lambda u: x402_requests(x402ClientSync()).get(u,timeout=5),u)
    row['httpx']=asyncio.run(run_async(hx,u))
    row['x402 httpx (official SDK 2.29.0)']=asyncio.run(run_async(x4hx,u))
    row['aiohttp '+aiohttp.__version__]=asyncio.run(run_async(aio,u))
    out[name]=row
print(json.dumps(out,indent=1,ensure_ascii=False))
