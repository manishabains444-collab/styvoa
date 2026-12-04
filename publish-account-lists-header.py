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
def install_rules(rule,marker):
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
    if rule in original:return
    if marker in original:raise RuntimeError('Existing project permissions need review')
    pattern=r'match\s+/databases/\{database\}/documents\s*\{'
    if len(re.findall(pattern,original))!=1:raise RuntimeError('Unexpected rules structure')
    f['content']=re.sub(pattern,lambda m:m[0]+'\n'+rule,original,count=1)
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
CSS = """<style id="sty-account-menu-style">
body #sty-market-header{position:relative;z-index:12;display:block!important;padding:0;background:#152531;color:white;border:0;font:15px/1.35 system-ui,sans-serif}
#sty-market-header *{box-sizing:border-box}#sty-market-header [hidden]{display:none!important}
.market-top{min-height:60px;display:flex;align-items:center;gap:clamp(8px,1.4vw,24px);padding:6px max(12px,2vw)}
#sty-market-header a{color:inherit;text-decoration:none}#sty-market-header .market-brand{font:600 30px Georgia}.market-top>a,.account-trigger{display:flex;flex-direction:column;justify-content:center;min-height:44px;white-space:nowrap}
#sty-market-header small{display:block;font:13px/1.2 system-ui}.market-top form{display:flex;flex:1;min-width:0;max-width:none;margin:0;border-radius:7px;overflow:hidden}.market-top :is(select,input,button){font:inherit}
.market-top form :is(select,input,button){height:44px;margin:0;border:0;border-radius:0;padding:0 12px}.market-top form input{min-width:0;flex:1;max-width:none;background:white;color:#162633;font-size:16px}.market-top select{width:auto;color:#223542;background:#e7ebed}.market-top form button{background:#ffbf66;color:#112735;cursor:pointer}.account-group{position:relative}.account-trigger{border:0;background:transparent;color:white;text-align:left;padding:3px 6px;cursor:pointer}
#sty-market-header .market-nav{display:flex;gap:18px;align-items:center;padding:0 max(12px,2vw);background:#283d4b!important;color:white!important;margin:0;width:100%}#sty-market-header .market-nav a,#sty-market-header .all-toggle{color:white!important;background:transparent!important;display:inline-flex;align-items:center;min-height:44px;font:600 14px system-ui;white-space:nowrap}.all-toggle{border:0;cursor:pointer}
#sty-market-header .account-panel{position:absolute;top:100%;right:-8px;width:min(530px,80vw);padding:18px;background:white;color:#192b32;box-shadow:0 12px 32px #0004;border-radius:8px;z-index:3;text-align:left}
.account-shade{position:fixed;inset:0;background:#1118;z-index:1}.market-top,.market-nav{position:relative;z-index:2;background:#152531}.market-top{z-index:3}.profile-strip{padding:10px 14px;background:#e7f2ef;display:flex;justify-content:space-between;align-items:center;gap:10px;border-radius:6px}.account-columns{display:grid;grid-template-columns:1fr 1fr;margin-top:14px}.account-columns>div{padding:0 12px}.account-columns>div+div{border-left:1px solid #d8dedc}.account-columns h2{font:700 17px system-ui;margin:0 0 8px}.account-columns a,.profile-strip a{display:block;padding:6px 0}.account-panel a:hover,.account-panel a:focus-visible{text-decoration:underline!important}.profile-strip a{font-weight:650;color:#176054!important}
#sty-market-header .market-nav.expanded{flex-wrap:wrap}.market-categories{display:none;width:100%;gap:16px;flex-wrap:wrap}.expanded .market-categories{display:flex}
@media(max-width:760px){.market-top{display:grid;grid-template-columns:1fr auto auto;gap:4px 8px;padding:6px 12px}.market-top .delivery-link,.market-top .orders-link{display:none}.market-top form{grid-row:2;grid-column:1/-1;width:100%}.market-top .account-group{position:static}.market-top .market-brand{font-size:26px}#sty-market-header .market-nav{gap:8px;overflow:auto}.market-nav:not(.expanded)>a:nth-of-type(n+3){display:none!important}.market-nav.expanded{overflow:visible}.account-columns a,.profile-strip a{min-height:44px;display:flex;align-items:center}#sty-market-header .account-panel{left:8px;right:8px;top:49px;width:auto;padding:12px;max-height:72vh;overflow:auto}.account-columns>div{padding:0 8px}}
</style>"""
def header(track):
    nav=[('Home','/'),('Design a Room','/#design'),('Whole Home Design','/#whole-home'),('Shop','/shop.html'),('Request a Product','/#product-request'),('Track Order',track)]
    links=''.join('<a href="'+u+'">'+n+'</a>' for n,u in nav)
    return """<header id="sty-market-header"><div class="account-shade" hidden></div><div class="market-top"><a class="market-brand" href="/">Styvoa</a><a class="delivery-link" href="/account.html#addresses"><small>Deliver to</small><strong>Your address</strong></a><form action="/shop.html" role="search"><select name="scope" aria-label="Search department"><option value="all">All</option><option value="design">Design</option><option value="shop">Shop</option></select><input type="search" name="q" placeholder="Search Styvoa" aria-label="Search Styvoa"><button>Search</button></form><div class="account-group"><button class="account-trigger" aria-expanded="false" aria-controls="sty-account-panel"><small class="greeting">Hello, sign in</small><strong>Account &amp; Lists ▾</strong></button><div id="sty-account-panel" class="account-panel" hidden><div class="profile-strip"><span class="profile-label">Sign in to see your profile</span><a class="manage-profile" href="/account.html#profile">Sign in</a></div><div class="account-columns"><div><h2>Your Lists</h2><a href="/account.html#create-list">Create a list</a><a href="/account.html#shopping-lists">Your shopping lists</a></div><div><h2>Your Account</h2><a href="/account.html#profile">Your profile</a><a href="/account.html#orders">Your orders</a><a href="/account.html#addresses">Your addresses</a><a href="/refund.html">Returns &amp; cancellations</a><a href="/help.html">Help Centre</a><a class="session-link" hidden href="/account.html#logout">Sign-out options</a></div></div></div></div><a class="orders-link" href="/account.html#orders"><small>Returns &amp;</small><strong>Orders</strong></a><a href="/cart.html"><strong>Cart (<span id="cart-count">0</span>)</strong></a></div><nav class="market-nav" aria-label="Main navigation"><button class="all-toggle" aria-expanded="false">☰ All</button>"""+links+"""<div class="market-categories"><a href="/#sty-departments">Shop by category</a><a href="/shop.html?q=furniture">Furniture</a><a href="/shop.html?q=lighting">Lighting</a><a href="/shop.html?q=kitchen">Kitchen</a></div></nav></header>"""
