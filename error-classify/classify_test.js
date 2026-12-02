const {classifyX402Failure:C}=require(process.argv[2]+'/classify.js');
const {wrapFetchWithPayment,x402Client}=require('@x402/fetch');const axios=require('axios');
const EXP={18003:'oversized_402',18004:'oversized_402',18007:'oversized_402',18006:'seller_hung_up',18999:'seller_unreachable',18001:null};
const pf=wrapFetchWithPayment(fetch,new x402Client());
const CL={fetch:u=>fetch(u),'x402-fetch':u=>pf(u),axios:u=>axios.get(u,{validateStatus:()=>true})};
(async()=>{let ok=0,tot=0;for(const [p,exp0] of Object.entries(EXP))for(const [n,f] of Object.entries(CL)){let got=null;
 try{await f(`http://127.0.0.1:${p}/`)}catch(e){got=C(e)}
 if(got===null)continue;const exp=exp0===null?'other':exp0;tot++;if(got===exp)ok++;else console.log('錯',p,n,got,exp)}
 console.log(`node 分類：${ok}/${tot}`)})();
