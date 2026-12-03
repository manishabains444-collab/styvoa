"""Publish the four requested storefront corrections to the existing Styvoa release."""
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
from urllib.error import HTTPError
PID="0Ov6QrFfyjHqJoI29vVH"
DB="https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents"
TICKET_LINK='<a href="/help.html#raise-ticket">Raise a support ticket</a>'
PAT=r'<a\b[^>]*href=["\'](?:/help\.html)?#raise-ticket["\'][^>]*>\s*Raise a support ticket\s*</a>'
CSS="""<style id="sty-readable-nav">body header nav,body header nav.sty-links,body header nav.sty-subnav{background:#f7f3eb!important;color:#193b39!important}body header nav a,body header nav a:visited,body header.sty-header nav a,body header.launch-contact>a{color:#193b39!important;background:#f7f3eb!important}body header nav a:hover,body header nav a:focus-visible{text-decoration:underline;outline-offset:2px}
#customer-projects .proof-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}#customer-projects figure{margin:0}#customer-projects img{display:block;width:100%;height:auto}#customer-projects blockquote{margin:1rem 0;padding-left:1rem;border-left:3px solid currentColor}</style>"""

def portfolio(entries):
    cards=[]
    for e in entries:
        if e.get("approved_for_publication") is not True:continue
        title=e.get("project","").strip()
        if not title:raise ValueError("Approved project needs its actual project title")
        pics=[]
        for key,label in [('before','Before'),('after','After')]:
            url=e.get(key,'')
            if not url.startswith('https://'):raise ValueError("Approved project needs two public HTTPS photo URLs")
            pics.append('<figure><img loading="lazy" src="'+escape(url,quote=True)+'" alt="'+escape(title+' — '+label,quote=True)+'"><figcaption>'+label+'</figcaption></figure>')
        review=e.get('testimonial','').strip()
        cards.append('<article><h3>'+escape(title)+'</h3><div class="proof-pair">'+''.join(pics)+'</div>'+(('<h4>Customer testimonial</h4><blockquote>'+escape(review)+'</blockquote>') if review else '')+'</article>')
    return '<section class="svc-section" id="customer-projects"><h2>Customer projects &amp; testimonials</h2>'+(''.join(cards) or '<p>Customer-approved before-and-after photographs and feedback will appear here as projects are shared.</p>')+'</section>'

def patch_page(path,page,available,entries=None):
    pos=page.lower().rfind('</footer>')
    if pos<0:
        page=page.replace('</body>','<footer></footer></body>',1)
    # Preserve sentences that relied on a ticket link as their subject.
    page=re.sub('(<p[^>]*>)'+PAT+r'(?=\s+(?:with|and|to)\b)',r'\1Use the support link in the footer',page,flags=re.I)
    page=re.sub(r'(?<=, )'+PAT+r'(?=\s+and\b)','use the support link in the footer',page,flags=re.I)
    page=re.sub(PAT,'',page,flags=re.I)
    pos=page.lower().rfind('</footer>')
    page=page[:pos]+TICKET_LINK+page[pos:]
    if 'id="sty-readable-nav"' not in page:page=page.replace('</head>',CSS+'</head>',1)
    if path=='/index.html':
        if 'id="customer-projects"' not in page:
            anchor='<section class="svc-section" id="design-request">'
            if page.count(anchor)!=1:raise ValueError("Cannot locate design form")
            page=page.replace(anchor,portfolio(entries or [])+anchor)
        elif entries is not None:
            page=re.sub(r'<section class="svc-section" id="customer-projects">.*?</section>',lambda _:portfolio(entries),page,count=1,flags=re.S)
    if not available and path in ('/shop.html','/index.html'):
        page=re.sub(r'<a\b[^>]*href="/product\.html\?id='+PID+r'"[^>]*>.*?</a>','',page,flags=re.S)
    return page

