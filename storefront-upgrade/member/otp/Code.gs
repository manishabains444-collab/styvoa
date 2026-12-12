// Separate Apps Script web app, never append to the PayU script.
const STORE = 'styvoa';
const IAM_USER = 'styvoa-email-login@styvoa.iam.gserviceaccount.com';
const ID_API = 'https://identitytoolkit.googleapis.com/v1/';
const TTL = 300000;
function settings_() {
  const p=PropertiesService.getScriptProperties();
  const project=p.getProperty('PASSWORD_PROJECT'), key=p.getProperty('PASSWORD_WEB_KEY'), secret=p.getProperty('OTP_SECRET');
  if (!project || !/^[a-z][a-z0-9-]{4,28}[a-z0-9]$/.test(project) || project===STORE ||
      !/^AIza[\w-]{35}$/.test(key||'') || !/^[a-f0-9]{64}$/.test(secret||'')) throw Error('setup');
  return {p,project,key,secret};
}
function post_(url,data,admin) {
  const r=UrlFetchApp.fetch(url,{method:'post',contentType:'application/json',
    payload:JSON.stringify(data),muteHttpExceptions:true,followRedirects:false,
    headers:admin?{Authorization:'Bearer '+ScriptApp.getOAuthToken()}:{}});
  if (r.getResponseCode()!==200) throw Error('upstream');
  return JSON.parse(r.getContentText());
}
function json_(data) {
  return ContentService.createTextOutput(JSON.stringify(data)).setMimeType(ContentService.MimeType.JSON);
}
function doGet() {
  try { const cfg=settings_(); if(cfg.p.getProperty('CHECKED')!==digest_(cfg,cfg.project+cfg.key)) throw Error('setup'); return json_({version:37,project:cfg.project,webKey:cfg.key}); }
  catch (_) { return json_({error:'setup'}); }
}
function doPost(e) {
  try {
    const b=JSON.parse(e.postData.contents);
    if (b.op==='send') return json_(issue_(settings_(),b));
    if (b.op==='verify') return json_(verify_(settings_(),b));
  } catch (_) { return json_({error:'unavailable'}); }
  return json_({error:'invalid'});
}
function locked_(fn) {
  const lock=LockService.getScriptLock();
  lock.waitLock(5000);
  try {return fn()} finally {lock.releaseLock()}
}
function digest_(cfg,text) {
  return Utilities.computeHmacSha256Signature(text,cfg.secret).map(n=>(n&255).toString(16).padStart(2,'0')).join('');
}
function passwordIdentity_(cfg,token) {
  if (typeof token!=='string'||token.length>8192||token.split('.').length!==3) throw Error('token');
  // Firebase validates the ID token first. Never trust client-supplied email or UID.
  const u=post_(ID_API+'accounts:lookup?key='+cfg.key,{idToken:token},false).users[0];
  const t=JSON.parse(Utilities.newBlob(Utilities.base64DecodeWebSafe(token.split('.')[1])).getDataAsString());
  const age=Date.now()/1000-t.auth_time;
  if (t.aud!==cfg.project || t.iss!=='https://securetoken.google.com/'+cfg.project ||
      t.firebase?.sign_in_provider!=='password'|| t.sub!==u.localId || u.disabled ||
      !Number.isFinite(age)||age< -60||age>600 || !u.email || u.email!==t.email ||
      !/^[^\s@<>;,]+@[^\s@<>;,]+$/.test(u.email)) throw Error('identity');
  return u.email.toLowerCase();
}
function issue_(cfg,b) {
  const email=passwordIdentity_(cfg,b.token);
  const tag=digest_(cfg,'mail:'+email);
  const key='otp:'+tag;
  const nonce=Utilities.getUuid();
  const session=tag+digest_(cfg,'challenge:'+nonce);
  const code=String(parseInt(digest_(cfg,'otp:'+nonce).slice(0,12),16)%1000000).padStart(6,'0');
  const blocked=locked_(()=>{
    const now=Date.now();
    const old=JSON.parse(cfg.p.getProperty(key)||'null');
    const day=Math.floor(now/86400000);
    if (old && (old.at+60000>now || (old.day===day && old.sent>=6))) return 'slow';
    if (MailApp.getRemainingDailyQuota()<1) return 'quota';
    const props=cfg.p.getProperties();
    for (const k of Object.keys(props)) if(k.startsWith('otp:') && JSON.parse(props[k]).at+86400000<now) cfg.p.deleteProperty(k);
    cfg.p.setProperty(key,JSON.stringify({day,at:now,sent:old?.day===day?old.sent+1:1,
      email,session,proof:digest_(cfg,session+':'+code),tries:5}));
    return '';
  });
  if (blocked) return {error:blocked};
  MailApp.sendEmail({to:email,subject:'Your Styvoa sign-in code',name:'Styvoa',
    body:'Your Styvoa code is '+code+'. It expires in 5 minutes. Do not share this code. If you did not request it, ignore this email.'});
  return {session};
}
function verify_(cfg,b) {
  if (typeof b.session!=='string'||!/^[a-f0-9]{128}$/.test(b.session)||
      typeof b.code!=='string'||!/^\d{6}$/.test(b.code)) return {error:'invalid'};
  const email=locked_(()=>{
    const key='otp:'+b.session.slice(0,64);
    const row=JSON.parse(cfg.p.getProperty(key)||'null');
    if (!row||row.session!==b.session||row.at+TTL<=Date.now()||row.tries<=0) return null;
    const good=row.proof===digest_(cfg,b.session+':'+b.code);
    row.tries=good?0:row.tries-1;
    const address=row.email;
    if (!row.tries) {delete row.proof;delete row.email;delete row.session}
    cfg.p.setProperty(key,JSON.stringify(row));
    return good?address:null;
  });
  return email?createSession_(email):{error:'invalid'};
}
function sign_(uid) {
  const now=Math.floor(Date.now()/1000);
  const jwt={iss:IAM_USER,sub:IAM_USER,aud:'https://identitytoolkit.googleapis.com/google.identity.identitytoolkit.v1.IdentityToolkit',
    iat:now,exp:now+180,uid,claims:{styvoaEmailOtp:true}};
  const response=post_('https://iamcredentials.googleapis.com/v1/projects/-/serviceAccounts/'+IAM_USER+':signJwt',
    {payload:JSON.stringify(jwt)},true);
  if (!response.signedJwt) throw Error('sign');
  return response.signedJwt;
}
function createSession_(email) {
  const users=post_(ID_API+'projects/'+STORE+'/accounts:lookup',{email:[email]},true).users||[];
  // Never mint tokens for admins, Google-only accounts, or a UID supplied by the browser.
  if (users.length>1) return {error:'google'};
  let uid;
  if (users.length) {
    const u=users[0];
    if (u.disabled||!u.emailVerified||u.email.toLowerCase()!==email||
        !/^styMail_[0-9a-f]{32}$/.test(u.localId)||u.customAttributes||u.mfaInfo?.length)
      return {error:'google'};
    uid=u.localId;
  } else {
    uid='styMail_'+Utilities.getUuid().replace(/-/g,'');
    const created=post_(ID_API+'projects/'+STORE+'/accounts',{localId:uid,email,emailVerified:true},true);
    if (created.localId!==uid) throw Error('create');
  }
  return {token:sign_(uid)};
}
// Run manually in the Apps Script editor to check permissions without sending mail.
function checkSetup() {
  const cfg=settings_();
  post_(ID_API+'projects/'+STORE+'/accounts:lookup',{localId:['styvoa-config-check']},true);
  sign_('styvoa-config-check');
  cfg.p.setProperty('CHECKED',digest_(cfg,cfg.project+cfg.key));
  console.log('Styvoa setup checked. Mail quota left: '+MailApp.getRemainingDailyQuota());
}
