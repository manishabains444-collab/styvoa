"""Publish only the customer project section of the existing homepage."""
import gzip
import hashlib
import json
import re
import subprocess
import time
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

SITE = "https://styvoa.web.app"
SERVICE = "https://firebasehosting.googleapis.com/v1beta1/"
TICKET = "/help.html#raise-ticket"
token = None

def get(url):
    with urlopen(url, timeout=60) as response:
        return response.read()

def api(path, method="GET", body=None):
    request = Request(SERVICE + path, method=method,
                      headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
                      data=json.dumps(body).encode() if body is not None else None)
    with urlopen(request, timeout=90) as response:
        return json.loads(response.read() or b"{}")

def current():
    return api("sites/styvoa/channels/live/releases?pageSize=1")["releases"][0]["version"]["name"]

def file_map(version):
    files = {}
    page = ""
    while True:
        result = api(version + "/files?" + urlencode({"pageSize": 1000, "pageToken": page}))
        files.update({f["path"]: f["hash"] for f in result.get("files", [])})
        page = result.get("nextPageToken")
        if not page:
            return files







import sys
from html import escape
from urllib.parse import urlsplit

def render(projects):
    cards=[]
    for p in projects:
        if p.get('approved_for_publication') is not True:
            continue
        pics=[]
        for key in ('before','after'):
            src=p[key].strip()
            if urlsplit(src).scheme!='https' or not urlsplit(src).hostname:
                raise ValueError('Supply public HTTPS photo URLs')
            pics.append('<figure><img loading="lazy" src="'+escape(src,quote=True)+'" alt="'+key.capitalize()+' room photograph"><figcaption>'+key.capitalize()+'</figcaption></figure>')
        name,city,feedback=[escape(p[k].strip()) for k in ('customer_name','city','testimonial')]
        if not all((name,city,feedback)): raise ValueError('Supply customer name, city and feedback')
        cards.append('<article class="customer-story"><div class="room-pair">'+''.join(pics)+'</div><blockquote>'+feedback+'</blockquote><p>'+name+' · '+city+'</p></article>')
    css='<style>#customer-projects .room-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}#customer-projects figure{margin:0}#customer-projects img{display:block;width:100%;height:auto;border-radius:.6rem}#customer-projects figcaption{margin-top:.4rem}#customer-projects blockquote{margin:1.25rem 0 .5rem;font-size:1.15em}#customer-projects .customer-story{padding-block:1.5rem;border-top:1px solid currentColor}@media(max-width:540px){#customer-projects .room-pair{grid-template-columns:1fr}}</style>'
    return '<section class="svc-section" id="customer-projects">'+css+'<h2>Customer projects &amp; testimonials</h2>'+(''.join(cards) or '<p>As customers share their completed rooms, you’ll find their before-and-after photos and feedback here.</p>')+'</section>'

def patch(page,projects):
    section=re.compile(r'<section\b[^>]*\bid=["\']customer-projects["\'][^>]*>.*?</section>',re.S|re.I)
    matches=list(section.finditer(page))
    if len(matches)==1:
        if projects is None and '<article' in matches[0][0]:return page
        return section.sub(lambda m:render(projects or []),page,count=1)
    anchor='<section class="svc-section" id="design-request">'
    if matches or page.count(anchor)!=1:raise ValueError('Cannot uniquely locate customer project section')
    return page.replace(anchor,render(projects or [])+anchor,1)

