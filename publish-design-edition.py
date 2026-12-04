"""Show shopping lists only when opened from the customer menu."""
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
STYLE='body section.studio-hero[aria-labelledby]{display:grid!important;grid-template-columns:minmax(0,4fr) minmax(0,6fr)!important;align-items:stretch!important;gap:0!important;padding:0!important;width:min(100%,1440px)!important;max-width:1440px!important;margin:0 auto!important;background:#f3ede2!important;color:#302c25}\n.studio-hero .studio-copy{box-sizing:border-box;padding:clamp(26px,4.2vw,76px)!important;align-self:center}\nbody .studio-hero #studio-heading{color:#302c25;font:normal clamp(40px,4.8vw,76px)/.99 Georgia,serif!important;letter-spacing:-.048em;max-width:13ch;margin:18px 0}\n.studio-hero .studio-copy>p{line-height:1.55;max-width:42ch}\nbody .studio-hero .studio-rates{padding:12px 0;border-block:1px solid #cdc4b7;color:#493c30}\nbody .studio-hero .studio-view:not(.comparing){display:grid;grid-template-rows:1fr auto;border-radius:0;box-shadow:none;background:#302c25}\nbody section.studio-hero .studio-view:not(.comparing) .studio-photo.reference-scene{height:100%!important;min-height:320px;aspect-ratio:auto!important;border-radius:0}\nbody section.studio-hero .studio-photo img{object-fit:cover;height:100%!important}\nbody .studio-hero .studio-view .studio-toggle{margin:0;background:#302c25;color:white;border:0;border-radius:0;width:100%;min-height:44px;font:500 14px system-ui}\nbody .studio-hero .studio-primary{background:#49392f!important;color:white!important;border-radius:3px!important}\nbody #design.svc-section,body section.dept-index{box-sizing:border-box;width:min(100%,1380px);margin-inline:auto;padding:clamp(24px,4vw,58px)}\nbody #design .svc-plan{border-radius:4px;box-shadow:none;border:1px solid #cfc7b9;background:#faf7f0}\nbody #design .svc-plan.featured{background:#ebe5d8;border-color:#9b907b}\n@media(max-width:760px){body section.studio-hero[aria-labelledby]{grid-template-columns:minmax(0,1fr)!important}.studio-hero .studio-copy{padding:24px 20px!important}body section.studio-hero .studio-view:not(.comparing) .studio-photo.reference-scene{min-height:0;height:auto!important;aspect-ratio:1.85!important}.studio-hero .studio-actions{display:flex;flex-wrap:wrap}.studio-hero .studio-actions>*{min-height:44px}}\n'
def patch(html):
    if 'id="styvoa-design-edition"' in html:return html
    def once(old,new):
        nonlocal html
        if html.count(old)!=1:raise ValueError('Homepage structure changed: '+old[:50])
        html=html.replace(old,new,1)
    once('Interior design for your room or whole home</h1>','Your room, thoughtfully designed.</h1>')
    once('Send a photo of your space. We plan the layout around your style and budget, then give you 360° design views and a shopping list.','Send us a room photo. Get a layout for one room or your whole home, a 360° view and a shopping list tailored to your budget.')
    once('<p>Click the room photo to see the original photo and interactive preview side by side.</p>','')
    once('Explore 3D Room · 360°','Tour the room in 360°')
    dept=re.search(r'<section id="sty-departments".*?</section>',html,re.S)
    design=re.search(r'<section class="svc-section" id="design">.*?</section>',html,re.S)
    if not dept or not design:raise ValueError('Design or departments section missing')
    if dept.end()<=design.start():
        html=html[:dept.start()]+html[dept.end():design.end()]+dept[0]+html[design.end():]
    once('</head>','<style id="styvoa-design-edition">'+STYLE+'</style></head>')
    return html

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    original=get(SITE+'/index.html?v='+old.split('/')[-1]).decode()
    updated=patch(original)
    if updated==original:
        print("Premium homepage already live")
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
        {"message":"Refresh Styvoa homepage presentation"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA DESIGN EDITION LIVE")

if __name__=="__main__": publish()

