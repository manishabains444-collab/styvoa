"""Publish product-detail review and full specification display on the existing Styvoa Firebase site."""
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



def once(s, old, new):
    if s.count(old)!=1:
        raise ValueError("Layout needs review at " + old[:70])
    return s.replace(old,new,1)

def transform(home, js, shop):
    if 'id="design-home-v1"' in home:
        js=js.replace("function deliveryPreview(db,subtotal,existingPin){","function deliveryPreview(db,subtotal,existingPin,onQuote=()=>{}){").replace("const show=(delivery,label)=>{out.replaceChildren","const show=(delivery,label)=>{onQuote(delivery);out.replaceChildren").replace(",inputs.pin);form.append(grid,quotePreview",",inputs.pin,charge=>{submit.disabled=charge===null});form.append(grid,quotePreview")
    return home,js
    home=re.sub(r'<section class="business-strip".*?</section>', '', home,count=1,flags=re.S)
    start=home.index('<div class="reference-trust"')
    end=home.index('<div class="svc-panel">',start)
    home=home[:start]+home[end:]
    home=once(home,'A home worth<br>coming home to.','Apne room ki photo bhejo.<br>Ghar ka design hum banayenge.')
    home=once(home,'Shop beautiful home essentials, design your space, or let us find the product you need.','Room layouts, 360° design views and a shopping list for your space. We confirm the scope on WhatsApp before you pay. No payment is collected by this form.')
    home=re.sub(r'<div class="hero-actions">.*?</div>', '<div class="hero-actions"><a class="reference-button" href="#design">Design my home</a><a class="reference-button secondary-hero" href="/shop.html">Shop collection</a></div>',home,count=1,flags=re.S)
    home=home.replace('Home shopping · Interior design · Product sourcing','Room design · Whole home design · Product sourcing')
    home=once(home,'<a href="#shop">Shop</a>','')
    home=once(home,'<a href="#whole-home">Whole Home Design</a>','<a href="#whole-home">Whole Home Design</a><a href="/shop.html">Shop</a>')
    home=home.replace('aria-label="Shop navigation"','aria-label="Main navigation"').replace('Search furniture, decor and essentials','Search design services or products').replace('aria-label="Search products"','aria-label="Search designs and products"')
    preview=re.search(r'<div class="launch-preview">.*?</script>',home,re.S)[0]
    home=once(home,preview,'')
    home=once(home,'<h3>How it works</h3>',preview+'<h3>How it works</h3>')
    contact='<div class="design-contact" data-design-contact></div>'
    home=once(home,'<div class="svc-plans">',contact+'<div class="svc-plans">')
    home=once(home,'<form id="svc-form"',contact+'<form id="svc-form"')
    home=once(home,'</header>','<div data-street></div></header>')
    home=home.replace('<div class="reference-kicker">STYVOA · THE ART OF LIVING','<div class="reference-kicker">STYVOA · ROOM &amp; HOME DESIGN')
    home=once(home,'<section class="svc-section" id="design-request">','<section class="svc-section" aria-label="Design portfolio"><h2>Sample designs — illustrative</h2><figure><img id="design-sample" loading="lazy" alt="Illustrative living room with an olive sofa and warm wood furniture" style="width:100%;max-height:380px;object-fit:cover"><figcaption>Living room concept · Olive upholstery, wood finishes and layered lighting.</figcaption></figure></section><section class="svc-section" id="design-request">')
    cards=re.findall(r'<a class="card" data-search="[^"]*" href="/product\.html\?id=[^"]+">.*?</a>',shop,re.S)
    if len(cards)<100: raise ValueError("Full shop snapshot required")
    picks=[cards[0],cards[1],cards[2]]
    curated='<section id="design-home-v1" class="svc-section"><h2>Shop the living room design</h2><div id="app"><div class="grid">'+''.join(picks)+'</div></div><a href="/shop.html">Explore the full shop</a></section>'
    home=once(home,'<section class="svc-section svc-faq"',curated+'<section class="svc-section svc-faq"')
    home=once(home,'<footer class="sty-footer">','<footer class="sty-footer">'+contact+'<div data-street></div>')
    home=once(home,'</body>',"""<script>
document.querySelector('#design-sample').src=document.querySelector('.reference-scene img').src;
document.querySelector('.sty-search').addEventListener('submit',event=>{
 const q=event.currentTarget.elements.q.value.trim().toLowerCase();
 const target=/whole home|home design|ghar ka design/.test(q)?'whole-home':/design|package|room photo|360/.test(q)?'design':/product request|sourcing/.test(q)?'product-request':null;
 if(target){event.preventDefault();location.hash=target;}
});
</script></body>""")
    home=once(home,'</head>','<style>.hero-actions .reference-button:first-child{font-size:1.08em;padding:15px 24px}.design-contact{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}.design-contact:not(:empty),[data-street]:not(:empty){padding:.65rem 1rem}#design-home-v1 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:1rem}</style></head>')
    ids=re.findall(r'href="/product\.html\?id=([^"]+)"',''.join(picks))
    curated_js="""if(document.getElementById('design-home-v1')){
 const cards=Array.from(app.querySelectorAll('a.card'));
 await Promise.all(cards.map(async card=>{
 const id=new URL(card.href).searchParams.get('id');
 try{const snap=await getDocFromServer(doc(db,'public_products',id));
 if(!snap.exists()){card.remove();return}
 const p=map(snap);if(!valid(p)){card.remove();return}
 const info=e('div',undefined,'info');info.append(e('h3',p.name),priceDisplay(p),e('p',stockLabel(p),'muted'));
 const thumb=card.querySelector('img');card.replaceChildren(...(thumb?[thumb]:[]),info);
 }catch{ /* Keep the published product link available. */ }
 }));return;}
"""
    js=once(js,"const map=d=>({...d.data(),id:d.id});","const map=d=>({...d.data(),id:d.id});"+curated_js)
    js=js.replace("const cached=document.querySelector('#instant-catalog", "if(document.getElementById('design-home-v1'))return;const cached=document.querySelector('#instant-catalog")
    js=js.replace("const p=await readConfig(db,'delivery');if(g===seq){const valid=p?.allIndia===true&&Number.isFinite(p.defaultCharge)&&p.defaultCharge>=0;show(valid?cents(p.defaultCharge):null,valid?'(standard estimate)':'');", "if(g===seq){show(null,'');")
    js=js.replace("q.placeholder='Search products';","q.value=new URLSearchParams(location.search).get('q')||'';q.placeholder='Search products';")
    return home,js