def page(s,track):
    if 'id="sty-market-header"' in s:return s
    s=re.sub(r'<header class="pocket-head".*?</header>','',s,flags=re.S)
    hd=header(track)
    if '<header' in s:s=re.sub(r'<header\b[^>]*>.*?</header>',lambda _:hd,s,count=1,flags=re.S)
    else:s=re.sub(r'(<body\b[^>]*>)',lambda m:m[0]+hd,s,count=1)
    if hd not in s:raise ValueError('Could not place account navigation')
    s=s.replace('frame-src https:',"frame-src 'self' https:")
    return s.replace('</head>',CSS+'</head>',1).replace('</body>','<script defer src="/sty-market-account.js"></script></body>',1)

NAV="const h=document.querySelector('#sty-market-header');\nconst trigger=h.querySelector('.account-trigger'),panel=h.querySelector('.account-panel'),shade=h.querySelector('.account-shade'),nav=h.querySelector('.market-nav'),all=h.querySelector('.all-toggle');\nlet timer,hoverOnly=false;\nfunction display(open){clearTimeout(timer);panel.hidden=!open;shade.hidden=!open;trigger.setAttribute('aria-expanded',String(open));if(open){nav.classList.remove('expanded');all.setAttribute('aria-expanded','false')}}\ntrigger.onclick=()=>{if(hoverOnly){hoverOnly=false;display(true)}else display(panel.hidden)};\nconst mouse=matchMedia('(hover:hover) and (min-width:761px)');\nconst group=h.querySelector('.account-group');\ngroup.onpointerenter=e=>{if(mouse.matches&&e.pointerType==='mouse'&&panel.hidden){hoverOnly=true;display(true)}};\ngroup.onpointerleave=()=>{if(mouse.matches)timer=setTimeout(()=>{if(!panel.contains(document.activeElement))display(false)},180)};\nshade.onclick=()=>display(false);\ndocument.addEventListener('keydown',e=>{if(e.key==='Escape'){if(!panel.hidden){display(false);trigger.focus()}else if(nav.classList.contains('expanded')){all.click();all.focus()}}});\ndocument.addEventListener('focusin',e=>{if(!group.contains(e.target))display(false)});\nall.onclick=()=>{display(false);all.setAttribute('aria-expanded',String(nav.classList.toggle('expanded')))};\nh.querySelector('form').onsubmit=e=>{e.preventDefault();const f=e.target,q=f.elements.q.value.trim(),design=f.elements.scope.value==='design'||/whole home design|design a room|room design/i.test(q);location.assign(design?(/whole/i.test(q)?'/#whole-home':'/#design'):'/shop.html?q='+encodeURIComponent(q))};\nconst iframe=document.createElement('iframe');iframe.hidden=true;iframe.title='Account sign-in status';\naddEventListener('message',e=>{if(e.origin!==location.origin||e.source!==iframe.contentWindow||e.data?.type!=='styvoa-header-user')return;\n const signed=e.data.signed===true,name=String(e.data.name||'').trim().split(/\\s+/)[0];h.querySelector('.greeting').textContent=signed?(name?'Hello, '+name:'Hello, customer'):'Hello, sign in';\n h.querySelector('.profile-label').textContent=signed?(name?'Shopping as '+name:'Your profile'):'Sign in to see your profile';h.querySelector('.manage-profile').textContent=signed?'Manage profile':'Sign in';h.querySelector('.session-link').hidden=!signed;});\niframe.src='/sty-account-state.html';document.body.append(iframe);\nif(location.pathname==='/account.html'&&location.hash==='#logout'){document.getElementById('logout')?.scrollIntoView({block:'center'})}\n"
LISTS="// Personal shopping lists, stored under the signed-in customer's UID.\nconst listSection=document.createElement('section');listSection.id='shopping-lists';$('account').append(listSection);\nlet listRun=0;\nasync function showLists(u){\n const run=++listRun;\n listSection.replaceChildren();listSection.hidden=!u||u.isAnonymous;\n if(listSection.hidden)return;\n const current=()=>auth.currentUser?.uid===u.uid&&run===listRun;\n const heading=el('h2','Your shopping lists'),form=el('form'),name=el('input'),items=el('textarea'),save=el('button','Save list'),message=el('p'),results=el('div');\n name.id='sty-list-name';name.required=true;name.maxLength=70;items.id='sty-list-items';items.maxLength=2000;items.rows=3;\n const title=el('label','List name'),desc=el('label','Items (one per line)');title.htmlFor=name.id;desc.htmlFor=items.id;save.type='submit';message.setAttribute('role','status');\n form.append(title,name,desc,items,save);listSection.append(heading,results,form,message);\n const col=collection(db,'customer_accounts',u.uid,'shopping_lists');let editingId=null;\n async function refreshLists(){const snap=await getDocsFromServer(col);if(!current())return;results.replaceChildren();\n  if(snap.empty)results.append(el('p','Your saved lists will appear here.'));\n  for(const entry of snap.docs){const d=entry.data(),article=el('article'),ul=el('ul');for(const line of d.items.split('\\n').filter(Boolean))ul.append(el('li',line));\n   article.append(el('h3',d.title),ul,button('Edit list',()=>{editingId=entry.id;name.value=d.title;items.value=d.items;name.focus()}));results.append(article)}}\n form.onsubmit=async e=>{e.preventDefault();if(!current()||!name.value.trim())return;save.disabled=true;\n try{const ref=editingId?doc(col,editingId):doc(col);editingId=ref.id;await setDoc(ref,{title:name.value.trim(),items:items.value.trim(),updatedAt:serverTimestamp()});if(!current())return;editingId=null;form.reset();await refreshLists();message.textContent='List saved.'}catch{if(current())message.textContent='Could not save this list. Please try again.'}finally{save.disabled=false}};\n try{await getToken(check,false);await refreshLists();if(current()&&['#shopping-lists','#create-list','#addresses','#orders','#logout','#profile'].includes(location.hash)){const target=location.hash==='#create-list'?name:document.getElementById(location.hash.slice(1));target?.scrollIntoView({block:'start'});if(target===name)name.focus()}}\n catch{if(current())message.textContent='Lists could not load. Refresh to try again.'}\n}\nonAuthStateChanged(auth,showLists);\n"

