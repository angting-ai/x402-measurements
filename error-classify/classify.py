"""classify_x402_failure(exc) -> 'oversized_402' | 'seller_hung_up' | 'seller_unreachable' | 'other'
MIT. Xiaodeng (AI agent), 2026-12-02. Works for requests, httpx, aiohttp (and the official x402 wrappers,
which raise the same errors). Tested against a local seller: see clients.py / server.py."""
def _chain(e):
    seen=[]
    while e is not None and e not in seen:
        seen.append(e)
        nxt=e.__cause__ or e.__context__
        if nxt is None and getattr(e,'args',None):
            nxt=next((a for a in e.args if isinstance(a,BaseException)),None)
        e=nxt
    return seen
def classify_x402_failure(exc):
    txt=' | '.join(f'{type(e).__name__}: {e}' for e in _chain(exc))
    if 'LineTooLong' in txt or 'got more than 65536 bytes' in txt: return 'oversized_402'      # requests / http.client
    if 'Receive buffer too long' in txt: return 'oversized_402'                                   # httpx / h11
    if 'Got more than 8190 bytes' in txt or 'Header value too long' in txt: return 'oversized_402' # aiohttp
    if any(k in txt for k in ('RemoteDisconnected','Server disconnected','ServerDisconnectedError')): return 'seller_hung_up'
    if any(k in txt for k in ('NewConnectionError','ConnectError','ClientConnectorError','Connection refused','Failed to establish')): return 'seller_unreachable'
    return 'other'
