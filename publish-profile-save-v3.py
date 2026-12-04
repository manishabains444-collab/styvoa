"""Update the existing live account profile without replacing other site files."""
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








def replace_one(s,a,b):
    if s.count(a)!=1:
        raise RuntimeError('Unexpected live profile code: '+a[:65]+'; no release published.')
    return s.replace(a,b,1)

def patch(code):
    if 'styvoaProfileSaveV3' in code:
        return code
    code=replace_one(code,"Mobile number (+91)","Mobile number")
    code=replace_one(code,"i.inputMode='tel';i.maxLength=20;i.placeholder='10-digit mobile number'","i.inputMode='numeric';i.maxLength=24;i.placeholder='Enter 10-digit mobile number'")
    old=r"form.elements.mobile.value.replace(/[\s()-]/g,'').replace(/^(?:\+91|0091)(?=[6-9]\d{9}$)/,'')"
    new=r"form.elements.mobile.value.trim().replace(/[\s().-]/g,'').replace(/^(?:\+91|0091|91|0)(?=[6-9]\d{9}$)/,'')"
    code=replace_one(code,old,new)
    code=replace_one(code,"const submit=el('button',data?'Save changes':'Save and continue'),msg=el('p');","const submit=el('button',data?'Save changes':'Save and continue'),msg=el('p');submit.type='submit';form.noValidate=true;msg.style.color='#a12626';")
    code=replace_one(code,"if(!firstName||!/^[6-9]\\d{9}$/.test(mobile)){msg.textContent='Enter your first name and a valid 10-digit Indian mobile number.';return}","if(!firstName){msg.textContent='Enter your first name.';form.elements.firstName.focus();return}if(!/^[6-9]\\d{9}$/.test(mobile)){msg.textContent='Enter a valid 10-digit Indian mobile number.';form.elements.mobile.focus();return}form.elements.mobile.value=mobile;")
    code=replace_one(code,"try{await setDoc(doc(db,'customer_profiles',u.uid),","try{/* styvoaProfileSaveV3 */await u.getIdToken(true);await getToken(check,false);if(!activeMember(u,g))return;await setDoc(doc(db,'customer_profiles',u.uid),")
    code=replace_one(code,"msg.textContent='Your profile could not be saved. Please try again.';submit.disabled=false","const reason=String(err?.code||'unknown');console.error('Styvoa profile save:',reason);msg.textContent=reason.includes('permission-denied')?'Profile save permission denied. Please contact support. (permission-denied)':reason.includes('network')||reason.includes('unavailable')?'Connection unavailable. Please try again.':('Profile could not be saved. Please retry. ('+reason+')');submit.disabled=false")
    code=replace_one(code,"'Mobile: +91 '+data.mobile","'Mobile: '+data.mobile")
    return code

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    html=get(SITE+'/account.html?v='+old.split('/')[-1]).decode()
    pattern=r'(src=["\'])(/account(?:-profile-[0-9a-f]+)?\.js)(?:\?[^"\']*)?(["\'])'
    matches=list(re.finditer(pattern,html))
    if len(matches)!=1:
        raise RuntimeError('Cannot identify current account module; no release published.')
    asset=matches[0][2]
    if asset not in paths:
        raise RuntimeError('Account module missing in live version.')
    code=get(SITE+asset+'?v='+old.split('/')[-1]).decode()
    updated=patch(code)
    if updated==code:
        print('PROFILE SAVE V3 ALREADY LIVE')
        return
    filename='/account-profile-'+hashlib.sha256(updated.encode()).hexdigest()[:16]+'.js'
    html=re.sub(pattern,lambda m:m[1]+filename+m[3],html,count=1)
    changes={'/account.html':html.encode(),filename:updated.encode(),'/account.js':updated.encode()}
    packed={p:gzip.compress(value,mtime=0) for p,value in changes.items()}
    hashes={p:hashlib.sha256(v).hexdigest() for p,v in packed.items()}
    config=api(old).get('config',{})
    version=api('sites/styvoa/versions','POST',{'config':config})['name']
    expected={**paths,**hashes}
    chunks=list(expected.items())
    uploads={hashes[p]:data for p,data in packed.items()}
    for offset in range(0,len(chunks),500):
        result=api(version+':populateFiles','POST',{'files':dict(chunks[offset:offset+500])})
        for digest in result.get('uploadRequiredHashes',[]):
            req=Request(result['uploadUrl']+'/'+digest,data=uploads[digest],headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream'})
            with urlopen(req,timeout=90) as response: response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if file_map(version)!=expected or current()!=old:
        raise RuntimeError('Live version or file list changed. No release published.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Simplify India-only customer profile phone and improve save diagnostics'})
    for path,content in changes.items():
        if get(SITE+quote(path)+'?verify='+str(time.time_ns()))!=content:
            raise RuntimeError('Published; verification pending for '+path)
    print('PROFILE SAVE V3 LIVE',SITE+'/account.html?profile=v3')

if __name__=='__main__': publish()
