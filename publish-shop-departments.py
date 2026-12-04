"""Expose the available catalogue departments on the existing homepage."""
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









from html import escape,unescape
from urllib.parse import unquote
rooms=['living room','bedroom','kitchen','utility','dining room','bathroom','balcony','study']
def catalogue(shop):
    result={}
    for terms,img,title in re.findall(r'<a class="card" data-search="([^"]+)"[^>]*>\s*<img[^>]*src="(/catalog-thumbs/[^"]+)"[^>]*>.*?<h2>(.*?)</h2>',shop,re.S):
        name=unescape(title).strip().lower()
        terms=unescape(terms).strip().lower()
        if not terms.startswith(name+' '):raise ValueError('Product category format changed')
        category=terms[len(name):].strip()
        for room in rooms:
            if category.endswith(' '+room):
                category=category[:-len(room)].strip();break
        if category:result.setdefault(category,img)
    if not result:raise ValueError('No published catalogue categories found')
    return result
CSS="""<style id="departments-layout">.dept-shortcuts,.dept-index{box-sizing:border-box;width:min(100%,1360px);margin:0 auto;padding:14px clamp(14px,3vw,40px);background:white;color:#152e33;font-family:system-ui,sans-serif}.dept-shortcuts{display:flex;gap:6px 14px;align-items:center;flex-wrap:wrap}.dept-shortcuts a{color:#174d53;font-size:14px}.dept-index{padding-block:22px;scroll-margin-top:18px}.dept-head{display:flex;justify-content:space-between;align-items:center;gap:12px}.dept-head h2{font:600 clamp(24px,3vw,35px) Georgia;margin:0 0 12px}.dept-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,155px),1fr));gap:12px}.dept-grid a{background:#f6f5ef;border:1px solid #deded5;border-radius:9px;padding:9px;color:#1d3737;font-size:15px;font-weight:650;text-decoration:none}.dept-grid img{display:block;width:100%;height:110px;object-fit:contain;background:white;margin-bottom:7px}.dept-grid a:hover,.dept-grid a:focus-visible{outline:2px solid #24584f}@media(max-width:560px){.dept-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.dept-shortcuts{gap:5px 12px}.dept-grid img{height:90px}}</style>"""
JS="""const category=new URLSearchParams(location.search).get('department');
const list=document.getElementById('instant-catalog');
if(category&&list){const input=list.querySelector('input[type=search]');const tiles=[...list.querySelectorAll('a[data-search]')];const rooms=['living room','bedroom','kitchen','utility','dining room','bathroom','balcony','study'];
function department(a){const title=a.querySelector('h2,h3')?.textContent.trim().toLowerCase()||'';let tail=a.dataset.search.slice(title.length).trim().toLowerCase();const room=rooms.find(r=>tail.endsWith(' '+r));return room?tail.slice(0,-room.length).trim():tail}
if(input&&tiles.some(a=>department(a)===category)){input.value=category;for(const a of tiles)a.style.display=department(a)===category?'':'none';const heading=list.querySelector('h1');if(heading){const original=heading.textContent;heading.textContent=category.replace(/(^|\\s)\\S/g,c=>c.toUpperCase());input.addEventListener('input',()=>{heading.textContent=original},{once:true})}}}"""
def patch(home,shop):
    cats=catalogue(shop)
    def href(c):return '/shop.html?department='+quote(c,safe='')
    first=['furniture','lighting & electrical','kitchen & dining','storage & organization','wall décor']
    ordered=sorted(cats,key=lambda c:(first.index(c) if c in first else 99,c))
    short='<nav class="dept-shortcuts" aria-label="Shop departments"><a href="#sty-departments"><strong>Shop by category</strong></a>'+''.join('<a href="'+href(c)+'">'+escape(c.title())+'</a>' for c in ordered[:4])+'<a href="#sty-departments">All categories ↓</a></nav>'
    grid='<section id="sty-departments" class="dept-index"><div class="dept-head"><h2>Shop by category</h2><a href="/shop.html">View all products</a></div><div class="dept-grid">'+''.join('<a href="'+href(c)+'"><img loading="lazy" src="'+escape(cats[c])+'" alt="">'+escape(c.title())+'</a>' for c in ordered)+'</div></section>'
    if 'id="sty-departments"' not in home:
        if home.count('<section class="studio-hero"')!=1:raise ValueError('Homepage hero changed')
        home=re.sub(r'<nav class="market-rail".*?</nav>','',home,flags=re.S)
        home=re.sub(r'<section class="studio-hero".*?</section>',lambda m:short+m[0]+grid,home,count=1,flags=re.S).replace('</head>',CSS+'</head>',1)
    if '/sty-departments.js' not in shop:shop=shop.replace('</body>','<script type="module" src="/sty-departments.js"></script></body>',1)
    return home,shop
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    names=['/index.html','/shop.html']
    before=[get(SITE+p+'?v='+old.split('/')[-1]).decode() for p in names]
    for p,a,b in zip(names,before,patch(*before)):
        if a!=b:changes[p]=b.encode()
    if '/sty-departments.js' not in paths:changes['/sty-departments.js']=JS.encode()
    if not changes:print('SHOP CATEGORIES ALREADY LIVE');return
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
        {"message":"Expose all published departments on the storefront"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("SHOP CATEGORIES LIVE")

if __name__=="__main__": publish()

