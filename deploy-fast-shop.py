"""Publish a fast first view of the product catalog on the existing Styvoa Firebase site."""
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
from html import escape
import base64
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


def catalog():
    root = 'https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents'
    url = root + '/public_products'
    cursor = ''
    while True:
        params = [('pageSize', '12')]
        params.extend(('mask.fieldPaths', k) for k in
                      ['name','room','category','price','stock_quantity','available','photos','list_price','discount'])
        if cursor:
            params.append(('pageToken', cursor))
        req = Request(url + '?' + urlencode(params), headers={'Authorization':'Bearer '+token})
        with urlopen(req,timeout=90) as response:
            result = json.load(response)
        yield from result.get('documents', [])
        cursor = result.get('nextPageToken')
        if not cursor:
            return

def field(f,k):
    return next(iter(f.get(k,{}).values()),None)

def build_cards(documents):
    files, cards = {}, []
    for d in documents:
        f = d['fields']
        name = field(f,'name')
        price = float(field(f,'price'))
        if not name or not price > 0:
            raise ValueError('Published product needs review before generating catalog')
        product = d['name'].split('/')[-1]
        photos = f.get('photos',{}).get('arrayValue',{}).get('values',[])
        photo = photos[0].get('stringValue','') if photos else ''
        if not photo.startswith('data:image/jpeg;base64,'):
            raise ValueError('Missing public thumbnail for '+product)
        jpg = base64.b64decode(photo.split(',',1)[1],validate=True)
        path = '/catalog-thumbs/'+hashlib.sha256(jpg).hexdigest()[:24]+'.jpg'
        files[path] = jpg
        count = f.get('stock_quantity',{}).get('integerValue')
        if count is None: stock = 'Stock pending verification'
        elif int(count) == 0: stock = 'Out of stock'
        elif int(count) <= 5: stock = 'Only '+count+' left'
        else: stock = count+' in stock'
        keywords = ' '.join(str(field(f,k) or '') for k in ('name','category','room')).lower()
        priority = 'loading="eager" fetchpriority="high"' if not cards else 'loading="lazy"'
        cards.append(f'<a class="card" data-search="{escape(keywords,quote=True)}" href="/product.html?id={quote(product,safe="")}"><img {priority} decoding="async" src="{path}" alt="{escape(name,quote=True)}"><div class="info"><h2>{escape(name)}</h2><div class="price">₹{price:,.2f}</div><p class="muted">{stock}</p></div></a>')
    return files, cards

def publish():
    old=current()
    paths=file_map(old)
    html=get(SITE+'/shop.html?build='+old.split('/')[-1]).decode()
    js=get(SITE+'/storefront.js?build='+old.split('/')[-1]).decode()
    from html.parser import HTMLParser
    class Container(HTMLParser):
        def __init__(self):
            super().__init__()
            self.tag=None; self.depth=0; self.bounds=[]
            self.lines=html.splitlines(keepends=True)
        def source_position(self):
            line,col=self.getpos()
            return sum(map(len,self.lines[:line-1]))+col
        def handle_starttag(self,tag,attrs):
            if not self.bounds and dict(attrs).get('id')=='app':
                self.tag=tag; self.bounds.append(self.source_position()+len(self.get_starttag_text())); self.depth=1
            elif self.depth and tag==self.tag: self.depth+=1
        def handle_endtag(self,tag):
            if self.depth and tag==self.tag:
                self.depth-=1
                if not self.depth: self.bounds.append(self.source_position())
    container=Container(); container.feed(html)
    if len(container.bounds)!=2: raise RuntimeError('Shop container differs; no publication.')
    docs=list(catalog())
    changes,cards=build_cards(docs)
    if len(cards)<100: raise RuntimeError('Fewer than 100 products; no publication.')
    print('Preparing',len(cards),'searchable cards',flush=True)
    contents='<section id="instant-catalog"><h1>Explore our products</h1><p class="muted" role="status">Showing saved catalog. Updating prices and stock…</p><input type="search" aria-label="Search products" placeholder="Search products"><p hidden>No matching products.</p><div class="grid">'+''.join(cards)+'</div></section><script>(()=>{const list=document.getElementById("instant-catalog"),input=list.querySelector("input"),cards=list.querySelectorAll(".card"),empty=list.querySelector("p[hidden]");input.oninput=()=>{let found=0;for(const card of cards){const show=card.dataset.search.includes(input.value.trim().toLowerCase());card.style.display=show?"":"none";if(show)found++}empty.hidden=found>0};})();</script>'
    html=html[:container.bounds[0]]+contents+html[container.bounds[1]:]
    changes['/shop.html']=html.encode()
    if 'const instantShop =' not in js:
        a=js.index("const catalog = collection(db,'public_products');")
        b=js.index('await fetchMore();}}catch(err)',a)
        original=js[a:b+len('await fetchMore();')]
        new="""const instantShop = document.getElementById('instant-catalog');
if (instantShop) {
  const refreshCatalog = async () => {
    const rows = [];
    const catalog = collection(db,'public_products');
    let cursor;
    for (;;) {
      const page = cursor ? query(catalog,startAfter(cursor),limit(20)) : query(catalog,limit(20));
      const snap = await getDocsFromServer(page);
      rows.push(...snap.docs.map(map).filter(valid));
      if (snap.size < 20) break;
      cursor = snap.docs[snap.docs.length-1];
    }
    const search = instantShop.querySelector('input');
    const typed = search.value;
    const focused = document.activeElement === search;
    const draw = shop(rows);
    const next = app.querySelector('input[type=search]');
    next.value=typed;
    if (typed) draw();
    if (focused) next.focus({preventScroll:true});
  };
  await refreshCatalog();
} else {
"""+original+"\\n}"
        js=js[:a]+new.replace('\\n}', '\n}')+js[b+len('await fetchMore();'):]
        before="app.replaceChildren(e('h1','Catalog temporarily unavailable')"
        if js.count(before)!=1: raise RuntimeError('Catalog error handler differs.')
        js=js.replace(before,"const cached=document.querySelector('#instant-catalog [role=status]');if(cached){cached.textContent='Showing saved catalog. Open a product to check current price and stock.';return}"+before)
    subprocess.run(['node','--input-type=module','--check'],input=js.encode(),check=True)
    changes['/storefront.js']=js.encode()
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
        {"message":"Serve searchable shop cards directly from Firebase Hosting"})
    for path in ['/shop.html','/storefront.js',next(p for p in changes if p.startswith('/catalog-thumbs/'))]:
        if get(SITE+path+'?verify='+str(time.time_ns()))!=changes[path]: raise RuntimeError('Release published; verification pending')
    print('FAST SHOP LIVE:',len(cards),'products')

if __name__=='__main__': publish()
