"""Streamline delivery entry and handoff to the existing payment page."""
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







CLIENT="const root=document.getElementById('app');\nconst cart=location.pathname.includes('cart.html');\nconst pinKey='styvoa.cart.delivery-pin';\nfunction remember(value){try{if(/^[1-9][0-9]{5}$/.test(value))sessionStorage.setItem(pinKey,value);else sessionStorage.removeItem(pinKey)}catch{}}\nfunction previousPin(){try{return sessionStorage.getItem(pinKey)||''}catch{return ''}}\nfunction restorePin(input){\n  const saved=previousPin();\n  if(!input.value&&/^[1-9][0-9]{5}$/.test(saved)){\n    input.value=saved;input.dispatchEvent(new Event('input',{bubbles:true}));\n  }\n  input.addEventListener('input',()=>remember(input.value));\n}\nconst seen=new WeakSet();\nfunction enhance(){\n  if(cart){\n    const pin=root.querySelector('input[aria-label=\"Delivery PIN code\"],input[placeholder=\"Delivery PIN code\"]');\n    if(pin&&!seen.has(pin)){seen.add(pin);pin.autocomplete='shipping postal-code';restorePin(pin)}\n    return;\n  }\n  const form=root.querySelector('form.delivery-form');\n  if(!form||seen.has(form))return;\n  const pin=form.querySelector('#delivery-pin');if(!pin)return;\n  seen.add(form);form.autocomplete='on';\n  const fields={name:'name',phone:'tel-national',email:'email',street:'address-line1',area:'address-line2',city:'address-level2',state:'address-level1',pin:'postal-code'};\n  for(const [key,hint] of Object.entries(fields)){\n    const input=form.querySelector('#delivery-'+key);\n    if(input){input.name=key;input.autocomplete='shipping '+hint}\n  }\n  restorePin(pin);\n  const total=node=>node?.querySelector('.price')?.textContent.trim();\n  let shown='';\n  form.addEventListener('input',()=>{shown=''});\n  form.addEventListener('submit',()=>{shown=total(form.querySelector('.cart-summary'))||''},true);\n  const review=form.nextElementSibling;\n  if(!review)return;\n  new MutationObserver(()=>{\n    const next=review.querySelector('a[href*=\"payment.html\"]');\n    const confirmed=total(review);\n    if(!next||!confirmed)return;\n    if(shown&&confirmed===shown&&form.querySelector('[role=status]')?.textContent==='Review your final total before continuing.'){\n      shown='';location.assign(next.href);\n    }else{next.focus()}\n  }).observe(review,{childList:true,subtree:true});\n}\nif(root){new MutationObserver(enhance).observe(root,{childList:true,subtree:true});enhance()}\n"
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    asset='/easy-delivery-v1.js'
    marker='<script type="module" src="'+asset+'"></script>'
    for path in ['/cart.html','/checkout.html']:
        page=get(SITE+path+'?version='+old.split('/')[-1]).decode()
        if marker not in page:
            if '</body>' not in page or 'id="app"' not in page:raise ValueError('Unexpected storefront markup: '+path)
            changes[path]=page.replace('</body>',marker+'</body>',1).encode()
    if asset not in paths or get(SITE+asset)!=CLIENT.encode():changes[asset]=CLIENT.encode()
    if not changes:print('EASY CHECKOUT ALREADY LIVE');return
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
        {"message":"Enable checkout autofill, reuse cart PIN and streamline payment navigation"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("EASY CHECKOUT LIVE")

if __name__=="__main__": publish()

