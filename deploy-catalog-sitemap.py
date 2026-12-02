"""Publish product-detail review and full specification display on the existing Styvoa Firebase site."""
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



from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from urllib.parse import urljoin, urlsplit, parse_qs

class Products(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag != "a" or "data-search" not in fields:
            return
        url = urlsplit(urljoin(SITE, fields.get("href", "")))
        ids = parse_qs(url.query).get("id", [])
        if url.netloc == "styvoa.web.app" and url.path == "/product.html" and len(ids) == 1:
            self.urls.add(SITE + "/product.html?" + urlencode({"id": ids[0]}))

def publish():
    old = current()
    paths = file_map(old)
    changes = {}
    def read(path):
        return get(SITE + path + "?release=" + old.split("/")[-1]).decode()
    shop = Products()
    shop.feed(read("/shop.html"))
    if len(shop.urls) < 100:
        raise RuntimeError("Expected at least 100 unique public product URLs; found " + str(len(shop.urls)))
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("", namespace)
    sitemap = ET.fromstring(read("/sitemap.xml"))
    if sitemap.tag != "{%s}urlset" % namespace:
        raise RuntimeError("Unexpected sitemap format")
    existing = {n.text for n in sitemap.findall(".//{%s}loc" % namespace)}
    policy = {SITE+p for p in paths if re.fullmatch(r"/(?:help|about|terms|privacy|shipping|delivery|refund|returns|cancellation|policy)[\w-]*\.html",p)}
    for url in sorted((shop.urls | policy | {SITE+"/", SITE+"/shop.html"}) - existing):
        ET.SubElement(ET.SubElement(sitemap,"{%s}url" % namespace),"{%s}loc" % namespace).text = url
    if not (shop.urls | policy | {SITE+"/", SITE+"/shop.html"}).issubset(existing):
        changes["/sitemap.xml"] = ET.tostring(sitemap,encoding="utf-8",xml_declaration=True)
    robots = read("/robots.txt")
    if not re.search(r"(?im)^Sitemap:\s*https://styvoa\.web\.app/sitemap\.xml\s*$",robots):
        changes["/robots.txt"] = (robots.rstrip()+"\nSitemap: "+SITE+"/sitemap.xml\n").encode()
    js = read("/storefront.js")
    revised = js.replace("Awaiting delivery quote","Enter your delivery PIN to see the total")
    revised = re.sub(r"if\(!values\.length\)\{if\(p\.category\)values\.push\('Category: '.*?values\.push\('Product variant: '\+p\.name\)\}", "", revised, count=1)
    revised = revised.replace("e('h2','Key Features'),featureList(p)", "...(String(p.key_features||'').trim() ? [e('h2','Key Features'),featureList(p)] : [])")
    if revised != js:
        subprocess.run(["node","--input-type=module","--check"],input=revised.encode(),check=True)
        changes["/storefront.js"] = revised.encode()
    admin = read("/admin.html")
    anchor = "const missing = [];"
    if "missing.push('key features')" not in admin and admin.count(anchor)==1:
        changes["/admin.html"] = admin.replace(anchor,anchor+"\n   if (!String(product.key_features || '').trim()) missing.push('key features');").encode()
    print("Sitemap checked against",len(shop.urls),"distinct product pages.",flush=True)
    if not changes:
        print("Release already current."); return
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
        {"message":"Publish complete product sitemap and product content review"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print('CATALOG SITEMAP UPDATE LIVE')

if __name__=='__main__': publish()
