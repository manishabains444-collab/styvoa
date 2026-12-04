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
STYLE='html.sty-wood body{background:white;color:#18291f}\nhtml.sty-wood body #sty-market-header,html.sty-wood #sty-market-header :is(.market-top,.market-nav){background:#233c24;color:white}\nhtml.sty-wood body section.studio-hero[aria-labelledby]{position:relative;isolation:isolate;display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,.8fr)!important;align-items:center!important;gap:0!important;box-sizing:border-box;width:min(calc(100% - 32px),1420px)!important;max-width:1420px!important;margin:12px auto 0!important;padding:0!important;border-radius:0 0 25px 25px;overflow:hidden;color:white;background:#263f23!important}\nhtml.sty-wood .studio-hero:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,#20371ff7 0%,#273d25eb 32%,#273d258c 55%,#253a2333 85%),url(\'/images/styvoa-living-room.webp\') 68% 52%/cover}\nhtml.sty-wood body .studio-hero .studio-copy{box-sizing:border-box;text-align:left;padding:clamp(22px,4.2vw,62px)!important;width:100%!important;color:white}\nhtml.sty-wood body #studio-heading{font:750 clamp(44px,6.3vw,94px)/.92 system-ui,sans-serif!important;letter-spacing:-.065em;color:white!important;margin:18px 0 24px!important;max-width:100%!important}\nhtml.sty-wood #studio-heading span,html.sty-wood #studio-heading em{display:block}\nhtml.sty-wood #studio-heading em{font:italic 400 .91em/.92 Georgia,serif;letter-spacing:-.055em;margin-left:.45em;color:#def2ac}\nhtml.sty-wood .studio-hero .studio-copy p,html.sty-wood .studio-hero .studio-copy small{color:white!important;margin-left:0!important;max-width:48ch}\nhtml.sty-wood .studio-hero .studio-actions{justify-content:flex-start}\nhtml.sty-wood body .studio-hero .studio-actions .studio-primary{background:#d9edae!important;color:#1e321f!important}\nhtml.sty-wood body .studio-hero #tour-open{background:#233b24!important;color:white!important;border:1px solid #d1dfbb!important}\nhtml.sty-wood .studio-hero .studio-actions>a:not(.studio-primary){color:white!important}\nhtml.sty-wood body .studio-hero .studio-view:not(.comparing){position:static;display:contents}\nhtml.sty-wood body .studio-view:not(.comparing) .studio-photo.reference-scene{position:absolute;right:0;top:0;width:40%;height:100%!important;min-height:0;background:transparent!important;box-shadow:none}\nhtml.sty-wood .studio-view:not(.comparing) .reference-scene img{opacity:0}\nhtml.sty-wood body .studio-view:not(.comparing) .studio-toggle{position:absolute;bottom:20px;right:20px;width:auto!important;background:white!important;color:#223922!important;padding:0 16px;min-height:44px;border-radius:6px}\nhtml.sty-wood .studio-view.comparing{grid-column:1/-1;width:100%;box-sizing:border-box;background:white;color:#263723}\nhtml.sty-wood body #design,html.sty-wood body #design-home-v1{background:#fff;text-align:left}\nhtml.sty-wood body #design .svc-lead{margin-inline:0}\nhtml.sty-wood body :is(#design,#design-home-v1)>h2{font:730 clamp(30px,3.7vw,54px)/1.04 system-ui,sans-serif;letter-spacing:-.05em;color:#203625}\nhtml.sty-wood :is(#design,#design-home-v1)>h2 em{font-family:Georgia,serif;font-weight:400;color:#556f38}\nhtml.sty-wood body #design .svc-plan.featured{background:#e9f0df;border-color:#9bb080}\nhtml.sty-wood #design-home-v1 .card{background:#fff;border:1px solid #e4e8df;border-radius:9px;overflow:hidden}\n@media(max-width:760px){html.sty-wood body section.studio-hero[aria-labelledby]{grid-template-columns:minmax(0,1fr)!important;width:calc(100% - 16px)!important;padding-top:128px!important}.studio-hero:before{background-position:center}html.sty-wood .studio-hero:before{background:linear-gradient(0deg,#21371ffb 30%,#21371fdc 63%,#21371f26 100%),url(\'/images/styvoa-living-room.webp\') center top/auto 64% no-repeat}html.sty-wood body .studio-hero .studio-copy{padding:18px 20px 24px!important}html.sty-wood body .studio-view:not(.comparing) .studio-photo.reference-scene{width:100%;height:125px!important}html.sty-wood body .studio-view:not(.comparing) .studio-toggle{top:12px;right:12px;bottom:auto}html.sty-wood body #studio-heading{font-size:clamp(40px,12vw,64px)!important}}\n'
def patch(html):
    if 'id="sty-wood-edition"' in html:return html
    if 'class="sty-island' not in html or html.count('id="studio-heading"')!=1:raise ValueError('Homepage structure changed')
    html=html.replace('class="sty-island','class="sty-wood sty-island',1)
    html=re.sub(r'(<h1 id="studio-heading">).*?</h1>',lambda m:m[1]+'<span>YOUR ROOM,</span> <em>beautifully</em> <span>DESIGNED.</span></h1>',html,count=1,flags=re.S)
    html=html.replace('From your room photo to a home you love.</h2>','Design for the way <em>you live.</em></h2>')
    html=html.replace('Shop the living room design</h2>','Shop the <em>living room.</em></h2>')
    return html.replace('</head>','<style id="sty-wood-edition">'+STYLE+'</style></head>',1)

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    original=get(SITE+'/index.html?v='+old.split('/')[-1]).decode()
    updated=patch(original)
    if updated==original:
        print("WOOD DESIGN ALREADY LIVE")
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
        {"message":"Olive furniture studio homepage"})
    for attempt in range(6):
        try:
            if b'id="sty-wood-edition"' in get(SITE+'/?verify='+str(time.time_ns())):
                print('STYVOA WOOD DESIGN LIVE');return
        except OSError:pass
        time.sleep(2)
    print('Published. Homepage verification pending.')

if __name__=="__main__": publish()
