"""Apply the olive and ivory storefront to the current Firebase Hosting release."""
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
STYLE = r""":root {
  --forest: #283c2e;
  --olive: #43583a;
  --paper: #faf9f5;
  --ink: #263027;
  --quiet: #53604f;
  --rule: #d8dccf;
  --sage: #e7ebdc;
}
html body {background:var(--paper);color:var(--ink);font-family:system-ui,sans-serif}
html body #sty-market-header, html body #sty-market-header :is(.market-top,.market-nav) {background:var(--forest)!important;color:white}
#sty-market-header .market-top {gap:clamp(8px,1.5vw,24px);padding-block:12px}
#sty-market-header .market-brand {font:600 clamp(28px,3vw,42px)/1 Georgia,serif;letter-spacing:-.06em}
#sty-market-header .market-top form {background:white;border-radius:6px;overflow:hidden}
#sty-market-header .market-top form button {background:var(--sage)!important;color:var(--forest)!important;font-weight:700}
#sty-market-header .market-nav {border-top:1px solid #ffffff36}
#sty-market-header .profile-strip {background:var(--sage);color:var(--ink)}
html body :is(.pocket-depts,.dept-shortcuts) {display:none!important}
html body #sty-market-header .market-nav:not(.expanded)>a[href="/shop.html"] {display:inline-flex!important;align-items:center}
html.sty-wood body section.studio-hero[aria-labelledby] {
  width:min(calc(100% - 32px),1420px)!important;
  border-radius:12px; margin:16px auto!important; background:var(--forest)!important;
}
html.sty-wood body .studio-hero::before {
  background:linear-gradient(90deg,#24392c 4%,#24392cf5 31%,#24392c96 55%,transparent 85%),
             url('/images/styvoa-living-room.webp') center 52% / cover;
}
html.sty-wood body .studio-hero #studio-heading {font:500 clamp(46px,5.1vw,80px)/1.02 Georgia,serif!important;letter-spacing:-.055em}
html.sty-wood body #studio-heading em {margin:0;color:#dbe5c6}
html.sty-wood body .studio-hero .studio-copy {padding:clamp(28px,4.5vw,70px)!important}
html.sty-wood body .studio-hero .studio-actions :is(.studio-primary,.studio-shop) {min-height:46px;border-radius:6px!important;text-decoration:none;padding:0 18px}
html.sty-wood body .studio-hero .studio-actions .studio-primary {color:var(--forest)!important;background:var(--paper)!important}
html.sty-wood body .studio-hero .studio-actions .studio-shop {color:white!important;background:var(--forest)!important;border:1px solid #d9e1cd}
html.sty-wood body .studio-hero #tour-open {background:transparent!important;border:0!important;text-decoration:underline;text-underline-offset:4px}
html body :is(#design,#design-home-v1,.dept-index) {background:var(--paper)!important}
html body :is(#app,main:has(#account)) {width:min(calc(100% - 32px),1200px);margin-inline:auto;padding-block:clamp(18px,3vw,40px)}
html body main h1 {font:500 clamp(30px,4vw,54px)/1.07 Georgia,serif;letter-spacing:-.04em;color:var(--forest)}
html body :is(#app,#design-home-v1) .card {display:block;min-width:0;text-decoration:none;color:var(--ink);background:white;border:1px solid var(--rule);border-radius:10px;overflow:hidden}
html body :is(#app,#design-home-v1) .card img {background:#f2f2ec;object-fit:contain}
html body :is(#app,#design-home-v1) .card .info {padding:clamp(10px,1.4vw,19px)}
html body :is(#app,#design-home-v1) .card h2 {font:600 1rem/1.4 system-ui,sans-serif;color:var(--ink);margin:0 0 .4rem}
html body :is(#app,#design-home-v1) .price {color:var(--forest);font-weight:700;font-variant-numeric:tabular-nums}
html body :is(#app,#design-home-v1) .card .sty-stock {margin:.25rem 1rem 1rem;font-size:.875rem;color:var(--quiet)}
html body main :is(.cart-summary,.delivery-form,.payment-option,.payment-detail,#account>section,#login) {background:white;color:var(--ink);border:1px solid var(--rule);border-radius:12px;padding:clamp(16px,2vw,32px)}
html body main :is(input:not([type=checkbox]):not([type=radio]),select,textarea) {font-size:1rem;color:var(--ink);border:1px solid #84917c;border-radius:6px;max-width:100%;min-height:44px}
html body main :is(button.primary,.action.primary,#google,button[type=submit]),html body .svc-section .sty-cta {background:var(--forest)!important;color:white!important;border-radius:6px;min-height:44px}
html body main button:disabled {opacity:.55;cursor:not-allowed}
html body main #notice.status {border-inline-start:3px solid var(--olive);padding:.85rem 1rem}
html body main :is(.muted,.sty-muted) {color:var(--quiet)}
html body footer:is(.sty-footer,.launch-footer) {background:var(--forest)!important;color:white!important}
html body footer:is(.sty-footer,.launch-footer) a {color:white!important;text-underline-offset:3px}
html body :is(a,button,input,select,textarea):focus-visible {outline:3px solid #8e7329!important;outline-offset:3px}
@media (hover:hover) {
  html body :is(#app,#design-home-v1) .card:hover {border-color:#819075;box-shadow:0 6px 20px #283c2e12}
}
@media (max-width:760px) {
  #sty-market-header .market-top {padding:8px 12px;gap:4px 8px}
  html.sty-wood body section.studio-hero[aria-labelledby] {width:calc(100% - 16px)!important;padding-top:clamp(138px,39vw,240px)!important;margin:8px auto!important}
  html.sty-wood body .studio-hero::before {background:linear-gradient(0deg,#283c2e 0%,#283c2e 52%,#283c2e38 77%,transparent 100%),url('/images/styvoa-living-room.webp') center top / 100% auto no-repeat}
  html.sty-wood body .studio-hero .studio-copy {padding:18px 20px 25px!important}
  html.sty-wood body .studio-hero #studio-heading {font-size:clamp(40px,10.5vw,58px)!important}
  html body #app .grid {gap:10px!important}
  html body :is(#app,#design-home-v1) .card h2 {font-size:.9375rem}
}
"""

