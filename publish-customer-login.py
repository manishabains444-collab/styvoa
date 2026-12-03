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






LOGIN="""<section id="login" hidden aria-labelledby="signin-title">
<p class="login-brand">Styvoa</p><h2 id="signin-title">Sign in to your account</h2>
<p class="login-intro">Track your orders and keep your delivery addresses in one place.</p>
<button type="button" id="google">Continue with Google</button>
<a class="guest-shop" href="/shop.html">Shop as a guest</a>
<details><summary>Already ordered as a guest?</summary><p>Open My Account in the browser you used to order. To keep access, link your guest account to a new Google account before signing out. Existing accounts cannot be merged automatically.</p></details>
</section>"""
STYLE="""<style id="sty-account-login">
main:has(#login:not([hidden])){max-width:32rem;padding:clamp(20px,5vw,60px) 16px;margin:auto}
main:has(#login:not([hidden]))>h1{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
#notice:empty{display:none}#login:not([hidden]){display:block;padding:clamp(22px,5vw,42px);background:#fffefa;border:1px solid #d8d2c4;border-radius:18px;box-shadow:0 10px 36px #203d3410}
#login .login-brand{font:24px Georgia,serif;color:#104e50;margin:0 0 20px}#login h2{font:500 clamp(26px,5vw,35px)/1.13 Georgia,serif;margin:0;color:#183a3c}#login .login-intro{color:#4e5b56;line-height:1.5;margin:12px 0 24px}
#google,#login .guest-shop{box-sizing:border-box;display:flex;align-items:center;justify-content:center;width:100%;min-height:46px;margin:8px 0;border-radius:8px;font:600 1rem system-ui;text-decoration:none}
#google{background:#163e40;color:white;border:1px solid #163e40;cursor:pointer}#google:disabled{opacity:.72;cursor:wait}
#login .guest-shop{background:white;color:#163e40;border:1px solid #bac7bf}
#login details{border-top:1px solid #ded8ce;margin-top:22px;padding-top:16px;color:#46534c;font-size:.92rem}#login summary{cursor:pointer}#login :focus-visible{outline:3px solid #9c452e;outline-offset:3px}
</style>"""
HANDLER="""$('google').onclick=async()=>{
 const button=$('google');if(button.disabled)return;
 button.disabled=true;button.setAttribute('aria-busy','true');button.textContent='Opening Google…';notice('');
 try{await signInWithPopup(auth,provider)}
 catch(e){const messages={'auth/popup-closed-by-user':'Sign-in cancelled. You can try again or shop as a guest.','auth/popup-blocked':'Allow pop-ups for Styvoa, then select Continue with Google again.','auth/network-request-failed':'Check your internet connection and try again.'};notice(messages[e.code]||'Google sign-in could not finish. Please try again.')}
 finally{button.disabled=false;button.removeAttribute('aria-busy');button.textContent='Continue with Google'}
};"""
def patch(html,js):
    if 'id="sty-account-login"' not in html:
        html,n=re.subn(r'<section id="login" hidden>.*?</section>',lambda _:LOGIN,html,flags=re.S)
        if n!=1:raise ValueError("Login section changed")
        html=html.replace('</head>',STYLE+'</head>',1)
        html=re.sub(r'(<a href="/help.html#raise-ticket">Raise a support ticket</a>)(?:\s*\1)+',r'\1',html)
    if HANDLER not in js:
        old="$('google').onclick=async()=>{try{await signInWithPopup(auth,provider)}catch(e){notice('Google sign-in failed: '+e.message)}};"
        if js.count(old)!=1:raise ValueError("Sign-in handler changed")
        js=js.replace(old,HANDLER).replace("notice('Sign in to view your account.')","notice('')")
    html=re.sub(r'(src="/account\.js)(?:\?[^"]*)?"',r'\1?v=customer-login-2"',html)
    return html,js
def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current();paths=file_map(old);tag="?release="+old.split("/")[-1]
    h,j=patch(get(SITE+"/account.html"+tag).decode(),get(SITE+"/account.js"+tag).decode())
    subprocess.run(['node','--input-type=module','--check'],input=j.encode(),check=True)
    changes={"/account.html":h.encode(),"/account.js":j.encode()}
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
        {"message":"Improve customer Google sign-in and guest shopping entry"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("CUSTOMER LOGIN LIVE")

if __name__=="__main__": publish()
