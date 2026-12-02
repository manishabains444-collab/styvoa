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






import base64

PHOTO = "/images/styvoa-living-room.webp"
ICON = "/styvoa-icon.svg"
MARK = b'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96"><rect width="96" height="96" rx="21" fill="#233f36"/><path d="M64 30c-4-6-11-9-18-8-10 0-17 6-17 14 0 17 38 11 38 30 0 9-9 15-20 15-9 0-17-4-22-11" fill="none" stroke="#faf5e8" stroke-width="7" stroke-linecap="round"/></svg>'

def patch(home):
    picture=re.search(r'(<div class="studio-photo reference-scene"[^>]*>\s*<img\b[^>]*?\bsrc=")(data:image/webp;base64,([^"]+))(")',home)
    if not picture: raise ValueError("Expected the existing hero room photo")
    data=base64.b64decode(picture[3],validate=True)
    if data[:4]!=b"RIFF" or data[8:12]!=b"WEBP": raise ValueError("Unexpected hero image format")
    home=home[:picture.start(2)]+PHOTO+home[picture.end(2):]
    tags=f'<link rel="icon" type="image/svg+xml" sizes="any" href="{ICON}"><meta property="og:image" content="{SITE+PHOTO}"><meta property="og:image:alt" content="Styvoa living room design with an olive sofa and warm wood finishes"><meta name="robots" content="max-image-preview:large">'
    if re.search(r'<meta[^>]+(?:name="robots"|property="og:image")',home,re.I):
        raise ValueError("Homepage preview settings changed; review before replacing")
    return home.replace('</head>',tags+'</head>',1),data

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    home=get(SITE+"/index.html?release="+old.split("/")[-1]).decode()
    if f'property="og:image" content="{SITE+PHOTO}"' in home and PHOTO in paths and ICON in paths:
        print("SEARCH PHOTO ALREADY LIVE");return
    revised,data=patch(home)
    changes={"/index.html":revised.encode(),PHOTO:data,ICON:MARK}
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
        {"message":"Publish crawlable room photograph and Styvoa search icon"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA SEARCH PHOTO LIVE")

if __name__=="__main__": publish()
