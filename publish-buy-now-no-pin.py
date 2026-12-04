"""Remove delivery PIN preview from Buy Now review, preserving checkout validation."""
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








def patch(src):
    start=src.index('function cartPage(products,db)')
    end=src.index('function featureList(',start)
    segment=src[start:end]
    if 'STYVOA_BUY_NOW_NO_PIN_V1' in segment:
        return src
    needle='deliveryPreview(db,total,null)'
    if segment.count(needle)!=1:
        raise RuntimeError('Unexpected cart summary; no release published.')
    segment=segment.replace(needle,"/* STYVOA_BUY_NOW_NO_PIN_V1 */(direct?e('p','Delivery charges calculated at checkout.','muted'):deliveryPreview(db,total,null))",1)
    return src[:start]+segment+src[end:]

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    def read(path):
        return get(SITE+path+'?version='+old.split('/')[-1]).decode()
    page=read('/cart.html')
    refs=re.findall(r'<script\b[^>]*\bsrc=["\'](/?storefront(?:[-.][\w-]+)?\.js)(?:\?[^"\']*)?["\']',page,re.I)
    if len(refs)!=1:
        raise RuntimeError('Cannot identify cart module; no release published.')
    path='/'+refs[0].lstrip('/')
    if path not in paths:
        raise RuntimeError('Cart module not present in live hosting release.')
    src=read(path)
    updated=patch(src)
    if updated==src:
        print('BUY NOW NO PIN ALREADY LIVE')
        return
    # Use a new content-addressed module only on the cart page to avoid stale cache
    # and leave checkout, product pages and other modules untouched.
    asset='/storefront-buy-review-'+hashlib.sha256(updated.encode()).hexdigest()[:16]+'.js'
    pattern=r'(<script\b[^>]*\bsrc=["\'])'+re.escape(refs[0])+r'(?:\?[^"\']*)?(["\'])'
    page,n=re.subn(pattern,lambda m:m[1]+asset+m[2],page,flags=re.I)
    if n!=1:
        raise RuntimeError('Cannot update cart module reference.')
    changes={'/cart.html':page.encode(),asset:updated.encode()}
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
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Remove PIN checker from Buy Now item review only'})
    for p,data in changes.items():
        if get(SITE+quote(p)+'?verify='+str(time.time_ns()))!=data:
            raise RuntimeError('Published; verification pending for '+p)
    print('BUY NOW NO PIN LIVE')

if __name__=='__main__': publish()
