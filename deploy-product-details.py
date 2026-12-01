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


def publish():
    old=current()
    paths=file_map(old)
    changes={}
    for path in ('/admin.html','/product.html'):
        original=get(SITE+path+'?audit='+old.split('/')[-1]).decode()
        page=original
        if path=='/admin.html':
            anchor="function bulkInventory(p,rows){\n const active=rows.filter(r=>r.archived!==true),selected=new Set();\n"
            if "Verify product details (" not in page:
                if page.count(anchor)!=1: raise RuntimeError('Inventory layout changed. No release published.')
                page=page.replace(anchor,anchor+" const needsReview = active.map(product => {\n   const missing = [];\n   const specs = String(product.specifications || '').trim();\n   if (!String(product.description || '').trim()) missing.push('description');\n   if (!specs) missing.push('specifications');\n   if (!String(product.material || '').trim() && !/material\\s*:\\s*[^\\s]/i.test(specs)) missing.push('material');\n   if (!String(product.dimensions || product.size || '').trim() && !/(?:dimensions|size|width|height|length)\\s*:\\s*\\S/i.test(specs)) missing.push('dimensions or size');\n   if (/(?:…|\\.\\.\\.)\\s*(?:$|\\n)/.test(specs)) missing.push('truncated specification');\n   return {product, missing};\n }).filter(item => item.missing.length);\n if (needsReview.length) {\n   const reviews = E('details');\n   reviews.append(E('summary','Verify product details (' + needsReview.length + ')'));\n   const list = E('ul');\n   for (const {product, missing} of needsReview) {\n     list.append(E('li',product.name + ' — verify ' + missing.join(', ')));\n   }\n   reviews.append(list);\n   p.append(reviews);\n }\n\n",1)
            for js in re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>',page,re.S):
                subprocess.run(['node','--input-type=module','--check'],input=js.encode(),check=True)
        elif 'id="styvoa-full-specs"' not in page:
            if page.count('</head>')!=1: raise RuntimeError('Product layout changed. No release published.')
            css='<style id="styvoa-full-specs">#app .detail .spec{display:block;white-space:pre-wrap;overflow-wrap:anywhere;overflow:visible;text-overflow:clip;max-height:none;height:auto;-webkit-line-clamp:unset;line-clamp:unset}</style>'
            page=page.replace('</head>',css+'</head>')
        if page!=original: changes[path]=page.encode()
    # Read only public-facing product fields; compare with the same private owner document.
    root='https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents'
    pid='0m8l9x0aWUoEFHyyJxZI'
    def product(collection):
        mask=urlencode([('mask.fieldPaths',x) for x in ('name','specifications')])
        req=Request(root+'/'+collection+'/'+pid+'?'+mask,headers={'Authorization':'Bearer '+token})
        with urlopen(req,timeout=60) as response: return json.load(response)
    source=product('products')
    listing=product('public_products')
    def value(doc,key): return doc.get('fields',{}).get(key,{}).get('stringValue','')
    specs=value(source,'specifications')
    material=re.search(r'^\s*material\s*:\s*(.+)$',specs,re.I|re.M)
    if not material or len(material[1].strip())<8 or re.search(r'…|\.\.\.',material[1]):
        print('LACK: owner material needs verification; record left intact.',flush=True)
    elif value(source,'name')!=value(listing,'name'):
        raise RuntimeError('LACK product names differ; owner review required.')
    else:
        if value(listing,'specifications')!=specs:
            writes=[{'verify':source['name'],'currentDocument':{'updateTime':source['updateTime']}},
                {'update':{'name':listing['name'],'fields':{'specifications':{'stringValue':specs}}},
                 'updateMask':{'fieldPaths':['specifications']},'currentDocument':{'updateTime':listing['updateTime']}}]
            req=Request(root+':commit',data=json.dumps({'writes':writes}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            with urlopen(req,timeout=60) as response: response.read()
            if value(product('public_products'),'specifications')!=specs: raise RuntimeError('Specification sync not verified.')
        print('LACK admin and public material match:',material[1].strip(),flush=True)
    if not changes:
        print('PRODUCT DETAIL DISPLAY ALREADY LIVE'); return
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
        {"message":"Show full product specs and owner verification list"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print('PRODUCT DETAIL DISPLAY LIVE')

if __name__=='__main__': publish()
