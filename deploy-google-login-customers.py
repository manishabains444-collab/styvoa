import gzip, hashlib, json, re, subprocess, time
from urllib.request import Request, urlopen
from urllib.parse import urlencode
SITE='https://styvoa.web.app'
HOST='https://firebasehosting.googleapis.com/v1beta1/'
RULE='https://firebaserules.googleapis.com/v1/'
REL='projects/styvoa/releases/cloud.firestore'
WATCH="\nimport {onIdTokenChanged as watchCustomerLogin} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js';\nlet recordedLogin = '';\nwatchCustomerLogin(auth, async customer => {\n  if (!customer || customer.isAnonymous) { recordedLogin = ''; return; }\n  try {\n    await getToken(check, false);\n    const {claims} = await customer.getIdTokenResult();\n    if (claims.firebase?.sign_in_provider !== 'google.com' || !claims.email_verified) return;\n    const loginKey = customer.uid + ':' + claims.auth_time;\n    if (recordedLogin === loginKey || auth.currentUser?.uid !== customer.uid) return;\n    await setDoc(doc(db,'customer_logins',customer.uid), {\n      name: claims.name || '', email: claims.email, loginSeconds: claims.auth_time\n    });\n    recordedLogin = loginKey;\n  } catch (error) { console.warn('Customer login summary unavailable:',error.code || 'connection error'); }\n});\n"
SECTION="\n const signedIn = panel('Google login customers','Customer accounts that used Google sign-in. Click Refresh for the latest records.');\n filterTable(signedIn,[...d.customer_logins].sort((a,b)=>b.loginSeconds-a.loginSeconds),\n   ['Customer name','Email','Last Google login (India)'],r=>[\n     r.name || '—',r.email,\n     new Date(r.loginSeconds*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})\n   ]);\n"
RULES="\n    match /customer_logins/{uid} {\n      function verifiedLogin() {\n        let v = request.resource.data;\n        return request.auth != null && request.auth.uid == uid\n          && request.auth.token.firebase.sign_in_provider == 'google.com'\n          && request.auth.token.email_verified == true\n          && v.keys().hasOnly(['name','email','loginSeconds'])\n          && v.email == request.auth.token.email\n          && v.name == request.auth.token.get('name','')\n          && v.loginSeconds is int && v.loginSeconds == request.auth.token.auth_time;\n      }\n      allow create: if verifiedLogin();\n      allow update: if verifiedLogin() && request.resource.data.loginSeconds >= resource.data.loginSeconds;\n      allow read: if request.auth != null\n        && get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.role == 'owner'\n        && get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.active == true;\n    }\n"

def read(url):
    with urlopen(url,timeout=90) as r: return r.read()

def run():
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    def api(url,method='GET',obj=None):
        req=Request(url,method=method,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},data=json.dumps(obj).encode() if obj is not None else None)
        with urlopen(req,timeout=90) as r: return json.loads(r.read() or b'{}')
    def current():
        return api(HOST+'sites/styvoa/channels/live/releases?pageSize=1')['releases'][0]['version']['name']
    old=current()
    pages={}
    for path in ('/admin.html','/account.js','/help.js'):
        s=read(SITE+path+'?source='+old.split('/')[-1]).decode()
        if path=='/admin.html':
            source="Customers:['customers','checkout_requests','visitor_metrics']"
            marker=" const requests=[...d.checkout_requests]"
            if SECTION not in s:
                if s.count(source)!=1 or s.count(marker)!=1: raise SystemExit('Admin layout changed; stopped before deploy.')
                s=s.replace(source,source[:-1]+",'customer_logins']").replace(marker,SECTION+marker)
            scripts=re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>',s,re.S)
        else:
            if not all(x in s for x in ('getAuth(', 'getFirestore(', 'getToken(check','setDoc','doc(')): raise SystemExit('Login module changed: '+path)
            if WATCH not in s: s+=WATCH
            scripts=[s]
        for js in scripts: subprocess.run(['node','--input-type=module','--check'],input=js.encode(),check=True)
        pages[path]=s.encode()
    release=api(RULE+REL)
    source=api(RULE+release['rulesetName'])['source']
    files=[f for f in source['files'] if 'service cloud.firestore' in f['content']]
    if len(files)!=1: raise SystemExit('Firestore rules source ambiguous.')
    f=files[0]
    if RULES not in f['content']:
        root=r'match\s+/databases/\{database\}/documents\s*\{'
        if len(re.findall(root,f['content']))!=1 or '/customer_logins/' in f['content']: raise SystemExit('Rules require review.')
        f['content']=re.sub(root,lambda m:m[0]+RULES,f['content'],count=1)
        source={'files':[{'name':item['name'],'content':item['content']} for item in source['files']]}
        newrules=api(RULE+'projects/styvoa/rulesets','POST',{'source':source})['name']
    else: newrules=release['rulesetName']
    op=api(HOST+'sites/styvoa/versions:clone','POST',{'sourceVersion':old,'finalize':False,'exclude':{'regexes':['^'+re.escape(p)+'$' for p in pages]}})
    for _ in range(90):
        if op.get('done'): break
        time.sleep(2); op=api(HOST+op['name'])
    if not op.get('done') or 'error' in op: raise SystemExit('Hosting clone incomplete')
    v=op['response']['name']
    data={p:gzip.compress(b,mtime=0) for p,b in pages.items()}
    hashes={p:hashlib.sha256(b).hexdigest() for p,b in data.items()}
    up=api(HOST+v+':populateFiles','POST',{'files':hashes})
    for p,h in hashes.items():
        if h in up.get('uploadRequiredHashes',[]):
            req=Request(up['uploadUrl']+'/'+h,data=data[p],headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream'})
            with urlopen(req,timeout=90) as r: r.read()
    api(HOST+v+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if current()!=old or api(RULE+REL)['rulesetName']!=release['rulesetName']: raise SystemExit('Project changed during preparation; retry.')
    if newrules!=release['rulesetName']:
        api(RULE+REL,'PATCH',{'release':{'name':REL,'rulesetName':newrules},'updateMask':'rulesetName'})
    api(HOST+'sites/styvoa/channels/live/releases?'+urlencode({'versionName':v}),'POST',{'message':'Owner Customers view for Google sign-ins'})
    for path,data in pages.items():
        if read(SITE+path+'?verify='+str(time.time_ns()))!=data: raise SystemExit('Published; verification pending for '+path)
    print('GOOGLE LOGIN CUSTOMERS LIVE')
if __name__=='__main__': run()
