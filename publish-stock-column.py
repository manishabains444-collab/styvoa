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






EDITOR = """function inlineStockEditor(product){
 const wrap=E('div','','inline-stock'),input=E('input'),message=E('small','','muted');
 input.type='number';input.min='0';input.step='1';input.inputMode='numeric';
 input.value=Number.isSafeInteger(product.stock)?String(product.stock):'';
 input.setAttribute('aria-label','Stock quantity for '+product.name);
 message.setAttribute('role','status');
 const save=btn('Save',async()=>{
   if(input.disabled)return;
   const amount=Number(input.value);
   if(!/^[0-9]+$/.test(input.value)||!Number.isSafeInteger(amount)){message.textContent='Enter a whole quantity of zero or more.';return}
   input.disabled=save.disabled=true;message.textContent='Saving…';
   const expected=product.stock;
   try{
     await verify();
     await runTransaction(db,async tx=>{
       const ref=doc(db,'products',product.id),pub=doc(db,'public_products',product.id);
       const record=await tx.get(ref);
       if(!record.exists()||record.data().archived===true)throw Error('Product unavailable.');
       const current=record.data();
       if(current.stock!==expected)throw Error('Stock changed. Refresh before saving.');
       const listing=current.published===true?await tx.get(pub):null;
       if(current.published===true&&!listing.exists())throw Error('Public listing missing. Sync this product first.');
       tx.update(ref,{stock:amount,...stamp()});
       if(listing)tx.update(pub,{stock_quantity:amount,available:amount>0&&(!onDemand(current)||current.purchaseAvailable===true)});
     });
     product.stock=amount;message.textContent='Saved';
     await render('Stock updated.');
   }catch(err){message.textContent=err.message||'Could not save stock.'}
   finally{input.disabled=save.disabled=false}
 },'small');
 input.onkeydown=ev=>{if(ev.key==='Enter'){ev.preventDefault();save.click()}};
 wrap.append(input,save,message);return wrap;
}
"""
def patch(page):
    if 'function inlineStockEditor(' in page:return page
    for old,new in [
        ("'Availability model','Visibility','Private source'", "'Availability model','Update stock','Visibility','Private source'"),
        ("'Own stock · '+num(r.stock),chip(r.published?", "'Own stock · '+num(r.stock),inlineStockEditor(r),chip(r.published?"),
        ("function bulkInventory(p,rows){",EDITOR+"function bulkInventory(p,rows){"),
        ("</head>",'<style>.inline-stock{min-width:7.5rem;display:grid;grid-template-columns:4.5rem auto;gap:4px}.inline-stock input{width:100%;min-width:0;box-sizing:border-box}.inline-stock small{grid-column:1/-1}</style></head>')
    ]:
        if page.count(old)!=1: raise ValueError("Catalog layout changed near "+old[:40])
        page=page.replace(old,new,1)
    return page

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current();paths=file_map(old);path="/admin.html"
    before=get(SITE+path+"?check="+str(time.time_ns())).decode();after=patch(before)
    if before==after:print("STOCK COLUMN ALREADY LIVE");return
    for js in re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>',after,re.S):
        subprocess.run(["node","--input-type=module","--check"],input=js.encode(),check=True)
    changes={path:after.encode()}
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
        {"message":"Add per-product stock editor to admin catalog"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STOCK COLUMN LIVE")

if __name__=="__main__": publish()
