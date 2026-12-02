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






def patch(page):
    if 'id="admin-monochrome"' in page: return page
    def change(a,b):
        nonlocal page
        if page.count(a)!=1: raise ValueError("Admin code changed near "+a[:50])
        page=page.replace(a,b,1)
    change("async function render(success=''){if(!uid)return;", """let inventoryCache=null;
function navRecords(name,reuse,session){
 if(name!=='products')return records(name);
 if(reuse && inventoryCache && inventoryCache.session===session && Date.now()-inventoryCache.at<20000)return inventoryCache.job;
 const entry={session,at:Date.now(),job:records(name)};
 inventoryCache=entry;
 entry.job.catch(()=>{if(inventoryCache===entry)inventoryCache=null});
 return entry.job;
}
async function render(success='',reuse=false){if(!uid)return;if(!reuse)inventoryCache=null;""")
    change("await records(n));if(page==='Overview')","await navRecords(n,reuse,g));if(page==='Overview')")
    change("function clear(){uid=null;","function clear(){inventoryCache=null;uid=null;")
    change("current=p;nav();render()","if(current===p)return;current=p;nav();render('',true)")
    change("await Promise.all([verify(),loadStockSchema(),...jobs])","await Promise.all([verify(),...(['Catalog','Inventory','Manage Orders','Purchasing'].includes(page)?[loadStockSchema()]:[]),...jobs])")
    def neutral(m):
        value=m[0][1:]
        if len(value) in (3,4): value=''.join(x*2 for x in value)
        level=round(sum(int(value[i:i+2],16)*w for i,w in [(0,.2126),(2,.7152),(4,.0722)]))
        return '#'+('%02x'%level)*3+value[6:]
    def mono(m):
        return re.sub(r'#[a-fA-F0-9]{3,8}\b',lambda h:neutral(h) if len(h[0]) in (4,5,7,9) else h[0],m[0])
    page=re.sub(r'<style\b[^>]*>.*?</style>',mono,page,flags=re.S|re.I)
    css="""<style id="admin-monochrome">
body{background:#f7f7f7;color:#171717;accent-color:#181818}
.panel,.tile,dialog{background:#fff;color:#171717;border-color:#d4d4d4}
.hero,button.primary,button.active,#nav button.active{background:#151515;color:#fff;border-color:#151515}
.muted{color:#575757}.hero h2,.hero p{color:#fff}
button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid currentColor;outline-offset:2px}
</style>"""
    change('</head>',css+'</head>')
    return page

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    path='/admin.html'
    before=get(SITE+path+"?release="+old.split("/")[-1]).decode()
    after=patch(before)
    if before==after: print("ADMIN UPDATE ALREADY LIVE");return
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
        {"message":"Improve inventory tab loading and apply monochrome admin theme"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("BLACK AND WHITE ADMIN LIVE")

if __name__=="__main__": publish()