RULE="    match /customer_profiles/{uid} {\n      allow get: if request.auth != null && request.auth.uid == uid;\n      allow create, update: if request.auth != null && request.auth.uid == uid\n        && request.auth.token.email_verified == true\n        && request.auth.token.firebase.identities.keys().hasAny(['google.com'])\n        && request.resource.data.keys().hasAll(['firstName','lastName','mobile','email','updatedAt'])\n        && request.resource.data.keys().hasOnly(['firstName','lastName','mobile','email','updatedAt'])\n        && request.resource.data.firstName is string && request.resource.data.firstName.size() > 0 && request.resource.data.firstName.size() <= 80\n        && request.resource.data.lastName is string && request.resource.data.lastName.size() <= 80\n        && request.resource.data.mobile is string && request.resource.data.mobile.matches('^[6-9][0-9]{9}$')\n        && request.resource.data.email == request.auth.token.email && request.resource.data.updatedAt == request.time;\n    }\n"
PROFILE="let savedProfile=null,profileRead=0;\nfunction activeMember(u,g){return generation===g && auth.currentUser?.uid===u.uid && !u.isAnonymous}\nfunction profileUI(u,g,data){\n const section=$('memberDetails');section.hidden=false;section.replaceChildren();\n const next=new URLSearchParams(location.search).get('next')==='design-payment'?'/design-payment.html':null;\n const hideOther=hide=>{for(const id of ['addresses','orders'])$(id).closest('section').hidden=hide};\n const edit=()=>{\n   section.replaceChildren();hideOther(!data);\n   const form=el('form'),heading=el('h3',data?'Edit profile':'Complete your profile');\n   form.append(heading);const name=(u.displayName||'').trim().split(/\\s+/);\n   const fields=[['firstName','First name','given-name',data?.firstName??name.shift()??''],['lastName','Last name (optional)','family-name',data?.lastName??name.join(' ')],['mobile','Mobile number (+91)','tel-national',data?.mobile||''],['email','Google email','email',u.email||'']];\n   for(const [key,title,hint,value] of fields){\n    const label=el('label',title),i=el('input');i.id='member-'+key;label.htmlFor=i.id;i.name=key;i.autocomplete=hint;i.value=value;i.required=key!=='lastName';i.maxLength=80;\n    if(key==='mobile'){i.type='tel';i.inputMode='tel';i.maxLength=20;i.placeholder='10-digit mobile number'}\n    if(key==='email'){i.type='email';i.readOnly=true}\n    form.append(label,i)\n   }\n   const submit=el('button',data?'Save changes':'Save and continue'),msg=el('p');msg.setAttribute('role','status');form.append(submit,msg);\n   if(data)form.append(button('Cancel',()=>profileUI(u,g,data)));\n   form.onsubmit=async ev=>{ev.preventDefault();if(!activeMember(u,g)||submit.disabled)return;\n     const firstName=form.elements.firstName.value.trim(),lastName=form.elements.lastName.value.trim(),mobile=form.elements.mobile.value.replace(/[\\s()-]/g,'').replace(/^(?:\\+91|0091)(?=[6-9]\\d{9}$)/,'');\n     if(!firstName||!/^[6-9]\\d{9}$/.test(mobile)){msg.textContent='Enter your first name and a valid 10-digit Indian mobile number.';return}\n     const values={firstName,lastName,mobile,email:u.email};submit.disabled=true;msg.textContent='Saving…';\n     try{await setDoc(doc(db,'customer_profiles',u.uid),{...values,updatedAt:serverTimestamp()});if(!activeMember(u,g))return;savedProfile=values;if(next){location.replace(next);return}profileUI(u,g,values);await refresh()}\n     catch(err){if(activeMember(u,g)){msg.textContent='Your profile could not be saved. Please try again.';submit.disabled=false}}\n   };section.append(form)\n };\n if(!data){edit();return}\n hideOther(false);section.append(el('strong',[data.firstName,data.lastName].filter(Boolean).join(' ')),el('p','Mobile: +91 '+data.mobile),el('p',u.email),button('Edit profile',edit))\n}\nasync function memberStart(u,g){\n if(!activeMember(u,g)){if(g===generation)await refresh();return}\n const ticket=++profileRead,box=$('memberDetails');box.hidden=false;box.replaceChildren(el('p','Loading your profile…'));\n for(const id of ['addresses','orders'])$(id).closest('section').hidden=true;\n try{const snap=await getDocFromServer(doc(db,'customer_profiles',u.uid));if(!activeMember(u,g)||ticket!==profileRead)return;\n savedProfile=snap.exists()?snap.data():null;\n if(savedProfile&&new URLSearchParams(location.search).get('next')==='design-payment'){location.replace('/design-payment.html');return}\n profileUI(u,g,savedProfile);if(savedProfile)await refresh();else notice('Confirm your details to finish setting up your account.')\n }catch(err){if(activeMember(u,g)&&ticket===profileRead)box.replaceChildren(el('p','Unable to load your profile.'),button('Try again',()=>memberStart(u,g)))}\n}\n"
def install_rules():
    root='https://firebaserules.googleapis.com/v1/'
    release='projects/styvoa/releases/cloud.firestore'
    def call(path,method='GET',data=None):
        req=Request(root+path,method=method,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},data=json.dumps(data).encode() if data else None)
        with urlopen(req,timeout=90) as r:return json.load(r)
    before=call(release)['rulesetName']
    source=call(before)['source']
    files=[f for f in source['files'] if 'match /databases/' in f['content']]
    if len(files)!=1:raise RuntimeError('Cannot identify active Firestore rules')
    f=files[0];original=f['content']
    if RULE in original:return
    if '/customer_profiles/' in original:raise RuntimeError('Existing project permissions need review')
    pattern=r'match\s+/databases/\{database\}/documents\s*\{'
    if len(re.findall(pattern,original))!=1:raise RuntimeError('Unexpected rules structure')
    f['content']=re.sub(pattern,lambda m:m[0]+'\n'+RULE,original,count=1)
    f.pop('fingerprint',None)
    new=call('projects/styvoa/rulesets','POST',{'source':source})['name']
    if call(release)['rulesetName']!=before:raise RuntimeError('Rules changed during preparation')
    call(release,'PATCH',{'release':{'name':release,'rulesetName':new},'updateMask':'rulesetName'})


def replace_one(s,a,b):
    if s.count(a)!=1:raise ValueError('Account structure changed: '+a[:48])
    return s.replace(a,b,1)
