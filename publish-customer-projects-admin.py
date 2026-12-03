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

ADMIN_JS="function customerProjects(){\n  const box=document.createElement('div');\n  box.innerHTML=\"<form id=\\\"customer-project-form\\\"><label>Before photo<input required type=\\\"file\\\" name=\\\"before\\\" accept=\\\"image/jpeg,image/png,image/webp\\\"></label><label>After photo<input required type=\\\"file\\\" name=\\\"after\\\" accept=\\\"image/jpeg,image/png,image/webp\\\"></label><label>Customer name<input required maxlength=\\\"100\\\" name=\\\"customer\\\"></label><label>City<input required maxlength=\\\"100\\\" name=\\\"city\\\"></label><label>Customer feedback<textarea required rows=\\\"2\\\" maxlength=\\\"500\\\" name=\\\"feedback\\\"></textarea></label><label><input required type=\\\"checkbox\\\"> The customer approved publication of these photos, their name, city and feedback.</label><button class=\\\"primary\\\">Publish project</button><p role=\\\"status\\\"></p></form>\";\n  c.append(box);\n  const form=box.querySelector('form'), button=form.querySelector('button'), status=form.querySelector('[role=status]');\n  let ref=doc(collection(db,'customer_projects'));\n  async function photo(file){\n    if(!['image/jpeg','image/png','image/webp'].includes(file.type))throw Error('Choose a JPG, PNG or WebP photo.');\n    const bitmap=await createImageBitmap(file);\n    try{\n      const canvas=document.createElement('canvas');\n      const scale=Math.min(1,1000/Math.max(bitmap.width,bitmap.height));\n      canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));\n      const ctx=canvas.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);\n      for(const quality of [.82,.65,.48,.32]){\n        const result=canvas.toDataURL('image/jpeg',quality);\n        if(result.length<=430000)return result;\n      }\n      throw Error('Choose a smaller photo.');\n    }finally{bitmap.close()}\n  }\n  form.onsubmit=async event=>{\n    event.preventDefault();if(button.disabled)return;\n    button.disabled=true;status.textContent='Publishing…';\n    try{\n      await verify();\n      const data={};for(const key of ['customer','city','feedback']){data[key]=form.elements[key].value.trim();if(!data[key])throw Error('Complete every field.')}\n      for(const key of ['before','after'])data[key]=await photo(form.elements[key].files[0]);\n      await setDoc(ref,{...data,publishedAt:serverTimestamp()});\n      ref=doc(collection(db,'customer_projects'));form.reset();status.textContent='Project published on the homepage.';\n    }catch(error){status.textContent='Could not publish. '+error.message}finally{button.disabled=false}\n  };\n}\n"
HOME_JS="import {initializeApp} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';\nimport {initializeAppCheck,ReCaptchaEnterpriseProvider} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app-check.js';\nimport {getFirestore,collection,getDocs,query,orderBy,limit,startAfter} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js';\nconst config={apiKey:'AIzaSyAJVlQ0lyM-xmGv6mornW3Jk01vvmEpTFw',authDomain:'styvoa.firebaseapp.com',projectId:'styvoa',storageBucket:'styvoa.firebasestorage.app',messagingSenderId:'82440878639',appId:'1:82440878639:web:9bf3baf7836df2df6f64da'};\nconst app=initializeApp(config,'styvoa-project-gallery');\nconst appCheck=initializeAppCheck(app,{provider:new ReCaptchaEnterpriseProvider('6LflLjIuAAAAABR9wklU8Itc5WV4q0eXgB0aM41T'),isTokenAutoRefreshEnabled:true});\nconst list=collection(getFirestore(app),'customer_projects');\nconst section=document.querySelector('#customer-projects'), controls=document.createElement('div');\nsection.append(controls);\nconst button=document.createElement('button');let last=null;\nfunction el(tag,text){const node=document.createElement(tag);if(text)node.textContent=text;return node}\nasync function show(){\n  button.disabled=true;\n  try{\n    const rows=await getDocs(query(list,orderBy('publishedAt','desc'),...(last?[startAfter(last)]:[]),limit(3)));\n    for(const row of rows.docs){\n      const p=row.data(),card=el('article'),pair=el('div');card.className='customer-story';pair.className='room-pair';card.append(pair);\n      for(const key of ['before','after']){\n        const fig=el('figure'),img=el('img'),label=key==='before'?'Before':'After';\n        img.loading='lazy';img.alt=label+' room photograph';img.src=p[key];fig.append(img,el('figcaption',label));pair.append(fig);\n      }\n      card.append(el('blockquote',p.feedback),el('p',p.customer+' · '+p.city));section.insertBefore(card,controls);\n    }\n    if(rows.size){section.querySelector(':scope > p')?.remove();last=rows.docs.at(-1)}\n    controls.replaceChildren();if(rows.size===3){button.textContent='More projects';controls.append(button)}\n  }catch{button.textContent='Retry loading projects';controls.replaceChildren(button)}finally{button.disabled=false}\n}\nbutton.onclick=show;\nconst observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){observer.disconnect();show()}},{rootMargin:'300px'});observer.observe(section);\n"

