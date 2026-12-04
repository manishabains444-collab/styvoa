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
STYLE='\nbody section.studio-hero[aria-labelledby]{background:#F5F0E6!important;color:#263B33}\nbody .studio-hero #studio-heading{color:#203B31!important}\nbody .studio-hero .studio-copy .studio-eyebrow,body #design .sty-kicker{color:#785835!important}\nbody .studio-hero .studio-copy .studio-rates{color:#513E2B;border-color:#CAB89C}\nbody section.studio-hero .studio-actions .studio-primary,body #design .svc-plan .sty-cta{background:#234637!important;color:#FFFCF5!important;border-color:#234637!important}\nbody section.studio-hero .studio-actions .studio-primary:hover,body #design .svc-plan .sty-cta:hover{background:#173528!important}\nbody section.studio-hero #tour-open{background:#FCF9F1!important;color:#284636!important;border-color:#9FAD9B!important}\nbody section.studio-hero .studio-view .studio-toggle{background:#293F34!important;color:#FFFCF5!important}\nbody #design .svc-plan.featured{background:#EDF0E6!important;border-color:#98A58F!important}\nbody #design .svc-plan.featured .svc-tag{background:#324C3C!important;color:#FFFCF5!important}\n'
def patch(html):
    if 'id="sty-sage-ivory"' in html:return html
    if 'class="studio-hero"' not in html or '</head>' not in html:raise ValueError('Homepage layout changed')
    return html.replace('</head>','<style id="sty-sage-ivory">'+STYLE+'</style></head>',1)

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    original=get(SITE+'/index.html?v='+old.split('/')[-1]).decode()
    updated=patch(original)
    if updated==original:
        print("SAGE AND IVORY ALREADY LIVE")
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
        {"message":"Refine homepage colours"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("SAGE AND IVORY LIVE")

if __name__=="__main__": publish()

