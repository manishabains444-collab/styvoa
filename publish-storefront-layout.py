"""Update the existing Styvoa homepage and shop presentation."""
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
CSS="""<style id="sty-market-v1">
html body{background:#edf0ee}body header.sty-header{display:block;background:#142331;color:white;padding:0;border:0}header.sty-header .sty-top{background:#142331;color:#e3ebe6;text-align:left;padding:5px max(3vw,15px);font:12px system-ui}header.sty-header .sty-bar{display:flex;align-items:center;gap:18px;background:#142331;color:white;padding:10px max(3vw,15px)}header.sty-header .sty-brand{color:white;text-decoration:none;font:bold 32px Georgia}header.sty-header .sty-brand small{display:none}header.sty-header .sty-search{display:flex;flex:1;margin:0;max-width:none}header.sty-header .sty-search input{min-width:0;max-width:none;width:100%;margin:0;border:0;padding:10px 12px;border-radius:6px 0 0 6px;background:white;color:#17242e;font:16px system-ui}header.sty-header .sty-search button{padding:0 16px;border:0;border-radius:0 6px 6px 0;background:#ffbf66;color:#182531;font-weight:700}body header.sty-header nav.sty-links,body header.sty-header nav.sty-links a{background:#142331!important;color:white!important}body header.sty-header nav.sty-subnav,body header.sty-header nav.sty-subnav a{background:#263949!important;color:white!important}header.sty-header nav{display:flex;align-items:center;gap:16px}header.sty-header nav a{font:600 14px system-ui;text-decoration:none;white-space:nowrap}header.sty-header nav.sty-subnav{overflow-x:auto;padding:10px max(3vw,15px)}.market-rail{max-width:1360px;margin:18px auto;display:grid;grid-template-columns:1.35fr repeat(4,1fr);gap:12px;padding:0 16px}.market-rail a{display:flex;flex-direction:column;justify-content:space-between;overflow:hidden;border-radius:12px;padding:16px;text-decoration:none;color:#152a30;background:#f4dbc1;font:700 clamp(18px,2vw,28px)/1.12 system-ui}.market-rail a:nth-child(2){background:#dde8d3}.market-rail a:nth-child(3){background:#f9dda0}.market-rail a:nth-child(4){background:#e8dcec}.market-rail a:nth-child(5){background:#cde4e7}.market-rail img{margin-top:16px;width:100%;height:clamp(125px,12vw,190px);object-fit:contain;background:#fff;border-radius:7px}.market-rail .room-tile img{object-fit:cover}#instant-catalog .grid{gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(190px,100%),1fr))}#instant-catalog .card{background:white;border-radius:10px}body .studio-hero{max-width:1360px;margin-inline:auto}body #studio-heading{font-size:clamp(32px,4vw,60px)}@media(max-width:860px){header.sty-header .sty-bar{flex-wrap:wrap;gap:10px}header.sty-header .sty-search{order:3;flex:1 0 100%}header.sty-header nav.sty-links{margin-left:auto;gap:9px;flex-wrap:wrap}.market-rail{display:flex;overflow-x:auto;scroll-snap-type:x proximity}.market-rail a{flex:0 0 min(60vw,220px);scroll-snap-align:start}}@media(max-width:480px){header.sty-header nav.sty-links a{font-size:12px}}
</style>"""
JS="""const form=document.querySelector('.sty-header .sty-search');
function run(term){const input=document.querySelector('#instant-catalog input[type=search]');if(input){input.value=term;input.dispatchEvent(new Event('input',{bubbles:true}));input.scrollIntoView({block:'center'});return true}return false}
form?.addEventListener('submit',ev=>{const q=form.elements.q.value.trim();ev.preventDefault();const design=/^(?:room design|design a room|interior design|whole home design)$/i.test(q);if(design){location.assign('/#'+(/whole/i.test(q)?'whole-home':'design'));return}if(!run(q))location.assign('/shop.html?q='+encodeURIComponent(q))});
const q=new URLSearchParams(location.search).get('q');if(q&&form){form.elements.q.value=q;run(q)}"""
def pages(home,shop):
    header=re.search(r'<header class="sty-header">.*?</header>',home,re.S)[0]
    cards=re.findall(r'<a class="card" data-search="([^"]+)"[^>]*><img[^>]*src="(/catalog-thumbs/[^"]+)"',shop)
    tiles=[('Design your space','/#design','/images/styvoa-living-room.webp')]
    for label,query in [('Lighting','lamp'),('Wall shelves','shelf'),('Coffee tables','coffee table'),('Wall art','poster')]:
        photo=next((pic for name,pic in cards if query in unescape(name).lower()),None)
        if photo:tiles.append((label,'/shop.html?q='+quote(query),photo))
    if len(tiles)<4:raise ValueError('Catalogue thumbnails unavailable')
    rail='<nav class="market-rail" aria-label="Explore Styvoa">'+''.join('<a class="'+('room-tile' if i==0 else 'product-tile')+'" href="'+escape(url)+'">'+label+'<img src="'+escape(img)+'" alt="" loading="lazy"></a>' for i,(label,url,img) in enumerate(tiles))+'</nav>'
    if 'sty-market-v1' not in home:
        home,n=re.subn(r'(<section class="studio-hero".*?</section>)',lambda m:m[0]+rail,home,count=1,flags=re.S)
        if not n:raise ValueError('Design hero changed')
    if 'sty-market-v1' not in shop:
        shop,n=re.subn(r'<header\b.*?</header>',lambda _:header.replace('href="#','href="/#'),shop,count=1,flags=re.S)
        if not n:raise ValueError('Shop header changed')
    def finish(page):
        if 'sty-market-v1' in page:return page
        return page.replace('</head>',CSS+'</head>',1).replace('</body>','<script type="module" src="/market-search-v1.js"></script></body>',1)
    return finish(home),finish(shop)
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    names=['/index.html','/shop.html']
    before=[get(SITE+p+'?v='+old.split('/')[-1]).decode() for p in names]
    for p,a,b in zip(names,before,pages(*before)):
        if a!=b:changes[p]=b.encode()
    if '/market-search-v1.js' not in paths:changes['/market-search-v1.js']=JS.encode()
    if not changes:print('STYVOA STOREFRONT ALREADY LIVE');return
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
        {"message":"Update Styvoa homepage and shop layout"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA STOREFRONT LIVE")

if __name__=="__main__": publish()

