// Server-side only. Firestore is accessed through a scoped service account.
const SITE='https://styvoa.web.app', PROJECT='styvoa';
const ROOT='projects/'+PROJECT+'/databases/(default)/documents';
const DB='https://firestore.googleapis.com/v1/'+ROOT;
const PAY={test:'https://test.payu.in/_payment',live:'https://secure.payu.in/_payment'};
const VERIFY={test:'https://test.payu.in/merchant/postservice?form=2',live:'https://info.payu.in/merchant/postservice.php?form=2'};
const encoder=new TextEncoder();
const hex=b=>Array.from(new Uint8Array(b),v=>v.toString(16).padStart(2,'0')).join('');
const hash=async s=>hex(await crypto.subtle.digest('SHA-512',encoder.encode(s)));
const random=()=>crypto.randomUUID().replaceAll('-','');
const check=(v,msg)=>{if(!v)throw Error(msg)};
const error='Payment details could not be verified.';
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'');
let cached;
async function access(env){
 if(cached&&cached.until>Date.now())return cached.token;
 const sa=JSON.parse(env.FIREBASE_SERVICE_ACCOUNT),now=Math.floor(Date.now()/1000);
 const part=o=>b64(encoder.encode(JSON.stringify(o)));
 const unsigned=part({alg:'RS256',typ:'JWT'})+'.'+part({iss:sa.client_email,scope:'https://www.googleapis.com/auth/datastore',aud:'https://oauth2.googleapis.com/token',iat:now,exp:now+3600});
 const der=Uint8Array.from(atob(sa.private_key.replace(/-----[^-]+-----|\s/g,'')),c=>c.charCodeAt(0));
 const key=await crypto.subtle.importKey('pkcs8',der,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['sign']);
 const assertion=unsigned+'.'+b64(await crypto.subtle.sign('RSASSA-PKCS1-v1_5',key,encoder.encode(unsigned)));
 const res=await fetch('https://oauth2.googleapis.com/token',{method:'POST',body:new URLSearchParams({grant_type:'urn:ietf:params:oauth:grant-type:jwt-bearer',assertion})});
 check(res.ok,'Server connection unavailable.');const token=(await res.json()).access_token;cached={until:Date.now()+3300000,token};return token;
}
function encode(x){
 if(x===null)return {nullValue:null};if(Array.isArray(x))return {arrayValue:{values:x.map(encode)}};
 if(typeof x==='object')return {mapValue:{fields:Object.fromEntries(Object.entries(x).map(([k,v])=>[k,encode(v)]))}};
 if(typeof x==='number')return Number.isInteger(x)?{integerValue:String(x)}:{doubleValue:x};
 return typeof x==='boolean'?{booleanValue:x}:{stringValue:x};
}
function decode(v){if(v.mapValue)return Object.fromEntries(Object.entries(v.mapValue.fields||{}).map(([k,x])=>[k,decode(x)]));if(v.arrayValue)return (v.arrayValue.values||[]).map(decode);if(v.integerValue!==undefined)return Number(v.integerValue);return Object.values(v)[0]}
async function doc(env,path){
 const r=await fetch(DB+'/'+path,{headers:{Authorization:'Bearer '+await access(env)}});
 if(r.status===404)return null;check(r.ok,'Store temporarily unavailable.');const d=await r.json();return {...decode({mapValue:d}),_version:d.updateTime};
}
function write(path,obj,pre,merge=false){
 const w={update:{name:ROOT+'/'+path,fields:encode(obj).mapValue.fields}};
 if(pre)w.currentDocument=pre;if(merge)w.updateMask={fieldPaths:Object.keys(obj)};return w;
}
async function commit(env,writes){const r=await fetch(DB+':commit',{method:'POST',headers:{Authorization:'Bearer '+await access(env),'Content-Type':'application/json'},body:JSON.stringify({writes})});check(r.ok,'Order changed. Please retry.')}
function safe(s,max=150){return typeof s==='string'&&s.trim().length>0&&s.length<=max&&!/[|\u0000-\u001f]/.test(s)}
function id(s){return typeof s==='string'&&/^[a-zA-Z0-9_-]{1,100}$/.test(s)}
async function owner(request,env){
 const r=await fetch('https://identitytoolkit.googleapis.com/v1/accounts:lookup?key='+encodeURIComponent(env.FIREBASE_WEB_KEY),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({idToken:(request.headers.get('Authorization')||'').replace(/^Bearer /,'')})});
 check(r.ok,'Owner sign-in required.');const uid=(await r.json()).users?.[0]?.localId;check(id(uid),'Owner required.');const a=await doc(env,'admins/'+uid);check(a?.active===true&&a.role==='owner','Owner required.');
}
async function credentials(env,version){
 const d=await doc(env,'gateway_private/'+version);check(d,'Payment configuration unavailable.');
 const key=await crypto.subtle.importKey('raw',Uint8Array.from(atob(env.CONFIG_KEY),c=>c.charCodeAt(0)),'AES-GCM',false,['decrypt']);
 const plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:Uint8Array.from(atob(d.iv),c=>c.charCodeAt(0))},key,Uint8Array.from(atob(d.encrypted),c=>c.charCodeAt(0)));
 return JSON.parse(new TextDecoder().decode(plain));
}
async function configure(env,b){
 if(b.enabled===false){await commit(env,[write('gateway_private/active',{enabled:false})]);return {enabled:false}}
 check(['test','live'].includes(b.mode)&&safe(b.key,120)&&safe(b.salt,200),'Enter the correct PayU settings.');
 const key=await crypto.subtle.importKey('raw',Uint8Array.from(atob(env.CONFIG_KEY),c=>c.charCodeAt(0)),'AES-GCM',false,['encrypt']);
 const iv=crypto.getRandomValues(new Uint8Array(12)),version=random();
 const encrypted=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,encoder.encode(JSON.stringify({key:b.key.trim(),salt:b.salt.trim(),mode:b.mode})));
 await commit(env,[write('gateway_private/'+version,{iv:btoa(String.fromCharCode(...iv)),encrypted:btoa(String.fromCharCode(...new Uint8Array(encrypted)))},{exists:false}),write('gateway_private/active',{enabled:true,version,mode:b.mode})]);
 return {enabled:true,mode:b.mode};
}
export async function requestHash(f,salt){return hash([f.key,f.txnid,f.amount,f.productinfo,f.firstname,f.email,...Array(10).fill(''),salt].join('|'))}
export async function responseHash(f,salt){
 const extra=f.additionalCharges||f.additional_charges;
 return hash([...(extra?[extra]:[]),salt,f.status,...Array(5).fill(''),...['udf5','udf4','udf3','udf2','udf1'].map(k=>f[k]||''),f.email,f.firstname,f.productinfo,f.amount,f.txnid,f.key].join('|'));
}
function deliveryDate(days){return new Date(Date.now()+(days*24+5.5)*3600000).toISOString().slice(0,10)}
async function quote(env,b){
 const a=b.address||{};for(const k of ['name','email','phone','street','area','city','state','pin'])check(safe(a[k],k==='street'?200:150),'Complete your delivery address.');
 check(/^[6-9]\d{9}$/.test(a.phone)&&/^[1-9]\d{5}$/.test(a.pin)&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(a.email),'Check your phone, email and PIN.');
 check(Array.isArray(b.items)&&b.items.length>0&&b.items.length<=5,'Review cart items.');
 const unique=new Set();const items=await Promise.all(b.items.map(async i=>{
 check(id(i.id)&&!unique.has(i.id)&&Number.isInteger(i.qty)&&i.qty>=1&&i.qty<=10,'Invalid item quantity.');unique.add(i.id);
 const p=await doc(env,'public_products/'+i.id);check(p?.available&&Number.isSafeInteger(p.stock_quantity)&&p.stock_quantity>=i.qty&&p.price>0,'An item is unavailable.');
 return {id:i.id,qty:i.qty,unit:Math.round(p.price*100),name:p.name};
 }));
 const [policy,pin]=await Promise.all([doc(env,'public_checkout/delivery'),doc(env,'public_delivery/'+a.pin)]);
 const rate=pin||{active:policy?.allIndia,days:policy?.defaultDays,charge:policy?.defaultCharge};
 check(rate.active===true&&Number.isFinite(rate.charge)&&rate.charge>=0&&Number.isInteger(rate.days)&&rate.days>=1&&rate.days<=90,'Delivery unavailable for this PIN.');
 const subtotal=items.reduce((s,i)=>s+i.qty*i.unit,0),delivery=Math.round(rate.charge*100),total=subtotal+delivery;
 check(total===b.total,'Price or delivery changed. Review checkout again.');
 return {address:Object.fromEntries(['name','email','phone','street','area','city','state','pin'].map(k=>[k,a[k]])),items,subtotal,delivery,total,days:rate.days,eta:deliveryDate(rate.days)};
}
async function approved(env,token){
 check(/^[a-f0-9]{32}$/.test(token),'Invalid design link.');
 const link=await doc(env,'gateway_design_links/'+token);check(link&&link.expires>Date.now(),'Design link expired.');
 const d=await doc(env,'room_requests/'+link.designId);
 check(d?.designPaymentStatus==='Approved'&&d.status==='Received'&&[49900,199900].includes(d.designFee)&&d.designFee===link.fee,'Design is not awaiting payment.');
 return {designId:link.designId,total:d.designFee,productinfo:d.service+' design',phone:d.phone||d.whatsapp};
}
async function begin(env,b,origin){
 const cfg=await doc(env,'gateway_private/active');check(cfg?.enabled,'Use the available manual payment method.');
 if(cfg.mode==='live')check((await doc(env,'public_checkout/control'))?.live===true,'Live checkout is paused.');
 const c=await credentials(env,cfg.version);let data;
 if(b.designToken){const d=await approved(env,b.designToken);check(safe(b.name,100)&&safe(b.email)&&/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(b.email)&&/^[6-9]\d{9}$/.test(b.phone),'Enter your name, email and WhatsApp number.');data={...d,address:{name:b.name,email:b.email,phone:b.phone}}}
 else data=await quote(env,b);
 check(/^[a-f0-9]{32}$/.test(b.attempt),'Checkout attempt missing.');
 const txnid=(await hash('styvoa|'+b.attempt)).slice(0,24),path='gateway_attempts/'+txnid;
 const fingerprint=await hash(JSON.stringify([data,b.designToken||'',cfg.version]));
 let record=await doc(env,path);
 if(!record){const number='STY-'+random().slice(0,8).toUpperCase();const order={...data,sendReceipt:b.sendReceipt===true,number,version:cfg.version,fingerprint,mode:c.mode,state:'pending',created:Date.now()};
 const writes=[write(path,order,{exists:false}),write('gateway_numbers/'+number,{txnid},{exists:false})];
 if(data.designId){const lock='gateway_design_locks/'+data.designId;const prior=await doc(env,lock);
 if(prior){const previous=await doc(env,'gateway_attempts/'+prior.txnid);check(previous?.state==='failed','A payment is already open for this design.');writes.push(write(lock,{txnid},{updateTime:prior._version}))}else writes.push(write(lock,{txnid},{exists:false}))}
 await commit(env,writes);record=order}
 check(record.fingerprint===fingerprint&&record.state==='pending','Start a new checkout or track your existing order.');
 const f={key:c.key,txnid,amount:(record.total/100).toFixed(2),productinfo:record.productinfo||'Styvoa home order',firstname:record.address.name,email:record.address.email,phone:record.address.phone,surl:origin+'/callback/success',furl:origin+'/callback/failure'};
 f.hash=await requestHash(f,c.salt);return {action:PAY[c.mode],fields:f,number:record.number};
}
async function callback(env,f,ctx){
 check(/^[a-f0-9]{24}$/.test(f.txnid),'Unknown payment.');
 const path='gateway_attempts/'+f.txnid,record=await doc(env,path);check(record,error);
 const c=await credentials(env,record.version);
 check(f.key===c.key&&f.amount===(record.total/100).toFixed(2)&&f.firstname===record.address.name&&f.email===record.address.email&&f.productinfo===(record.productinfo||'Styvoa home order'),error);
 check(typeof f.hash==='string'&&/^[a-f0-9]{128}$/i.test(f.hash)&&await responseHash(f,c.salt)===f.hash.toLowerCase(),error);
 if(record.state==='paid')return record.number;
 const command='verify_payment';
 const res=await fetch(VERIFY[c.mode],{method:'POST',body:new URLSearchParams({key:c.key,command,var1:f.txnid,hash:await hash([c.key,command,f.txnid,c.salt].join('|'))}),signal:AbortSignal.timeout(8000)});
 check(res.ok,'Verification pending.');const detail=(await res.json()).transaction_details?.[f.txnid];check(detail,'Verification pending.');
 if(detail.status==='failure'){if(record.state!=='failed')await commit(env,[write(path,{state:'failed'},{updateTime:record._version},true)]);return record.number}
 check(f.status==='success'&&detail.status==='success'&&detail.unmappedstatus==='captured'&&String(detail.mihpayid)===f.mihpayid&&Math.round(Number(detail.transaction_amount??detail.amt)*100)===record.total,'Payment verification pending.');
 const writes=[write(path,{state:'paid',paidAt:Date.now(),paymentId:f.mihpayid},{updateTime:record._version},true)];
 if(c.mode==='live'&&record.designId){
 const d=await doc(env,'room_requests/'+record.designId);check(d?.designPaymentStatus==='Approved','Design needs owner review.');
 writes.push(write('room_requests/'+record.designId,{designPaymentStatus:'Verified',gatewayPaymentId:f.mihpayid},{updateTime:d._version},true));
 }else if(c.mode==='live'){
 const a=record.address,items=record.items.map(({id,qty,unit})=>({id,qty,unit}));
 const created={timestampValue:new Date(record.created).toISOString()};
 const req=write('checkout_requests/'+f.txnid,{...a,uid:'payu-'+f.txnid,items,subtotal:record.subtotal,delivery:record.delivery,total:record.total,days:record.days,method:'payu',live:true},{exists:false});req.update.fields.createdAt=created;
 const order=write('orders/'+f.txnid,{customerName:a.name,customerMobile:a.phone,customerEmail:a.email,address:[a.street,a.area,a.city,a.state,a.pin].join(', '),pin:a.pin,itemsText:record.items.map(i=>i.name+' × '+i.qty).join('\n'),itemsTotal:record.subtotal/100,deliveryCharge:record.delivery/100,total:record.total/100,status:'Accepted',paymentStatus:'Verified',claimedMethod:'PayU',claimedUtr:f.mihpayid,checkoutRequestId:f.txnid,orderNumber:record.number},{exists:false});order.update.fields.createdAt=created;writes.push(req,order);
 for(const i of items){
 const [p,pub]=await Promise.all([doc(env,'products/'+i.id),doc(env,'public_products/'+i.id)]);
 if(p&&Number.isInteger(p.stock)){const stock=Math.max(0,p.stock-i.qty);writes.push(write('products/'+i.id,{stock},{updateTime:p._version},true));if(pub)writes.push(write('public_products/'+i.id,{stock_quantity:stock,available:stock>0&&pub.available===true},{updateTime:pub._version},true))}
 }
 }
 if(record.sendReceipt===true && c.mode==='live' && env.WHATSAPP_TOKEN && env.WHATSAPP_PHONE_ID && env.WHATSAPP_RECEIPT_TEMPLATE){
   const queue='gateway_receipts/'+f.txnid;
   writes.push(write(queue,{state:'queued',number:record.number},{exists:false}));
   await commit(env,writes);
   ctx.waitUntil(sendReceipt(env,queue,record));
 }else await commit(env,writes);
 return record.number;
}
async function sendReceipt(env,path,r){
 const result=await fetch('https://graph.facebook.com/'+(env.WHATSAPP_API_VERSION||'v23.0')+'/'+encodeURIComponent(env.WHATSAPP_PHONE_ID)+'/messages',{method:'POST',headers:{Authorization:'Bearer '+env.WHATSAPP_TOKEN,'Content-Type':'application/json'},body:JSON.stringify({messaging_product:'whatsapp',to:'91'+r.address.phone,type:'template',template:{name:env.WHATSAPP_RECEIPT_TEMPLATE,language:{code:env.WHATSAPP_LANGUAGE||'en'},components:[{type:'body',parameters:[{type:'text',text:r.number},{type:'text',text:(r.total/100).toFixed(2)}]}]}})});
 await commit(env,[write(path,{state:result.ok?'submitted':'delivery_error'},null,true)]);
}
const headers={'Access-Control-Allow-Origin':SITE,'Access-Control-Allow-Headers':'Content-Type, Authorization','Access-Control-Allow-Methods':'POST, OPTIONS','Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'};
export default {async fetch(request,env,ctx){
 const {pathname,origin}=new URL(request.url);
 const json=(v,status=200)=>Response.json(v,{status,headers});
 if(request.method==='OPTIONS')return new Response(null,{headers});
 try{
 check(request.method==='POST','Use POST.');
 if(['/callback/success','/callback/failure'].includes(pathname)){
 const f=Object.fromEntries(await request.formData());const number=await callback(env,f,ctx);
 return new Response(null,{status:303,headers:{...headers,Location:SITE+'/order-status.html#'+number}});
 }
 check(request.headers.get('Origin')===SITE,'Storefront origin required.');
 if(['/_track','/_begin','/_manual','/_design'].includes(pathname)){
 const ip=request.headers.get('CF-Connecting-IP')||'local';
 check((await env.REQUEST_LIMIT.limit({key:pathname+':'+ip})).success,'Too many requests. Please try again shortly.');
 }
 const b=await request.json();
 if(pathname==='/_methods'){const c=await doc(env,'gateway_private/active');return json({enabled:c?.enabled===true,mode:c?.mode||null})}
 if(pathname==='/_settings'){await owner(request,env);return json(await configure(env,b))}
 if(pathname==='/_designLink'){await owner(request,env);check(id(b.id),'Invalid design reference.');const d=await doc(env,'room_requests/'+b.id);check(d?.designPaymentStatus==='Approved'&&d.status==='Received','Approve this design first.');const token=random();await commit(env,[write('gateway_design_links/'+token,{designId:b.id,fee:d.designFee,expires:Date.now()+14*86400000},{exists:false})]);return json({url:SITE+'/design-payment.html#pay='+token})}
 if(pathname==='/_design'){const d=await approved(env,b.token);return json({service:d.productinfo,total:d.total})}
 if(pathname==='/_begin')return json(await begin(env,b,origin));
 if(pathname==='/_manual'){
 check(/^[a-f0-9]{32}$/.test(b.id),'Unknown order.');const r=await doc(env,'checkout_requests/'+b.id);
 check(r&&r.phone===b.phone,'Unknown order.');const alias='gateway_manual/'+b.id;let n=await doc(env,alias);
 if(!n){const number='STY-'+random().slice(0,8).toUpperCase();await commit(env,[write(alias,{number},{exists:false}),write('gateway_numbers/'+number,{manual:b.id},{exists:false})]);n={number}}
 return json({number:n.number})
 }
 if(pathname==='/_track'){
 check(/^STY-[0-9A-F]{8}$/.test(b.number)&&/^[6-9]\d{9}$/.test(b.phone),'Enter your order number and WhatsApp number.');
 const n=await doc(env,'gateway_numbers/'+b.number);check(n,'No matching order.');
 const r=await doc(env,n.manual?'checkout_requests/'+n.manual:'gateway_attempts/'+n.txnid);check(r&&(r.address?.phone||r.phone)===b.phone,'No matching order.');
 const o=await doc(env,'orders/'+(n.manual||n.txnid));
 return json({number:b.number,total:r.total,eta:r.eta||null,state:o?.status||(n.manual?'Payment under review':r.state),payment:o?.paymentStatus||(n.manual?'Manual verification':r.state),test:r.mode==='test'||r.live===false})
 }
 throw Error('Unknown route.');
 }catch(e){const msg=e instanceof Error?e.message:'Request failed';return json({error:msg.length<130?msg:'Request could not be completed.'},400)}
}};