PAGES = ('index','shop','product','cart','checkout','payment','account')
MARK = 'id="sty-retail-edition"'

def patch(html, page):
    if MARK in html:
        return html
    if html.count('</head>') != 1 or 'id="sty-market-header"' not in html:
        raise ValueError('Unexpected customer page: ' + page)
    if page == 'index':
        start = html.index('<div class="studio-actions">')
        end = html.index('</div>',start)
        actions = html[start:end]
        shop = '<a href="/shop.html">Shop collection</a>'
        if actions.count(shop) != 1:
            raise ValueError('Homepage shop action changed')
        actions = actions.replace(shop,'').replace('<button', '<a class="studio-shop" href="/shop.html">Shop home décor</a><button',1)
        html = html[:start] + actions.replace('Design my home ↗','Design my home') + html[end:]
        html = html.replace('<span>YOUR ROOM,</span> <em>beautifully</em> <span>DESIGNED.</span>', '<span>Your room,</span> <em>beautifully designed.</em>', 1)
    return html.replace('</head>', '<style ' + MARK + '>' + STYLE + '</style></head>', 1)
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current()
    paths=file_map(old)
    changes = {}
    for page in PAGES:
        path = '/' + page + '.html'
        if path not in paths:
            raise ValueError('Page missing from release: ' + path)
        original = get(SITE + path + '?version=' + old.split('/')[-1]).decode()
        updated = patch(original, page)
        if updated != original:
            changes[path] = updated.encode()
    if not changes:
        print('All seven pages already use the retail edition.')
        return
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
        {"message":"Olive and ivory customer storefront"})
    print('Firebase released version', version)
    pending = set(changes)
    for attempt in range(6):
        for path in list(pending):
            try:
                if MARK.encode() in get(SITE + path + '?verify=' + str(time.time_ns())):
                    pending.remove(path)
            except OSError:
                pass
        if not pending:
            print('All changed pages verified.')
            return
        time.sleep(2)
    print('Released. Public verification pending for', ', '.join(sorted(pending)))

if __name__ == '__main__':
    publish()
