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
STYLE=':root{--studio-ink:#203730;--studio-paper:#faf8f2;--studio-line:#d6d2c6}\nbody{background-color:var(--studio-paper)}\nbody .studio-hero{box-sizing:border-box;display:grid!important;grid-template-columns:minmax(0,.92fr) minmax(0,1.15fr)!important;align-items:center;width:min(100%,1440px)!important;max-width:1440px!important;margin:0 auto!important;padding:clamp(24px,4vw,70px)!important;gap:clamp(20px,4vw,68px)!important;background:#f4f0e6!important;color:var(--studio-ink);border-bottom:1px solid var(--studio-line)}\n.studio-hero .studio-copy,.studio-hero .studio-view{width:100%!important;max-width:none!important;min-width:0}\nbody #studio-heading{font:500 clamp(38px,4.6vw,76px)/1.04 Georgia,serif!important;letter-spacing:-.04em;max-width:17ch;margin:.35em 0;color:var(--studio-ink)}\n.studio-hero .studio-copy p{max-width:55ch;font-size:clamp(16px,1.15vw,19px);line-height:1.55}\n.studio-hero .studio-copy .studio-eyebrow{font:650 12px/1.5 system-ui;letter-spacing:.16em}\n.studio-hero .studio-photo{overflow:hidden;border-radius:16px}\n.studio-hero .studio-photo img{display:block;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover}\n.studio-hero .studio-actions{display:flex;flex-wrap:wrap;align-items:center;gap:10px}\n.studio-actions>a,.studio-actions>button{display:inline-flex;align-items:center;justify-content:center;min-height:44px}\n.studio-hero .studio-actions .studio-primary{background:#223e34!important;color:white!important;border-radius:7px;padding-inline:18px}\n.dept-index .dept-head h2,.svc-section>h2,#space-heading{font:500 clamp(28px,3vw,44px)/1.12 Georgia,serif;letter-spacing:-.025em;color:var(--studio-ink)}\n.dept-grid>a,.svc-plans>.svc-plan{background:#fffefa;border:1px solid var(--studio-line);border-radius:12px}\n.svc-section.svc-faq details{border-block-end:1px solid var(--studio-line);padding-block:12px}\n@media(max-width:760px){body .studio-hero{grid-template-columns:minmax(0,1fr)!important;padding:24px 16px!important;gap:20px!important}.studio-hero .studio-photo img{aspect-ratio:16/10}.studio-hero .studio-copy small{display:block;margin-top:12px}.studio-hero .studio-actions{gap:8px}.dept-index .dept-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.dept-grid>a{min-width:0;overflow-wrap:anywhere}}\nhtml:root{--studio-ink:#292421;--studio-teal:#503445;--studio-deep:#31222c;--studio-clay:#81482f;--studio-paper:#faf7f2;--studio-line:#dcd2c6;--studio-muted:#625b55}\nhtml body{background:#faf7f2;color:#292421}\nbody #sty-market-header,body #sty-market-header .market-top{background:#31222c;color:#fffaf2}\n#sty-market-header .market-top>.market-brand{color:#fff5df;font-family:Georgia,serif;letter-spacing:-.035em}\n#sty-market-header .market-top>.delivery-link,#sty-market-header .market-top>a,#sty-market-header .account-trigger{color:#fffaf2}\n#sty-market-header .market-top form button{background:#e5bd8d;color:#31222c}\nbody #sty-market-header .market-nav{background:#483440;border-bottom:1px solid #b89775}\n#sty-market-header .market-nav :is(a,button){color:#fff8ee}\n#sty-market-header .account-panel{background:#fffdf9;color:#30262c}\n#sty-market-header .account-panel a{color:#503445}\n#sty-market-header .profile-strip{background:#f4ebe2;color:#412e38}\nbody .studio-hero{background:linear-gradient(115deg,#f0e6db,#fbf7f0 75%)!important;color:#322831}\nbody #studio-heading{color:#352932}\nbody .studio-copy .studio-eyebrow,body .sty-kicker{color:#794730}\nbody .studio-hero .studio-actions .studio-primary,body .svc-plan .sty-cta,body .space-actions .sty-cta{background:#503445!important;color:#fffaf4!important;border-color:#503445}\nbody .studio-hero #tour-open,body .studio-toggle{background:#fdf9f3;color:#49323e;border:1px solid #a48c91}\nbody .studio-hero .studio-view{background:#f6efe7;border-radius:16px}\nbody .svc-plan,body .dept-grid>a,body #instant-catalog .card,body .purchase-panel,body .cart-summary{background:#fffdf9;border:1px solid #dfd5c9;border-radius:12px}\nbody .svc-plan.featured{background:#f2e9ec;border-color:#b39aa5}\nbody .svc-plan.featured .svc-tag{background:#503445;color:white}\nbody .sty-footer{background:#31222c;color:#fff8ee}\nbody .launch-footer{background:#efe6dc;color:#382c31}\nbody :is(button,a,input,textarea,select):focus-visible{outline:3px solid #9b5b32;outline-offset:3px}\n@media(hover:hover){.dept-grid>a:hover,#instant-catalog .card:hover{border-color:#a18d80;box-shadow:0 4px 16px #39263312}}\n'
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    asset='/styles/styvoa-atelier-'+hashlib.sha256(STYLE.encode()).hexdigest()[:12]+'.css'
    changes={}
    if asset not in paths:changes[asset]=STYLE.encode()
    from concurrent.futures import ThreadPoolExecutor
    def update_page(path):
        src=get(SITE+path+'?v='+old.split('/')[-1]).decode()
        if '/styles/styvoa-studio-colours-v1.css' not in src or asset in src:return
        if '</head>' not in src:raise RuntimeError('Unexpected HTML '+path)
        return path,src.replace('</head>','<link rel="stylesheet" href="'+asset+'"></head>',1).encode()
    pages=[p for p in paths if p.count('/')==1 and p.endswith('.html') and p not in ('/admin.html','/404.html') and not p.startswith('/google')]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(update_page,pages):
            if result:changes[result[0]]=result[1]
    if not changes:print('STYVOA PREMIUM COLOURS ALREADY LIVE');return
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
        {"message":"Update Styvoa storefront colours and typography"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA PREMIUM COLOURS LIVE")

if __name__=="__main__": publish()