def patch(html,code,design):
    if 'id="memberDetails"' not in html:
        html=replace_one(html,'<p id="profile"></p>','<p id="profile"></p><div id="memberDetails" hidden></div>')
        html=replace_one(html,'</head>','<style>#memberDetails form{display:grid;max-width:480px;gap:7px}#memberDetails input{box-sizing:border-box;width:100%;font:inherit;padding:10px;min-height:44px}#memberDetails button{min-height:44px;justify-self:start}#memberDetails input[readonly]{background:#f1f3f0}</style></head>')
    if 'async function memberStart' not in code:
        code=replace_one(code,"onAuthStateChanged(auth,async u=>",PROFILE+"\nonAuthStateChanged(auth,async u=>")
        code=replace_one(code,"user=u;editing=null;","user=u;editing=null;savedProfile=null;++profileRead;$('memberDetails').hidden=true;$('memberDetails').replaceChildren();for(const id of ['addresses','orders'])$(id).closest('section').hidden=false;")
        code=replace_one(code,"if(g===generation)await refresh()}catch(e){if(g===generation)notice('Connection failed.","if(g===generation)await memberStart(u,g)}catch(e){if(g===generation)notice('Connection failed.")
        code=replace_one(code,"notice('Guest account linked. Your guest orders stay in this account.')","notice('Guest account linked.');await u.getIdToken(true);await memberStart(u,generation)")
        code=replace_one(code,"inputs[key].value=data[key]||''","inputs[key].value=data[key]||(!id&&savedProfile?(key==='phone'?savedProfile.mobile:key==='name'?[savedProfile.firstName,savedProfile.lastName].filter(Boolean).join(' '):''):'')")
    if 'next=design-payment' not in design:
        design=replace_one(design,"signInWithPopup(auth,new GoogleAuthProvider()).catch","signInWithPopup(auth,new GoogleAuthProvider()).then(async result=>{await getToken(check,false);const p=await getDocFromServer(doc(db,'customer_profiles',result.user.uid));if(!p.exists())location.assign('/account.html?next=design-payment')}).catch")
    old="try{await getToken(check,false);if(g===generation)await memberStart(u,g)}catch(e){if(g===generation)notice('Connection failed. Please refresh.')}"
    if old in code:
        code=code.replace(old,"if(!u.isAnonymous){$('memberDetails').hidden=false;$('memberDetails').replaceChildren(el('p','Opening your customer profile…'));}try{await getToken(check,false);if(g===generation)await memberStart(u,g)}catch(e){if(g===generation){notice('Profile connection failed.');if(!u.isAnonymous)$('memberDetails').replaceChildren(el('p','Your profile could not load.'),button('Retry profile',()=>memberStart(u,g)));}}")
    html,count=re.subn(r'(src=["\'])/account(?:-profile-[0-9a-f]+)?\.js(?:\?[^"\']*)?(["\'])',lambda m:m[1]+'/account-profile-'+hashlib.sha256(code.encode()).hexdigest()[:16]+'.js'+m[2],html,count=1)
    if count!=1:raise ValueError('Account page has a different sign-in module. Release not published.')
    return html,code,design
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    names=['/account.html','/account.js','/design-payment.js']
    before=[get(SITE+p+'?version='+old.split('/')[-1]).decode() for p in names]
    for p,src,out in zip(names,before,patch(*before)):
        if src!=out:changes[p]=out.encode()
    html,client,_=patch(*before)
    asset='/account-profile-'+hashlib.sha256(client.encode()).hexdigest()[:16]+'.js'
    if asset not in paths:changes[asset]=client.encode()
    install_rules()
    if not changes:
        print('PROFILE LOGIN V2 LIVE', SITE+'/account.html?profile='+asset[17:33]);return
    packed = {path: gzip.compress(value, mtime=0) for path, value in changes.items()}
    hashes = {p: hashlib.sha256(v).hexdigest() for p, v in packed.items()}
    config = api(old).get("config", {})
    version = api("sites/styvoa/versions", "POST", {"config": config})["name"]
    expected = {**paths, **hashes}
    chunks = list(expected.items())
    uploads = {hashes[p]: data for p, data in packed.items()}
    for offset in range(0, len(chunks), 500):
        result = api(version + ":populateFiles", "POST", {"files": dict(chunks[offset:offset+500])})
        for digest in result.get("uploadRequiredHashes", []):
            req = Request(result["uploadUrl"] + "/" + digest, data=uploads[digest],
                          headers={"Authorization":"Bearer " + token,"Content-Type":"application/octet-stream"})
            with urlopen(req, timeout=90) as response:
                response.read()
    api(version + "?updateMask=status", "PATCH", {"status":"FINALIZED"})
    if file_map(version) != expected or current() != old:
        raise RuntimeError("Live version or file list changed. No release published.")
    api("sites/styvoa/channels/live/releases?" + urlencode({"versionName":version}), "POST",
        {"message":"Add customer profile after Google sign-in"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print('PROFILE LOGIN V2 LIVE', SITE+'/account.html?profile='+hashlib.sha256(client.encode()).hexdigest()[:16])

if __name__=="__main__": publish()

