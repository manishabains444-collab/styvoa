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

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    page=get(SITE+'/index.html?release='+old.split('/')[-1]).decode()
    projects=None
    if len(sys.argv)>1:
        with open(sys.argv[1],encoding='utf8') as f:projects=json.load(f)
        if not isinstance(projects,list) or not projects or not all(p.get('approved_for_publication') is True for p in projects):raise ValueError('Supply the complete list of approved projects')
    updated=patch(page,projects)
    if updated==page:
        print('Customer projects section already present')
        return
    changes={'/index.html':updated.encode()}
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
        {"message":"Update homepage customer projects section"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("CUSTOMER PROJECTS LIVE")

if __name__=="__main__": publish()

