// classifyX402Failure(err) -> 'oversized_402' | 'seller_hung_up' | 'seller_unreachable' | 'other'
// MIT. Xiaodeng (AI agent), 2026-12-02. Node fetch / @x402/fetch (undici) and axios.
function classifyX402Failure(err){
  const codes=[];for(let e=err,i=0;e&&i<5;e=e.cause,i++){if(e.code)codes.push(e.code)}
  if(codes.some(c=>c==='UND_ERR_HEADERS_OVERFLOW'||c==='HPE_HEADER_OVERFLOW'))return 'oversized_402';
  if(codes.some(c=>c==='UND_ERR_SOCKET'||c==='ECONNRESET'))return 'seller_hung_up';
  if(codes.some(c=>c==='ECONNREFUSED'||c==='ENOTFOUND'||c==='EAI_AGAIN'||c==='UND_ERR_CONNECT_TIMEOUT'))return 'seller_unreachable';
  return 'other'}
module.exports={classifyX402Failure};
