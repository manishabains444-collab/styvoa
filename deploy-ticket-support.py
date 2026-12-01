"""Publish ticket-first customer support on the existing Styvoa Firebase site."""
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
token = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True).strip()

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

def update_link(match):
    anchor = match.group()
    href = re.search(r"""\bhref\s*=\s*(["'])(.*?)\1""", anchor, re.I | re.S)
    if not href:
        return anchor
    link = href[2].strip().lower()
    if link.startswith(("mailto:", "tel:", "https://wa.me/", "https://api.whatsapp.com/")):
        return '<a href="' + TICKET + '">Raise a support ticket</a>'
    return anchor

def ticket_html(html):
    html = re.sub(r"<a\b[^>]*>.*?</a\s*>", update_link, html, flags=re.I | re.S)
    html = re.sub(r"<(?:span|p|div)\b[^>]*\bdata-business-(?:email|address)\b[^>]*>\s*[^<>]*\s*</(?:span|p|div)>",
                  '<a href="' + TICKET + '">Raise a support ticket</a>', html, flags=re.I)
    return html

def publish():
    old = current()
    paths = file_map(old)
    changes = {}
    for path in paths:
        if not path.endswith(".html") or "admin" in path.lower():
            continue
        html = get(SITE + quote(path) + "?support-release=" + old.split("/")[-1]).decode()
        updated = ticket_html(html)
        if path == "/help.html":
            updated = re.sub(r'<section>\s*<h2>Contact us</h2>\s*<div id="contact">.*?</div>\s*</section>',
                             '<a href="#raise-ticket">Raise a support ticket</a>', updated, flags=re.I | re.S)
            updated = updated.replace("<section><h2>Send a support request</h2>", '<section id="raise-ticket"><h2>Raise a support ticket</h2>')
            if 'id="raise-ticket"' not in updated:
                raise RuntimeError("Help page layout changed. No release published.")
        if updated != html:
            changes[path] = updated.encode()
    # Use the reviewed ticket module when the live HTML exposes its form contract.
    help_js = get("https://raw.githubusercontent.com/manishabains444-collab/styvoa/2bfd4a0c7c7941278700599a3295af59cb35cdbd/help.js")
    blob = b"blob " + str(len(help_js)).encode() + b"\0" + help_js
    if hashlib.sha1(blob).hexdigest() != "bb3feeefa58b58dcbc7162f08f4e0343409a906e":
        raise RuntimeError("Ticket module checksum mismatch.")
    help_html = changes.get("/help.html") or get(SITE + "/help.html")
    from html.parser import HTMLParser
    class FormIds(HTMLParser):
        def handle_starttag(self, tag, attrs):
            ids.add(dict(attrs).get("id"))
    ids = set()
    FormIds().feed(help_html.decode())
    required = set(re.findall(rb"\$\('([^']+)'\)", help_js))
    missing = sorted(key.decode() for key in required if key.decode() not in ids)
    if missing:
        raise RuntimeError("Help form fields missing: " + ", ".join(missing))
    changes["/help.js"] = help_js
    changes["/launch-contact.js"] = b"""// Customer support is provided through private tickets.
const ticket='/help.html#raise-ticket';
for(const el of document.querySelectorAll('[data-business-email],[data-business-address]')){
  const a=document.createElement('a'); a.href=ticket; a.textContent='Raise a support ticket'; el.replaceWith(a);
}
for(const a of document.querySelectorAll('a[href]')){
  if (/^(mailto:|tel:|https:\\/\\/(wa\\.me|api\\.whatsapp\\.com)\\/)/i.test(a.href)){
    a.href=ticket; a.textContent='Raise a support ticket'; a.removeAttribute('target');
  }
}
"""
    for path in ("/launch-contact.js", "/help.js"):
        subprocess.run(["node", "--input-type=module", "--check"], input=changes[path], check=True)
    for path in changes:
        if path not in paths:
            raise RuntimeError("Unexpected path " + path)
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
        {"message":"Route public business contact links to private support tickets"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("TICKET SUPPORT LIVE — " + SITE + TICKET)

if __name__ == "__main__":
    publish()
