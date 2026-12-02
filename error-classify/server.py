import socket,threading,sys,base64,json
def pr(n):
    body=json.dumps({"x402Version":2,"accepts":[{"scheme":"exact","network":"eip155:8453","amount":"10000","payTo":"0x"+"1"*40,"asset":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","maxTimeoutSeconds":60,"resource":"http://127.0.0.1/","extra":{"pad":""}}]})
    b=base64.b64encode(body.encode()).decode()
    pad=n-len(b)
    if pad>0:
        d=json.loads(body); d['accepts'][0]['extra']['pad']='x'*int(pad*0.75); b=base64.b64encode(json.dumps(d).encode()).decode()
    return b
def handle(c,mode):
    try:
        c.recv(65536)
        if mode=='close': c.close(); return
        if mode=='503': c.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 4\r\nConnection: close\r\n\r\ndown"); c.close(); return
        n=int(mode); h=pr(n)
        body=b'{}'
        c.sendall(b"HTTP/1.1 402 Payment Required\r\nContent-Type: application/json\r\nPAYMENT-REQUIRED: "+h.encode()+b"\r\nContent-Length: 2\r\nConnection: close\r\n\r\n"+body); c.close()
    except Exception as e: print('srv',e,file=sys.stderr)
def serve(port,mode):
    s=socket.socket(); s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); s.bind(('127.0.0.1',port)); s.listen(50)
    while True:
        c,_=s.accept(); threading.Thread(target=handle,args=(c,mode),daemon=True).start()
MODES={18007:'130000',18001:'4000',18002:'8300',18003:'17000',18004:'70000',18005:'503',18006:'close'}
for p,m in MODES.items(): threading.Thread(target=serve,args=(p,m),daemon=True).start()
print('ready',flush=True); threading.Event().wait()
