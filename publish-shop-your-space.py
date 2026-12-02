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





def patch(home):
    if 'id="shop-your-space"' in home: return home
    pattern=r'<div class="svc-visual"><div><div class="sty-kicker">DESIGN INSPIRATION</div>.*?</div>(<img id="svc-room-image"[^>]*>)</div>'
    content="""<section class="svc-visual" id="shop-your-space" aria-labelledby="space-heading"><div>
    <div class="sty-kicker">SHOP YOUR SPACE</div><h3 id="space-heading">Find the finishing touches for your home</h3>
    <p class="svc-lead">Shop lighting, furniture and décor to bring your room together. Looking for a particular piece? Send us a photo, a link or a description. We’ll look for it and share the options we find.</p>
    <div class="space-actions"><a class="sty-cta" href="/shop.html">Shop home décor</a><a class="request-choice" href="#design-request" data-service="Product Request">Request a product</a></div></div>"""
    result,count=re.subn(pattern,lambda m:content+m[1]+"</section>",home,flags=re.S)
    if count!=1: raise ValueError("The design inspiration section has changed; check it before publishing.")
    css="""<style>#shop-your-space{margin:clamp(24px,4vw,52px) 0;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);align-items:center}
    #shop-your-space #svc-room-image{width:100%;height:auto;aspect-ratio:2/1;object-fit:contain;align-self:center}
    #shop-your-space .space-actions{display:flex;align-items:center;flex-wrap:wrap;gap:12px 20px}
    #shop-your-space .space-actions a{display:inline-flex;align-items:center;min-height:44px}
    @media(max-width:720px){#shop-your-space{grid-template-columns:minmax(0,1fr);gap:16px}}</style>"""
    return result.replace("</head>",css+"</head>",1)

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    home=get(SITE+"/index.html?release="+old.split("/")[-1]).decode()
    changes={"/index.html":patch(home).encode()}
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
        {"message":"Improve home decor shopping and sourcing section"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("HOME SHOPPING SECTION LIVE")

if __name__=="__main__": publish()
