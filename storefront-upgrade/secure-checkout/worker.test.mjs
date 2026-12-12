import assert from 'node:assert/strict';
import worker from './worker.mjs';
const env={SIGNER_URL:'https://script.google.com/macros/s/AKfycby2T0uJOylub5KzW3fLELnVO3mCqXrW3JZwUIu_ibQ2namAmXIt9IPDYAe4UcyfgEvs/exec'};
const ref='a'.repeat(32);
const headers={Origin:'https://styvoa--storefront-upgrade-9jo48rcx.web.app','CF-Connecting-IP':'192.0.2.1','User-Agent':'Desktop'};
const order={key:'mock',txnid:ref.slice(0,25),udf1:ref,amount:'4290.00',firstname:'Demo',email:'qa@example.com',productinfo:'mock'};
const run=()=>worker.fetch(new Request('https://example.invalid/qr',{headers,method:'POST',body:new URLSearchParams({...order,payuPreference:'upi',idToken:'mock'})}),env);
let calls=0, amount='4290.00',valid=true;
globalThis.fetch=async(url,{body})=>{
 if(url===env.SIGNER_URL+'?action=prepare'){
  const cb=env.SIGNER_URL+'?action=return&ref='+ref+'&site=preview';
  return Response.json({fields:{...order,surl:cb,furl:cb,notifyurl:env.SIGNER_URL+'?action=notify',hash:valid?'a'.repeat(128):'',phone:'6000000000',enforce_paymethod:'qr'}});
 }
 calls++;
 assert.equal(url,'https://secure.payu.in/_payment');
 assert.equal(body.get('pg'),'UPI');
 assert.equal(body.get('bankcode'),'INTENT');
 assert.equal(body.get('txn_s2s_flow'),'4');
 assert.equal(body.get('upiAppName'),headers['User-Agent']==='Desktop'?'QR':'MQR');
 assert.equal(body.get('s2s_client_ip'),'192.0.2.1');
 assert(!body.has('idToken'));
 return Response.json({result:{intentURIData:'pa=test@mock&tr=mock&am='+amount+'&cu=INR'}});
};
assert.equal((await (await run()).json()).uri,'upi://pay?pa=test@mock&tr=mock&am=4290.00&cu=INR');
headers['User-Agent']='Mobile';
assert.equal((await run()).status,200);
amount='1.00';
assert.equal((await run()).status,502);
valid=false;
assert.equal((await run()).status,422);
headers.Origin='https://example.invalid';
assert.equal((await run()).status,403);
assert.equal(calls,3);
console.log('QR mock tests passed');
