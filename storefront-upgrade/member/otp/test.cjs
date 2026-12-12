const assert=require('node:assert/strict'), vm=require('node:vm'),crypto=require('node:crypto');
const state=new Map();
let now=1800000000000,mail,counter=0,remaining=10;
const cfg={project:'password-only',key:'test',secret:'secret',p:{
 getProperty:k=>state.get(k),setProperty:(k,v)=>state.set(k,v),getProperties:()=>Object.fromEntries(state),deleteProperty:k=>state.delete(k)}};
const ctx={
 Utilities:{getUuid:()=>crypto.randomUUID(),computeHmacSha256Signature:(s,k)=>Array.from(crypto.createHmac('sha256',k).update(s).digest()),
 base64DecodeWebSafe:t=>Buffer.from(t,'base64url'),newBlob:v=>({getDataAsString:()=>v.toString()})},
 LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},
 MailApp:{getRemainingDailyQuota:()=>remaining,sendEmail:m=>{mail=m;counter++}},Date:{now:()=>now}
};
vm.createContext(ctx);
vm.runInContext(require('node:fs').readFileSync(__dirname+'/Code.gs','utf8'),ctx);
let existing=[],created;
ctx.post_=(url,body)=>{
 if(url.includes('accounts:lookup?key'))return {users:[{email:'customer@example.invalid',localId:'source'}]};
 if(url.endsWith('accounts:lookup'))return {users:existing};
 if(url.endsWith('/accounts'))return created=body;
 if(url.endsWith(':signJwt')){assert.match(JSON.parse(body.payload).uid,/^styMail_/);return {signedJwt:'mock'}}
 throw Error('unexpected URL');
};
const send=(extra={})=>{
 const payload={aud:cfg.project,iss:'https://securetoken.google.com/'+cfg.project,firebase:{sign_in_provider:'password'},
 sub:'source',email:'customer@example.invalid',auth_time:now/1000,...extra};
 return ctx.issue_(cfg,{token:'x.'+Buffer.from(JSON.stringify(payload)).toString('base64url')+'.x',email:'attacker@example.invalid'});
};
const otp=()=>mail.body.match(/\d{6}/)[0];
const check=(session,code=otp())=>ctx.verify_(cfg,{session,code});
assert.throws(()=>send({aud:'styvoa'}));
assert.throws(()=>send({firebase:{sign_in_provider:'anonymous'}}));
assert.throws(()=>send({email:'other@example.invalid'}));
assert.throws(()=>send({auth_time:now/1000-601}));
assert.equal(counter,0);
let s=send().session;
assert.equal(mail.to,'customer@example.invalid');
assert.equal(send().error,'slow');
assert.equal(check(s).token,'mock');
assert.equal(check(s).error,'invalid');
assert.equal(created.emailVerified,true);
existing=[created];
now+=61000;s=send().session;
const bad=otp()==='123456'?'222222':'123456';
for(let i=0;i<5;i++)assert.equal(check(s,bad).error,'invalid');
assert.equal(check(s).error,'invalid');
now+=61000;s=send().session;
now+=300001;assert.equal(check(s).error,'invalid');
s=send().session;
now+=61000;let other=send().session;
assert.equal(check(s).error,'invalid');
assert.equal(check(other).token,'mock');
existing=[{...created,localId:'google-or-admin'}];
now+=61000;assert.equal(check(send().session).error,'google');
now+=61000;assert.equal(send().error,'slow');
now+=86400000;remaining=0;assert.equal(send().error,'quota');
console.log('Password proof, OTP expiry, attempts, replay, quotas and UID isolation passed');