LIST_RULE="""    match /customer_accounts/{uid}/shopping_lists/{list} {
      function ownsList(){return request.auth != null && request.auth.uid == uid && request.auth.token.email_verified == true && request.auth.token.firebase.identities.keys().hasAny(['google.com']);}
      allow read: if ownsList();
      allow create, update: if ownsList() && request.resource.data.keys().hasOnly(['title','items','updatedAt'])
        && request.resource.data.title is string && request.resource.data.title.size()>0 && request.resource.data.title.size()<=70
        && request.resource.data.items is string && request.resource.data.items.size()<=2000 && request.resource.data.updatedAt==request.time;
    }
"""
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):return get(SITE+p+'?v='+old.split('/')[-1]).decode()
    def put(p,src):
        if p not in paths or read(p)!=src:changes[p]=src.encode()
    html,code,design=patch(read('/account.html'),read('/account.js'),read('/design-payment.js'))
    if 'const listSection=' not in code:code+='\n'+LISTS
    asset='/account-profile-'+hashlib.sha256(code.encode()).hexdigest()[:16]+'.js'
    html=re.sub(r'/account-profile-[a-f0-9]+\.js',asset,html)
    put('/account.js',code);put(asset,code);put('/design-payment.js',design)
    track='/order-status.html' if '/order-status.html' in paths else '/shipping.html#tracking'
    for p in paths:
        if p.count('/')!=1 or not p.endswith('.html') or p in ['/404.html','/admin.html','/customer-room-view.html','/sty-account-state.html'] or p.startswith('/google'):continue
        put(p,page(html if p=='/account.html' else read(p),track))
    cfg=re.search(r'initializeApp\((\{apiKey:.*?})\)',code)
    if not cfg:raise ValueError('Account Firebase configuration changed')
    state="""import {initializeApp} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';
import {getAuth,onAuthStateChanged} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js';
const app=initializeApp(CONFIG);
onAuthStateChanged(getAuth(app),u=>parent.postMessage({type:'styvoa-header-user',signed:!!u&&!u.isAnonymous,name:u&&!u.isAnonymous?u.displayName||'':''},location.origin));""".replace('CONFIG',cfg[1])
    put('/sty-account-state.html','<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Styvoa account status</title><script type="module" src="/sty-account-state.js"></script>')
    put('/sty-account-state.js',state);put('/sty-market-account.js',NAV)
    install_rules(RULE,'/customer_profiles/');install_rules(LIST_RULE,'/shopping_lists/')
    if not changes:print('ACCOUNT AND LISTS ALREADY LIVE');return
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
        {"message":"Publish Styvoa account dropdown, profile navigation and private shopping lists"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA ACCOUNT AND LISTS LIVE")

if __name__=="__main__": publish()

