"""Update the home shopping and product sourcing section on the existing Styvoa Firebase site."""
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






def patch(path,page):
    link='<a href="/help.html#raise-ticket">Raise a support ticket</a>'
    page=re.sub('(?:'+re.escape(link)+r'\s*){2,}',lambda _:link,page)
    if path=='/about.html':
        old='Styvoa offers home shopping, interior design and product requests in India. We may arrange products after receiving orders. Our team confirms availability and handles customer support directly.'
        new="""Styvoa helps you plan a room or a whole home around your space, style and budget. Start with a room photo. We review your brief and confirm the scope on WhatsApp before requesting payment.</p><h2>What you receive</h2><p>Your design package includes a layout, the agreed design views and a shopping list. The <a href="/#design">design packages</a> show the price, target delivery time and included revisions.</p><h2>Shopping and product sourcing</h2><p>You can buy individual pieces from the <a href="/shop.html">shop</a> or send a <a href="/#product-request">free product request</a> with a photo or link. Some pieces are sourced after you order. Check the delivery charge for your PIN and review the final total before you pay."""
        page=page.replace(old,new)
    if path=='/index.html':
        page=page.replace('Home shopping · Interior design · Product sourcing','Interior design · Home shopping · Product sourcing')
        page=page.replace('Styvoa – Home Decor, Furniture &amp; Interior Design India','Styvoa – Room &amp; Whole Home Interior Design in India').replace('Styvoa – Home Decor, Furniture & Interior Design India','Styvoa – Room &amp; Whole Home Interior Design in India')
        page=page.replace('Shop furniture, home decor, lighting and home essentials in India. Explore room design from ₹499, whole-home design and product sourcing with Styvoa.','Plan your room with Styvoa. Explore design packages, sample room views and home décor. Send a room photo for a design request; pay after scope confirmation.'.replace('; pay','. Pay'))
        page=page.replace('<h2>Sample designs — illustrative</h2>','<h2>Sample room design</h2><p>This living room illustrates a design direction. Your own layout and finishes are agreed after we review your room photo and brief.</p>')
    if path=='/shipping.html':
        page=page.replace('Contact WhatsApp with your order reference for tracking or receipt assistance.', 'For tracking or receipt assistance, <a href="/help.html#raise-ticket">raise a support ticket</a> and include your order reference.')
    return page

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current();paths=file_map(old);changes={}
    for name in ['index','about','shop','product','cart','checkout','payment','account','help','shipping','refund','terms','privacy','design-payment']:
        path='/'+name+'.html'
        if path not in paths: continue
        before=get(SITE+path+'?release='+old.split('/')[-1]).decode()
        after=patch(path,before)
        if before!=after:changes[path]=after.encode()
    if not changes:print("SERVICE AND SUPPORT UPDATE ALREADY LIVE");return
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
        {"message":"Clarify design service, sourcing, samples and support"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("SERVICE AND SUPPORT UPDATE LIVE")

if __name__=="__main__": publish()
