const {wrapFetchWithPayment,x402Client}=require('@x402/fetch'); const axios=require('axios');
const CASES={'402 header 4 KB':18001,'402 header 8.3 KB':18002,'402 header 17 KB':18003,'402 header 70 KB':18004,'402 header 130 KB':18007,'seller 503':18005,'seller closes socket':18006,'seller down (refused)':18999};
const sig=e=>{const c=e.cause;return `EXC ${e.name}: ${String(e.message).slice(0,70)}`+(c?` | cause ${c.code||c.name}: ${String(c.message).slice(0,60)}`:'')+(e.code?` | code ${e.code}`:'')};
async function run(f){try{const r=await f();return 'status '+r}catch(e){return sig(e)}}
(async()=>{const out={};const pf=wrapFetchWithPayment(fetch,new x402Client());
for(const [n,p] of Object.entries(CASES)){const u=`http://127.0.0.1:${p}/`;out[n]={
 ['fetch (Node '+process.version+')']:await run(async()=>(await fetch(u)).status),
 '@x402/fetch 2.33.0':await run(async()=>(await pf(u)).status),
 'axios 1.21.1':await run(async()=>(await axios.get(u,{validateStatus:()=>true})).status)}}
console.log(JSON.stringify(out,null,1))})();
