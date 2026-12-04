"""Show stock availability without exposing exact counts in customer purchase views."""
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
    pattern=r'function stockLabel\(p\)\s*\{[^{}]*\}'
    matches=list(re.finditer(pattern,src))
    if len(matches)!=1:
        raise RuntimeError('Cannot uniquely locate stock status function.')
    out=re.sub(pattern,"function stockLabel(p) { /* STYVOA_STOCK_STATUS_ONLY_V1 */ return qtyAllowed(p,1) ? 'In stock' : 'Out of stock'; }",src,count=1)
    return out

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):
        return get(SITE+p+'?version='+old.split('/')[-1]).decode()
    pattern=r'(<script\b[^>]*\bsrc=["\'])(/?storefront(?:[-.][\w-]+)?\.js)(?:\?[^"\']*)?(["\'])'
    # Read each page's actual live module to preserve all previous checkout fixes.
    for p in ('/product.html','/cart.html','/shop.html','/checkout.html','/payment.html'):
        if p not in paths:raise RuntimeError('Missing live page '+p)
        page=read(p)
        refs=list(re.finditer(pattern,page,re.I))
        if len(refs)!=1:raise RuntimeError('Cannot identify storefront module for '+p)
        module='/'+refs[0][2].lstrip('/')
        if module not in paths:raise RuntimeError('Missing live module '+module)
        src=read(module);updated=patch(src)
        # Ensure detail and cart display a status even if a previous update removed it.
        if p=='/product.html':
            start=updated.index('function detail(')
            end=updated.index('const valid=',start)
            section=updated[start:end]
            if 'stockLabel(p)' not in section:
                anchor='priceDisplay(p),purchasePanel(p)'
                if section.count(anchor)!=1:raise RuntimeError('Cannot find product stock position.')
                section=section.replace(anchor,"priceDisplay(p),e('p',stockLabel(p)),purchasePanel(p)",1)
                updated=updated[:start]+section+updated[end:]
        if p=='/cart.html':
            start=updated.index('function cartPage(')
            end=updated.index('function featureList(',start)
            section=updated[start:end]
            if 'stockLabel(p)' not in section:
                anchor='priceDisplay(p));if(qtyAllowed(p,item.qty))'
                if section.count(anchor)!=1:raise RuntimeError('Cannot find cart stock position.')
                section=section.replace(anchor,"priceDisplay(p),e('p',stockLabel(p),'muted'));if(qtyAllowed(p,item.qty))",1)
                updated=updated[:start]+section+updated[end:]
        if updated==src:continue
        subprocess.run(['node','--input-type=module','--check'],input=updated.encode(),check=True)
        asset='/storefront-stock-status-'+hashlib.sha256(updated.encode()).hexdigest()[:16]+'.js'
        page=re.sub(pattern,lambda m:m[1]+asset+m[3],page,count=1,flags=re.I)
        changes[p]=page.encode();changes[asset]=updated.encode()
    if not changes:print('STOCK STATUS ONLY ALREADY LIVE');return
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
            with urlopen(req,timeout=90) as response:response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if file_map(version)!=expected or current()!=old:raise RuntimeError('Live version or file list changed. No release published.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Show In stock or Out of stock instead of exact inventory counts'})
    for p,data in changes.items():
        if get(SITE+quote(p)+'?verify='+str(time.time_ns()))!=data:raise RuntimeError('Published; verification pending for '+p)
    print('STOCK STATUS ONLY LIVE')

if __name__=='__main__':publish()
