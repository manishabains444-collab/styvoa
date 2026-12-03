#!/usr/bin/env bash
set -euo pipefail
project=styvoa
region=asia-south1
service=styvoa-merchant
sa="styvoa-feed-reader@${project}.iam.gserviceaccount.com"
if [[ "$(gcloud billing projects describe "$project" --format='value(billingEnabled)')" != "True" ]]; then
  echo "Cloud billing must already be enabled for this deployment. No billing changes made."; exit 1
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
cat > main.py <<'PYTHON'
import base64
import math
import os
from functools import lru_cache
from threading import Lock
from time import monotonic
from urllib.parse import urlencode, urlparse
import xml.etree.ElementTree as ET

from flask import Flask, Response, abort, redirect
from google.cloud import firestore

app = Flask(__name__)
SITE = "https://styvoa.web.app"
BASE = os.environ.get("FEED_BASE", "").rstrip("/")
G = "http://base.google.com/ns/1.0"
ET.register_namespace("g", G)
lock = Lock()
cache_time, cached = -10000, None

@lru_cache(maxsize=1)
def catalog():
    return firestore.Client(project="styvoa").collection("public_products")

def render(rows):
    root = ET.Element("rss", version="2.0")
    channel = ET.SubElement(root, "channel")
    for key, val in (("title","Styvoa home products"),("link",SITE+"/shop.html"),("description","Published products available through Styvoa India.")):
        ET.SubElement(channel,key).text = val
    for pid,p in rows:
        price,qty = p.get("price"),p.get("stock_quantity")
        if not p.get("name") or type(price) not in (float,int) or not math.isfinite(price) or price<=0:
            app.logger.warning("Missing name or valid price: %s",pid)
            continue
        desc = p.get("description") or p.get("specifications") or p["name"]
        image_url = BASE + "/image?" + urlencode({"id":pid})
        values = {"id":pid,"title":p["name"][:150],"description":str(desc)[:5000],"link":SITE+"/product.html?"+urlencode({"id":pid}),"image_link":image_url,"price":f"{price:.2f} INR","availability":"in_stock" if p.get("available") is True and type(qty) is int and qty>0 else "out_of_stock"}
        for key in ("brand","gtin","mpn"):
            if p.get(key): values[key]=str(p[key])
        item=ET.SubElement(channel,"item")
        for key,val in values.items(): ET.SubElement(item,"{"+G+"}"+key).text=val
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)

@app.get("/products.xml")
def feed():
    global cache_time,cached
    with lock:
        if cached is None or monotonic()-cache_time>900:
            fields=["name","price","available","stock_quantity","description","specifications","brand","gtin","mpn"]
            cached=render((doc.id,doc.to_dict()) for doc in catalog().select(fields).stream(timeout=90))
            cache_time=monotonic()
        return Response(cached,mimetype="application/xml",headers={"Cache-Control":"public,max-age=900"})

@app.get("/image")
def picture():
    from flask import request
    pid=request.args.get("id","")
    if not pid or "/" in pid or len(pid)>150 or pid in (".",".."): abort(404)
    snap=catalog().document(pid).get(field_paths=["photos"])
    for photo in (snap.to_dict() or {}).get("photos",[]):
        if not isinstance(photo,str):continue
        if photo.startswith("https://") and urlparse(photo).netloc:return redirect(photo,302)
        if photo.startswith("/") and not photo.startswith("//"):return redirect(SITE+photo,302)
        header,sep,data=photo.partition(",")
        if sep and header in ("data:image/jpeg;base64","data:image/png;base64","data:image/webp;base64"):
            try: raw=base64.b64decode(data,validate=True)
            except ValueError:continue
            return Response(raw,mimetype=header[5:-7],headers={"Cache-Control":"public,max-age=3600"})
    abort(404)
PYTHON
cat > requirements.txt <<'REQ'
Flask>=3.1,<4
gunicorn>=23,<26
google-cloud-firestore>=2.20,<3
REQ
cat > Dockerfile <<'DOCKER'
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
CMD ["gunicorn","--bind","0.0.0.0:8080","--timeout","110","--threads","6","main:app"]
DOCKER
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com firestore.googleapis.com iam.googleapis.com --project="$project"
if ! gcloud iam service-accounts describe "$sa" --project="$project" >/dev/null 2>&1; then
  gcloud iam service-accounts create styvoa-feed-reader --display-name="Styvoa product feed reader" --project="$project"
fi
gcloud projects add-iam-policy-binding "$project" --member="serviceAccount:$sa" --role=roles/datastore.viewer --condition=None --quiet >/dev/null
number=$(gcloud projects describe "$project" --format='value(projectNumber)')
base="https://${service}-${number}.${region}.run.app"
gcloud run deploy "$service" --source=. --project="$project" --region="$region" --service-account="$sa" --allow-unauthenticated --min-instances=0 --max-instances=2 --memory=512Mi --timeout=120 --set-env-vars="FEED_BASE=$base" --quiet
curl -fsSL --retry 3 "$base/products.xml" -o result.xml
python3 - <<'VERIFY'
from xml.etree import ElementTree as E
from urllib.request import urlopen
items=E.parse("result.xml").findall("./channel/item")
assert items,"No published products in feed"
image=items[0].findtext("{http://base.google.com/ns/1.0}image_link")
with urlopen(image,timeout=60) as r:
    assert r.headers.get_content_type().startswith("image/") and r.read(1),"First product image unavailable"
print("Products in feed:",len(items))
VERIFY
echo "MERCHANT FEED LIVE: $base/products.xml"