def contact_module(js):
    setup=re.search(r'const firebaseApp=initializeApp\((\{[^;]+?\})\);const check=initializeAppCheck\(firebaseApp,(\{[^;]+?\})\);',js)
    if not setup: raise ValueError("Firebase configuration changed")
    return """import {initializeApp} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';
import {initializeAppCheck,ReCaptchaEnterpriseProvider,getToken} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app-check.js';
import {getFirestore,doc,getDocFromServer} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js';
const app=initializeApp(CONFIG,'styvoa-public-contact-v2');
try{const check=initializeAppCheck(app,CHECK);await getToken(check,false);
const snap=await getDocFromServer(doc(getFirestore(app),'public_support','contact'));
const v=snap.data()||{};
for(const el of document.querySelectorAll('[data-street],[data-business-address]'))el.textContent=String(v.address||'').trim();
for(const box of document.querySelectorAll('[data-design-contact]')){
 const add=(label,url)=>{const a=document.createElement('a');a.href=url;a.textContent=label;box.append(a,document.createTextNode(' '))};
 let digits=String(v.whatsapp||'').replace(/[^0-9]/g,'');if(digits.length===10)digits='91'+digits;
 if(/^[1-9][0-9]{7,14}$/.test(digits))add('Chat on WhatsApp','https://wa.me/'+digits);
 if(/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(v.email||''))add(v.email,'mailto:'+v.email);
 const hours=String(v.responseTime||v.hours||'').trim();if(hours)box.append(document.createTextNode(hours));
}
}catch{console.warn('Styvoa contact settings unavailable')}
""".replace('CONFIG',setup[1]).replace('CHECK',setup[2])

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    def read(path): return get(SITE+path+"?release="+old.split("/")[-1]).decode()
    home,js=transform(read("/index.html"),read("/storefront.js"),read("/shop.html"))
    changes={"/index.html":home.encode(),"/storefront.js":js.encode(),"/design-contact-v2.js":contact_module(js).encode()}
    for path in ("/index.html","/help.html","/about.html","/terms.html","/privacy.html","/shop.html","/cart.html","/checkout.html","/payment.html","/product.html","/shipping.html","/refund.html"):
        if path not in paths: continue
        page=home if path=="/index.html" else read(path)
        if '/design-contact-v2.js' not in page:
            if path!="/index.html":
                page=re.sub(r'</header>', '<div data-street></div></header>',page,count=1,flags=re.I)
                page=re.sub(r'</footer>', '<div data-street></div></footer>',page,count=1,flags=re.I)
                if 'data-street' not in page: page=once(page,'</body>','<address data-street></address></body>')
            page=once(page,'</body>','<script type="module" src="/design-contact-v2.js"></script></body>')
        changes[path]=page.encode()
    for p in ("/storefront.js","/design-contact-v2.js"):
        subprocess.run(["node","--input-type=module","--check"],input=changes[p],check=True)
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
        {"message":"Lead with room and whole-home design"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print('DESIGN HOMEPAGE LIVE')

if __name__=='__main__': publish()