def firestore(path,data=None):
    req=Request(DB+path,data=json.dumps(data).encode() if data is not None else None,headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    with urlopen(req,timeout=60) as r:return json.load(r)

def lamp():
    private=firestore('/products/'+PID)
    try:public=firestore('/public_products/'+PID)
    except HTTPError as e:
        if e.code!=404:raise
        public=None
    f=private['fields']
    def val(k,default=None):return next(iter(f.get(k,{}).values()),default)
    if 'barlast' not in val('name','').lower():raise ValueError("BARLAST identity mismatch")
    stock=f.get('stock',{}).get('integerValue')
    if stock is None or int(stock)<0:raise ValueError("BARLAST stock unknown; enter the verified count in Inventory")
    buy=int(stock)>0 and val('archived')!=True and (val('fulfilmentMode')!='Purchase on order' or val('purchaseAvailable') is True)
    def update(d,fields):
        return {'update':{'name':d['name'],'fields':fields},'updateMask':{'fieldPaths':list(fields)},'currentDocument':{'updateTime':d['updateTime']}}
    def verify(d):return {'verify':d['name'],'currentDocument':{'updateTime':d['updateTime']}}
    if buy:
        if float(val('price',0))-float(val('discount',0))!=1990:raise ValueError("BARLAST admin price differs from 1990; verify before publishing")
        if not public or val('published')!=True:raise ValueError("Verified stock exists but listing is unpublished; publish BARLAST from Catalog first.")
        fields={'stock_quantity':{'integerValue':stock},'available':{'booleanValue':True},'price':{'integerValue':'1990'}}
        writes=[verify(private),update(public,fields)]
    else:
        writes=[update(private,{'published':{'booleanValue':False}})]
        if public:writes.append({'delete':public['name'],'currentDocument':{'updateTime':public['updateTime']}})
    firestore(':commit',{'writes':writes})
    if buy:
        checked=firestore('/public_products/'+PID)['fields']
        if not all(checked.get(k)==v for k,v in fields.items()):raise ValueError("Stock read-back failed")
    print("BARLAST:",("available, verified inventory "+stock) if buy else "removed from public catalogue; admin record retained",flush=True)
    return buy

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current();paths=file_map(old); changes={}
    entries=None
    if len(sys.argv)>1:
        with open(sys.argv[1],encoding='utf8') as f:entries=json.load(f)
        portfolio(entries)
    available=lamp()
    def read(path):return get(SITE+path+'?release='+old.split('/')[-1]).decode()
    for path in paths:
        if not path.endswith('.html') or path in ('/admin.html','/customer-room-view.html') or path.count('/')!=1:continue
        page=read(path)
        if '<header' not in page or '</body>' not in page:continue
        changed=patch_page(path,page,available,entries)
        if page!=changed:changes[path]=changed.encode()
    path='/launch-contact.js';original=read(path)
    if 'styvoa-footer-ticket' not in original:
        changed=original+"""
// styvoa-footer-ticket: keep one customer support entry in the last footer.
const footer=[...document.querySelectorAll('footer')].pop();
if(footer){const links=[...document.querySelectorAll('a[href]')].filter(a=>a.textContent.trim().toLowerCase()==='raise a support ticket');
const keep=links.find(a=>footer.contains(a));for(const a of links){if(a!==keep)a.remove()}
if(!keep){const a=document.createElement('a');a.href='/help.html#raise-ticket';a.textContent='Raise a support ticket';footer.append(a)}}
"""
        changes[path]=changed.encode()
    if not available and '/sitemap.xml' in paths:
        source=read('/sitemap.xml');updated=re.sub(r'<url>\s*<loc>https://styvoa\.web\.app/product\.html\?id='+PID+r'</loc>[^<]*(?:<(?!/url>)[^>]+>[^<]*)*</url>','',source)
        if source!=updated:changes['/sitemap.xml']=updated.encode()
    if not changes: print("FOUR UPDATES ALREADY LIVE");return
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
        {"message":"Update BARLAST listing, support link, navigation contrast and project portfolio"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("FOUR UPDATES LIVE")

if __name__=="__main__": publish()

