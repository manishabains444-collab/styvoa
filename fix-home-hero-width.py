"""Update the existing Styvoa homepage and shop presentation."""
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








CSS="<style id=\"sty-hero-width-v2\">\nbody section.studio-hero{box-sizing:border-box;width:min(100%,1360px)!important;max-width:1360px!important;margin-inline:auto!important;padding:clamp(20px,3vw,44px)!important;display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr)!important;gap:clamp(20px,3vw,44px)!important;align-items:center}\nbody .studio-hero>.studio-copy,body .studio-hero>.studio-view{width:100%!important;max-width:none!important;min-width:0;box-sizing:border-box}\nbody .studio-copy #studio-heading{max-width:20ch;font-size:clamp(32px,3.5vw,56px);line-height:1.08}\nbody .studio-hero>.studio-view:not(.comparing) .studio-photo.reference-scene{height:auto!important;aspect-ratio:16/10}\nbody header.sty-header .sty-brand{color:#fff!important}\n@media(max-width:760px){body section.studio-hero{grid-template-columns:minmax(0,1fr)!important;padding:20px 16px!important}body .studio-hero>.studio-view:not(.comparing) .studio-photo.reference-scene{aspect-ratio:16/9}}\n</style>"
def patch(page):
    if 'id="sty-hero-width-v2"' in page:return page
    if page.count('</head>')!=1 or 'class="studio-hero"' not in page:raise ValueError('Unexpected homepage structure')
    return page.replace('</head>',CSS+'</head>',1)
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old)
    page=get(SITE+'/index.html?release='+old.split('/')[-1]).decode()
    updated=patch(page)
    if updated==page:print('HOMEPAGE WIDTH FIX ALREADY LIVE');return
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
        {"message":"Fix homepage hero width at wide and mobile viewports"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("HOMEPAGE WIDTH FIX LIVE")

if __name__=="__main__": publish()

