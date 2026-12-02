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





CSS = "\n:root{--studio-ink:#183a3c;--studio-teal:#104e50;--studio-deep:#103a3c;--studio-clay:#a4432c;--studio-paper:#fbf7ef;--studio-line:#d7cebf;--studio-muted:#525d58}\nhtml body{background:var(--studio-paper);color:var(--studio-ink)}\nbody>header,.sty-header,.sty-bar{background:#fffdf8;color:var(--studio-ink)}\nbody a,.sty-brand,.sty-links a{color:var(--studio-teal)}\n.sty-top,.sty-subnav,.sty-footer{background:var(--studio-deep);color:#fff8ed}\n.sty-subnav a,.sty-footer a,.sty-footer p,.sty-footer strong,.sty-footnote{color:#fff8ed}\n.launch-contact,.launch-footer,.launch-policy,.styvoa-launch-help{background:#f0e8db;color:var(--studio-ink)}\n.launch-contact a,.launch-footer a,.styvoa-launch-help a{color:var(--studio-teal)}\n.studio-hero{background:linear-gradient(115deg,#f7ebda,#fffaf1 72%);color:var(--studio-ink)}\n.studio-eyebrow,.sty-kicker,.svc-price{color:var(--studio-clay)}\n.studio-copy small,.svc-lead,.svc-how p,.svc-faq p,.muted{color:var(--studio-muted)}\n.studio-actions .studio-primary,.sty-cta,.svc-plan .sty-cta,.sty-search button,main .action.primary,main button.primary{background:var(--studio-clay);border-color:var(--studio-clay);color:#fff}\n#tour-open,.studio-toggle{background:var(--studio-teal);color:white}\n.studio-actions .studio-primary:hover,.sty-cta:hover,main .action.primary:hover{background:#81331f;color:white}\n.svc-panel,.launch-preview,.studio-view{background:#f3ede1}\n.svc-plan,.svc-form,.card,.cart-item,.cart-summary,.purchase-panel{background:#fffdf8;border-color:var(--studio-line);color:var(--studio-ink)}\n.svc-plan.featured{background:#e4efea;border-color:#47817e;color:var(--studio-ink)}\n.svc-plan .svc-tag{background:#f2e4d3;color:#713a26}\n.svc-plan.featured .svc-tag{background:var(--studio-teal);color:white}\ninput:not([type=checkbox]):not([type=radio]),textarea,select{color:#203c3c;background-color:#fffefa;border-color:#9caaa2}\n:where(a,button,input,select,textarea):focus-visible{outline:3px solid #ad4d2d;outline-offset:3px}\n"
STYLE="/styles/styvoa-studio-colours-v1.css"
PAGES="index shop product cart checkout payment account help about terms privacy shipping refund design-payment".split()

def patch(home):
    link='<link rel="stylesheet" href="'+STYLE+'">'
    if link in home: return home
    if home.lower().count('</head>')!=1: raise ValueError("Page head changed")
    return re.sub('</head>', link+'</head>',home,count=1,flags=re.I)

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    changes={STYLE:CSS.encode()}
    for name in PAGES:
        path="/"+name+".html"
        if path not in paths: continue
        source=get(SITE+path+"?release="+old.split("/")[-1]).decode()
        page=patch(source)
        if source!=page: changes[path]=page.encode()
    if len(changes)==1 and STYLE in paths and get(SITE+STYLE)==changes[STYLE]:
        print("STUDIO COLOURS ALREADY LIVE");return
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
        {"message":"Refresh customer-facing studio palette"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STUDIO COLOURS LIVE")

if __name__=="__main__": publish()
