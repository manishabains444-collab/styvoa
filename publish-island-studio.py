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
STYLE='html.sty-island{--island-paper:#f8f5ef;--island-ink:#28352e;--island-green:#355747}\nhtml.sty-island body{background:var(--island-paper);color:var(--island-ink)}\nhtml.sty-island body section.studio-hero[aria-labelledby]{display:grid!important;grid-template-columns:minmax(0,1fr)!important;gap:0!important;width:min(100%,1500px)!important;margin:0 auto!important;background:var(--island-paper)!important;padding:0 clamp(16px,4vw,62px) 28px!important;box-sizing:border-box}\nhtml.sty-island .studio-hero .studio-copy{width:100%!important;max-width:none!important;padding:clamp(24px,3.6vw,60px) 0 24px!important;text-align:center}\nhtml.sty-island body #studio-heading{font:400 clamp(38px,5.3vw,82px)/1.04 Georgia,serif!important;letter-spacing:-.045em;color:var(--island-ink)!important;max-width:none!important;margin:12px auto!important}\nhtml.sty-island #studio-heading em{font-weight:400;color:#496451}\nhtml.sty-island .studio-copy>p{max-width:63ch!important;margin:10px auto;line-height:1.55}\nhtml.sty-island .studio-copy .studio-eyebrow{font:600 12px/1.5 system-ui;letter-spacing:.16em;color:#465749!important}\nhtml.sty-island .studio-copy .studio-rates{border:0!important;padding:0!important;color:#4b5149!important}\nhtml.sty-island .studio-actions{display:flex;justify-content:center;align-items:center;flex-wrap:wrap;gap:10px}\nhtml.sty-island .studio-actions>*{min-height:44px;display:inline-flex;align-items:center}\nhtml.sty-island body .studio-hero .studio-actions .studio-primary{background:var(--island-green)!important;border-radius:4px!important;color:white!important;padding:0 20px}\nhtml.sty-island body .studio-hero #tour-open{background:transparent!important;border:1px solid #758272!important;color:#304a39!important;border-radius:4px;padding:0 16px}\nhtml.sty-island .studio-copy small{display:block;margin-top:10px;color:#51594f}\nhtml.sty-island body .studio-hero .studio-view:not(.comparing){position:relative;display:block;box-shadow:none;border-radius:10px;overflow:hidden;width:100%!important;max-width:none!important}\nhtml.sty-island body section.studio-hero .studio-view:not(.comparing) .studio-photo.reference-scene{height:clamp(240px,34vw,475px)!important;min-height:0;aspect-ratio:auto!important;border-radius:0}\nhtml.sty-island .studio-view:not(.comparing) .studio-photo img{width:100%!important;height:100%!important;object-fit:cover;object-position:center 55%}\nhtml.sty-island .studio-view:not(.comparing) .studio-toggle{position:absolute;bottom:14px;right:14px;width:auto!important;padding:0 16px;min-height:44px;border:0;border-radius:4px;background:#faf8f1!important;color:#283c31!important}\nhtml.sty-island #design{background:#f6f4ec;text-align:center}\nhtml.sty-island #design .svc-lead{margin-inline:auto;max-width:65ch}\nhtml.sty-island #design .svc-plan{text-align:left;border-radius:7px;background:#fffdf8}\nhtml.sty-island #design .svc-plan.featured{background:#e7ede4;border-color:#99ab99}\nhtml.sty-island #shop-your-space{background:#f0f3eb;gap:clamp(22px,5vw,80px);padding:clamp(22px,5vw,72px);box-sizing:border-box}\nhtml.sty-island #shop-your-space #svc-room-image{width:100%;height:auto!important;aspect-ratio:1.36;object-fit:cover;border-radius:48% 48% 7px 7px}\nhtml.sty-island :is(#space-heading,#design>h2){font:400 clamp(32px,3.6vw,57px)/1.12 Georgia,serif;color:#2f4436;letter-spacing:-.035em}\n@media(max-width:620px){html.sty-island body #studio-heading{max-width:14ch!important}html.sty-island #shop-your-space{grid-template-columns:minmax(0,1fr)}html.sty-island body section.studio-hero .studio-view:not(.comparing) .studio-photo.reference-scene{height:clamp(210px,57vw,320px)!important}}\n'
def patch(html):
    if 'id="sty-island-edition"' in html:return html
    if 'id="studio-heading"' not in html or '</head>' not in html:raise ValueError('Homepage layout changed')
    def root(m):
        tag=m[0]
        if re.search(r' class=',tag):
            return re.sub(r'( class=["\'])',r'\1sty-island ',tag,count=1)
        return tag[:-1]+' class="sty-island">'
    html=re.sub(r'<html\b[^>]*>',root,html,count=1,flags=re.I)
    html=html.replace('Your room, thoughtfully designed.</h1>','Your room, <em>thoughtfully designed.</em></h1>')
    return html.replace('</head>','<style id="sty-island-edition">'+STYLE+'</style></head>',1)

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    original=get(SITE+'/index.html?v='+old.split('/')[-1]).decode()
    updated=patch(original)
    if updated==original:
        print("STYVOA ISLAND EDITION ALREADY LIVE")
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
        {"message":"Publish room-design homepage inspired by island hospitality"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA ISLAND EDITION LIVE")

if __name__=="__main__": publish()

