"""Apply mobile-only styling to the existing Styvoa customer pages."""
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








STYLE="<style id=\"sty-mobile-layout-v1\">@media screen and (max-width:760px){\nbody{min-width:0;-webkit-text-size-adjust:100%}\nbody header.sty-header .sty-bar{box-sizing:border-box;width:100%;max-width:none;display:grid;grid-template-columns:minmax(76px,auto) minmax(0,1fr);gap:6px 10px;padding:8px 12px}\nbody header.sty-header .sty-brand{font-size:25px;color:#fff!important}\nbody header.sty-header .sty-bar .sty-search{grid-column:1/-1;grid-row:2;display:flex;width:100%;margin:0;min-width:0}\nbody header.sty-header .sty-search input{min-width:0;font-size:16px}\nbody header.sty-header .sty-search button{min-height:44px}\nbody header.sty-header nav.sty-links{display:flex;justify-content:flex-end;align-items:center;flex-wrap:wrap;gap:0 8px;margin:0;min-width:0}\nbody header.sty-header nav.sty-links a{display:inline-flex;align-items:center;min-height:36px;font-size:13px}\nbody header.sty-header nav.sty-subnav{display:flex;flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto;gap:14px;padding:0 12px;scroll-padding:12px}\nbody header.sty-header nav.sty-subnav a{flex:none;display:inline-flex;align-items:center;min-height:44px}\nheader:not(.sty-header){flex-wrap:wrap;gap:6px 12px;padding:10px 14px}\nheader:not(.sty-header) nav{display:flex;flex-wrap:wrap;gap:4px 12px}\nbody section.studio-hero{width:100%!important;box-sizing:border-box;grid-template-columns:minmax(0,1fr)!important;gap:16px!important;padding:20px 14px!important}\n.studio-hero>.studio-copy,.studio-hero>.studio-view{min-width:0;width:100%;max-width:100%;box-sizing:border-box}\nbody .studio-copy #studio-heading{font-size:clamp(30px,7.5vw,44px);line-height:1.08}\n.studio-actions{display:flex;flex-wrap:wrap;gap:8px}\n.studio-actions :is(button,a),.studio-toggle{min-height:44px}\nbody .dept-shortcuts{display:flex;flex-wrap:nowrap;overflow-x:auto;padding-block:3px}\n.dept-shortcuts a{display:inline-flex;align-items:center;flex:none;min-height:44px}\nbody .dept-grid,#instant-catalog .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px}\n#instant-catalog .card,.dept-grid a,.cart-layout>*,.detail>*,.svc-fields>*{min-width:0}\n#instant-catalog .info{padding:9px}#instant-catalog .info h2{font-size:15px;line-height:1.35;overflow-wrap:anywhere}\n.dept-grid img,#instant-catalog .card img{max-width:100%;object-fit:contain}\nhtml body :is(.svc-plans,.svc-how,.svc-fields,.svc-visual,.cart-layout,.delivery-grid,.detail){display:grid;grid-template-columns:minmax(0,1fr)!important;gap:14px}\n#app{box-sizing:border-box;width:100%;padding:18px 12px 32px}\n#app .cart-summary{position:static;box-sizing:border-box;min-width:0;max-width:100%}\n#app .delivery-form{padding:14px;margin:10px 0}\n#app .delivery-field input,#app input[type=search],.svc-form :is(input,textarea,select){font-size:16px;min-height:44px;box-sizing:border-box;max-width:100%}\n#app :is(.action,.qty-button,select){min-height:44px}\n#app .cart-item{gap:10px;padding:12px}#app .cart-photo{width:74px;height:74px}\n#app .payment-options{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px}\n#app .payment-option{min-width:0;padding:10px;overflow-wrap:anywhere}\n#app .payment-detail{overflow-wrap:anywhere}#app .payment-detail img{max-width:100%;height:auto}\n#app .purchase-actions{display:flex;flex-wrap:wrap}\nfooter{overflow-wrap:anywhere}body dialog{box-sizing:border-box;max-width:calc(100vw - 16px);max-height:92vh;max-height:92dvh;overflow:auto}\n}\n@media screen and (max-width:360px){#app .payment-options{grid-template-columns:minmax(0,1fr)!important}body header.sty-header nav.sty-links{gap:0 6px}.dept-head{flex-wrap:wrap}}</style>"
PAGES=('index','shop','product','cart','checkout','payment','account','help','shipping','design-payment','about','privacy','refund','terms')
def patch(page):
    if 'id="sty-mobile-layout-v1"' in page:return page
    if page.count('</head>')!=1:raise ValueError('Unexpected page structure')
    if not re.search(r"""<meta\b[^>]*\bname\s*=\s*["']viewport["']""",page,re.I):
        page=page.replace('</head>','<meta name="viewport" content="width=device-width,initial-scale=1"></head>',1)
    return page.replace('</head>',STYLE+'</head>',1)

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    for name in PAGES:
        p='/'+name+'.html'
        if p not in paths:continue
        source=get(SITE+p+'?v='+old.split('/')[-1]).decode()
        updated=patch(source)
        if updated!=source:changes[p]=updated.encode()
    if not changes:print('MOBILE LAYOUT ALREADY LIVE');return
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
        {"message":"Publish responsive Styvoa customer pages"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("MOBILE LAYOUT LIVE")

if __name__=="__main__": publish()

