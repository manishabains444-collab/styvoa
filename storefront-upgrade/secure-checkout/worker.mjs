// Preview only. Uses the existing Styvoa Apps Script web app.
const site = 'https://styvoa--storefront-upgrade-9jo48rcx.web.app';
const output = (data,status=200) => Response.json(data,{status,headers:{
  'Access-Control-Allow-Origin':site,'Cache-Control':'no-store','Vary':'Origin'
}});
export default {
 async fetch(req) {
  if (req.headers.get('Origin')!==site || new URL(req.url).pathname!=='/qr') return output({},403);
  const signer='https://script.google.com/macros/s/AKfycby2T0uJOylub5KzW3fLELnVO3mCqXrW3JZwUIu_ibQ2namAmXIt9IPDYAe4UcyfgEvs/exec';
  if (!/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(signer)) return output({},503);
  if (req.method==='GET') return output({version:29,workerRevision:31});
  if (req.method!=='POST'||!req.headers.get('content-type')?.startsWith('application/x-www-form-urlencoded') ||
      Number(req.headers.get('content-length'))>10000) return output({},400);
  let step="request";
  try {
   const raw=await req.text();
   if(raw.length>10000) return output({},400);
   const data=new URLSearchParams(raw);
   const ip=req.headers.get('CF-Connecting-IP'), ua=req.headers.get('User-Agent');
   const ref=data.get('udf1');
   if(!ip || !ua || !/^[a-f0-9]{32}$/.test(ref||'') || !data.get('idToken') ||
     data.get('payuPreference')!=='upi' || data.get('txnid')!==ref.slice(0,25) ||
     !/^[1-9]\d{0,9}\.\d{2}$/.test(data.get('amount'))) return output({},400);
   const keys=['key','txnid','amount','productinfo','firstname','email','udf1'];
   const order=Object.fromEntries(keys.map(k=>[k,data.get(k)]));
   if(keys.some(k=>!order[k])) return output({},400);
   step="sign";
   const auth=await fetch(signer+'?action=prepare',{method:'POST',signal:AbortSignal.timeout(18000),
     body:new URLSearchParams({...order,idToken:data.get('idToken'),payuPreference:'upi',returnSite:'preview'})});
   if(!auth.ok) return output({error:'sign_http',http:auth.status},502);
   const prepared=await auth.json().catch(()=>null);
   if(!prepared) return output({error:'sign_format'},502);
   const f=prepared.fields;
   if(!f) {
     const code=String(prepared.error||'');
     const reason=/already|reserved|attempt|duplicate/i.test(code)?'saved_attempt':
       /auth|token/i.test(code)?'sign_session':/order|quote|price/i.test(code)?'sign_order':'sign_rejected';
     return output({error:reason},422);
   }
   const cb=signer+'?action=return&ref='+ref+'&site=preview';
   if(!f || keys.some(k=>order[k]!==f[k]) || f.surl!==cb || f.furl!==cb ||
      f.notifyurl!==signer+'?action=notify' || f.enforce_paymethod!=='qr' ||
      !/^[a-f0-9]{128}$/.test(f.hash||'') || !/^\+?[0-9]{10,15}$/.test(f.phone||'')) return output({error:'verify'},422);
   // Workers can reject redirect:'error' when constructing a Request.
   // Never forward payment fields to a redirect target or follow a hosted checkout.
   step='payu';
   const result=await fetch('https://secure.payu.in/_payment',{method:'POST',redirect:'manual',
     signal:AbortSignal.timeout(12000),body:new URLSearchParams({...order,phone:f.phone,hash:f.hash,
      surl:cb,furl:cb,notifyurl:f.notifyurl,pg:'UPI',bankcode:'INTENT',txn_s2s_flow:'4',
      upiAppName:/Android|iPhone|Mobile/i.test(ua)?'MQR':'QR',s2s_client_ip:ip,s2s_device_info:ua.slice(0,512)})});
   if(result.status>=300 && result.status<400) return output({error:'payu_redirect'},502);
   if(!result.ok) return output({error:'payu_http',http:result.status},502);
   const json=await result.json().catch(()=>null);
   if(!json) return output({error:'payu_format'},502);
   const meta=json.metaData||{};
   if(meta.txnId && meta.txnId!==order.txnid) return output({error:'payu_reference'},502);
   if(/^(failure|failed|error|cancelled)$/i.test(meta.txnStatus||'')) return output({error:'payu_rejected'},502);
   const value=json.result?.intentURIData ?? json.intentURIData;
   if(typeof value!=='string'||!value) return output({error:'payu_no_intent'},502);
   // Only normalise a one-time PayU intent. Preserve the original encoded query and signatures.
   let query=value.replace(/^(?:upi:\/\/pay|intent:\/\/pay)?\?/i,'');
   if(/^intent:\/\/pay\?/i.test(value)) query=query.replace(/#Intent;scheme=upi;(?:package=[a-zA-Z0-9_.]+;)?(?:end)?$/,'');
   if(/[\x00-\x1f\x7f#]/.test(query)||/%(?![a-f0-9]{2})/i.test(query)) return output({error:'qr_format'},502);
   query=query.replace(/[^!-~]+/gu,part=>encodeURIComponent(part));
   if(query.length>1900) return output({error:'qr_format'},502);
   const q=new URLSearchParams(query);
   const seen=new Set();
   for(const [key,val] of q) {
     const name=key.toLowerCase();
     if(seen.has(name)||!/^[a-z0-9._-]+$/.test(name)||/[\x00-\x1f\x7f]/.test(val)||
        ['recur','amrule','validitystart','validityend','mandate','rev','block'].includes(name)||
        (name==='txntype'&&val.toUpperCase()==='CREATE')) return output({error:'qr_format'},502);
     seen.add(name);
   }
   if(!/^(?:[\w.-]+=)/.test(query)||['pa','am','tr'].some(k=>q.getAll(k).length!==1||!q.get(k)) ||
      !/^[^\s@]+@[^\s@]+$/.test(q.get('pa')) || !/^\d+(\.\d{1,2})?$/.test(q.get('am')) ||
      Number(q.get('am'))!==Number(order.amount) || q.getAll('cu').length>1 ||
      (q.has('cu')&&q.get('cu')!=='INR')) return output({error:'qr'},502);
   return output({ref,amount:order.amount,uri:'upi://pay?'+query});
  } catch(e) { return output({error:step+(e?.name==='TimeoutError'?'_timeout':'_network')},502); }
 }
};