RULE="""    match /customer_projects/{project} {
      allow read: if true;
      allow create, update: if request.auth != null
        && get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.active == true
        && get(/databases/$(database)/documents/admins/$(request.auth.uid)).data.role == 'owner'
        && request.resource.data.keys().hasOnly(['before','after','customer','city','feedback','publishedAt'])
        && request.resource.data.before is string && request.resource.data.before.size() <= 430000
        && request.resource.data.after is string && request.resource.data.after.size() <= 430000
        && request.resource.data.customer is string && request.resource.data.customer.size() <= 100
        && request.resource.data.city is string && request.resource.data.city.size() <= 100
        && request.resource.data.feedback is string && request.resource.data.feedback.size() <= 500
        && request.resource.data.publishedAt == request.time;
    }
"""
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
    if '/customer_projects/' in original:raise RuntimeError('Existing project permissions need review')
    pattern=r'match\s+/databases/\{database\}/documents\s*\{'
    if len(re.findall(pattern,original))!=1:raise RuntimeError('Unexpected rules structure')
    f['content']=re.sub(pattern,lambda m:m[0]+'\n'+RULE,original,count=1)
    f.pop('fingerprint',None)
    new=call('projects/styvoa/rulesets','POST',{'source':source})['name']
    if call(release)['rulesetName']!=before:raise RuntimeError('Rules changed during preparation')
    call(release,'PATCH',{'release':{'name':release,'rulesetName':new},'updateMask':'rulesetName'})

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    home=get(SITE+'/index.html?v='+old.split('/')[-1]).decode()
    panel=get(SITE+'/admin.html?v='+old.split('/')[-1]).decode()
    marker='<script type="module" src="/customer-project-gallery.js"></script>'
    if marker not in home:
        updated=patch(home,None)
        if '</body>' not in updated:raise ValueError('Homepage structure changed')
        changes['/index.html']=updated.replace('</body>',marker+'</body>',1).encode()
    if 'id="customer-project-form"' not in panel and 'function customerProjects()' not in panel:
        panel,count=re.subn(r"(const pages=\[[^\]]+)(\];)",r"\1,'Customer Projects'\2",panel,count=1)
        if count!=1:raise ValueError('Cannot locate admin navigation')
        for anchor,replacement in [
            ('let sources={',"let sources={'Customer Projects':[],"),
            ('function draw(page,d){',ADMIN_JS+"function draw(page,d){if(page==='Customer Projects'){customerProjects();return}")]:
            if panel.count(anchor)!=1:raise ValueError('Cannot safely locate admin integration: '+anchor)
            panel=panel.replace(anchor,replacement,1)
        changes['/admin.html']=panel.encode()
    if '/customer-project-gallery.js' not in paths or get(SITE+'/customer-project-gallery.js')!=HOME_JS.encode():
        changes['/customer-project-gallery.js']=HOME_JS.encode()
    install_rules()
    if not changes:print('CUSTOMER PROJECTS ADMIN ALREADY LIVE');return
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
        {"message":"Connect customer projects admin and homepage gallery"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("CUSTOMER PROJECTS ADMIN LIVE")

if __name__=="__main__": publish()

