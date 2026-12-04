"""Apply mobile-only styling to the existing Styvoa customer pages."""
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









from html import escape, unescape
CSS="""<style id="sty-pocket-v1">.pocket-head,.pocket-depts{display:none}
@media screen and (max-width:760px){
body{margin:0;background:#edf0ef}body>header:not(.pocket-head){display:none!important}
body header.pocket-head{display:grid!important;position:static!important;grid-template-columns:auto 1fr auto auto;align-items:center;gap:4px 9px;background:#142634;color:white;padding:7px 12px 10px;box-sizing:border-box;width:100%;font:600 14px/1.25 system-ui}
.pocket-head :is(a,button,summary){min-height:44px;display:inline-flex;align-items:center;justify-content:center}
.pocket-head a{color:white!important;text-decoration:none}.pocket-head .pocket-brand{justify-self:start;font:600 26px Georgia}.pocket-head .pocket-toggle{color:white;background:transparent;border:0;font-size:24px;min-width:44px;cursor:pointer}
.pocket-head form{display:flex;grid-column:1/-1;width:100%;box-sizing:border-box;margin:0;background:white;border-radius:8px;overflow:hidden}
.pocket-head input{flex:1;min-width:0;max-width:none;font:16px system-ui;margin:0;padding:10px 12px;border:0;background:white;color:#132635}.pocket-head form button{background:#ffc46a;border:0;color:#172734;font-weight:700;padding:0 16px}
body header.pocket-head nav{grid-column:1/-1;display:grid!important;grid-template-columns:1fr 1fr;gap:3px;background:#213746!important}body header.pocket-head nav[hidden]{display:none!important}body header.pocket-head nav a{background:transparent!important;color:white!important;justify-content:start;padding-inline:10px}
nav.pocket-depts{display:flex;overflow-x:auto;overscroll-behavior-x:contain;gap:10px;background:white;padding:10px 12px 8px;box-sizing:border-box;max-width:100%;scroll-snap-type:x proximity}
.pocket-depts a{flex:0 0 72px;display:grid;justify-items:center;align-content:start;gap:4px;text-align:center;text-decoration:none;color:#20342b;font:600 13px/1.2 system-ui;scroll-snap-align:start}.pocket-depts img{height:54px;width:54px;object-fit:contain;border-radius:50%;background:#f2f2ee;border:1px solid #dedfd8}
body .dept-shortcuts,body .market-rail{display:none!important}body section.studio-hero{display:grid!important;grid-template-columns:minmax(0,1fr)!important;padding:16px!important;gap:12px!important;box-sizing:border-box;width:100%!important;background:#f4ead8}
body .studio-copy #studio-heading{font:600 clamp(28px,7vw,40px)/1.06 Georgia;letter-spacing:-.035em;margin:3px 0 8px}.studio-copy .studio-eyebrow{margin:0;font:700 11px system-ui;letter-spacing:.12em}body .studio-copy p:not(.studio-eyebrow){font-size:15px;line-height:1.4;margin:6px 0}.studio-copy .studio-actions{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.studio-actions :is(a,button){min-height:44px;box-sizing:border-box;padding:9px 12px}.studio-copy small{font-size:13px}
body .studio-hero>.studio-view{min-width:0;width:100%;max-width:none}body .studio-view:not(.comparing) .studio-photo.reference-scene{height:150px!important;aspect-ratio:auto!important}
body .dept-index{background:white;margin-block:10px}.dept-grid,#instant-catalog .grid,#app .grid{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:9px}
#app .card{min-width:0;display:block;background:white;border:1px solid #dce1dc;border-radius:9px;overflow:hidden;color:#1a2b24}.card .info{padding:9px}.card .info :is(h2,h3){font:600 15px/1.3 system-ui;margin:0 0 5px;overflow-wrap:anywhere;white-space:normal!important;display:block!important;max-height:none!important}.card .price{font:700 19px system-ui;color:#162d23}.card img{width:100%;aspect-ratio:1;object-fit:contain}
}</style>"""
JS="""const head=document.querySelector('.pocket-head');
if(head){const menu=head.querySelector('nav'),toggle=head.querySelector('.pocket-toggle');function set(open){menu.hidden=!open;toggle.setAttribute('aria-expanded',String(open))}toggle.onclick=()=>set(menu.hidden);menu.onclick=()=>set(false);head.onkeydown=e=>{if(e.key==='Escape'){set(false);toggle.focus()}};
const source=document.getElementById('cart-count'),target=head.querySelector('[data-pocket-count]');if(source){const update=()=>{target.textContent=source.textContent};update();new MutationObserver(update).observe(source,{subtree:true,childList:true,characterData:true})}
head.querySelector('form').onsubmit=e=>{e.preventDefault();const q=e.target.elements.q.value.trim();location.assign(/whole home design/i.test(q)?'/#whole-home':/room design|design a room/i.test(q)?'/#design':'/shop.html?q='+encodeURIComponent(q))};
const q=new URLSearchParams(location.search).get('q');if(q&&location.pathname==='/shop.html'){head.querySelector('input').value=q;const i=document.querySelector('#instant-catalog input[type=search]');if(i){i.value=q;i.dispatchEvent(new Event('input',{bubbles:true}))}}}
"""
def build(p,page,shop,track):
    menu=[('Home','/'),('Design a Room','/#design'),('Whole Home Design','/#whole-home'),('Shop','/shop.html'),('Request a Product','/#product-request'),('Track Order',track)]
    links=''.join('<a href="'+url+'">'+label+'</a>' for label,url in menu)
    head='<header class="pocket-head"><button class="pocket-toggle" type="button" aria-label="Open or close menu" aria-controls="pocket-menu" aria-expanded="false">☰</button><a class="pocket-brand" href="/">Styvoa</a><a href="/account.html">Account</a><a href="/cart.html">Cart (<span data-pocket-count>0</span>)</a><form action="/shop.html" role="search"><input type="search" name="q" aria-label="Search Styvoa" placeholder="Search products or room design"><button>Search</button></form><nav id="pocket-menu" aria-label="Mobile navigation" hidden>'+links+'</nav></header>'
    if p in ['/index.html','/shop.html']:
        rows=re.findall(r'<a class="card" data-search="([^"]+)"[^>]*>\s*<img[^>]*src="(/catalog-thumbs/[^"]+)"',shop)
        items=[('Design','/#design','/images/styvoa-living-room.webp')]
        for label,term in [('Furniture','furniture'),('Lighting','lighting'),('Storage','storage'),('Kitchen','kitchen'),('Wall décor','wall décor'),('Rugs','rugs'),('Plants','plants'),('Bedding','bedding')]:
            photo=next((img for name,img in rows if term in unescape(name).lower()),None)
            if photo:items.append((label,'/shop.html?q='+quote(term),photo))
        if len(items)<4:raise ValueError('Active product thumbnails missing')
        head+='<nav class="pocket-depts" aria-label="Browse departments">'+''.join('<a href="'+escape(url)+'"><img loading="lazy" width="54" height="54" src="'+escape(img)+'" alt=""><span>'+label+'</span></a>' for label,url,img in items)+'</nav>'
    if 'class="pocket-head"' in page:return page
    page,count=re.subn(r'(<body\b[^>]*>)',lambda m:m[0]+head,page,count=1,flags=re.I)
    if count!=1 or '</head>' not in page:raise ValueError('Unexpected page markup: '+p)
    return page.replace('</head>',CSS+'</head>',1).replace('</body>','<script defer src="/pocket-nav-v1.js"></script></body>',1)
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):return get(SITE+p+'?version='+old.split('/')[-1]).decode()
    shop=read('/shop.html');track='/order-status.html' if '/order-status.html' in paths else '/shipping.html#tracking'
    for p in paths:
        if p.count('/')!=1 or not p.endswith('.html') or p in ['/404.html','/admin.html','/customer-room-view.html'] or p.startswith('/google'):continue
        src=shop if p=='/shop.html' else read(p);out=build(p,src,shop,track)
        if out!=src:changes[p]=out.encode()
    if '/pocket-nav-v1.js' not in paths:changes['/pocket-nav-v1.js']=JS.encode()
    if not changes:print('STYVOA MOBILE SHOP ALREADY LIVE');return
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
        {"message":"Publish Styvoa mobile shopping navigation and department rail"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA MOBILE SHOP LIVE")

if __name__=="__main__": publish()

