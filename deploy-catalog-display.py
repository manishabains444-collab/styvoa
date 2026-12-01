"""Apply the Customers-tab change to the currently hosted admin page."""
import gzip, hashlib, json, subprocess, time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

def get(url):
    with urlopen(url, timeout=60) as response:
        return response.read()

def main():
    token = subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    def api(path, method='GET', payload=None):
        req=Request('https://firebasehosting.googleapis.com/v1beta1/'+path,method=method,
                    data=json.dumps(payload).encode() if payload is not None else None,
                    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with urlopen(req,timeout=90) as response:
            return json.load(response)
    def current():
        return api('sites/styvoa/channels/live/releases?pageSize=1')['releases'][0]['version']['name']
    old=current()
    url='https://styvoa.web.app/storefront.js'
    page=get(url+'?customers='+old.split('/')[-1]).decode()
    patches=[["function stockLabel(p){if(!p.available)return 'Out of stock';if(p.fulfilment_mode==='purchase_on_order')return 'Available to order · sourcing confirmed before acceptance';return Number.isSafeInteger(p.stock_quantity)?p.stock_quantity+' pieces available':'Availability confirmed at checkout'}\nfunction qtyAllowed(p,q){return p?.available===true&&(!Number.isSafeInteger(p.stock_quantity)||p.stock_quantity>=q)}\n","function stockLabel(p) {\n  const count = p.stock_quantity;\n  if (!Number.isSafeInteger(count) || count < 0) return 'Stock pending verification';\n  if (count === 0) return 'Out of stock';\n  return count <= 5 ? 'Only ' + count + ' left' : count + ' in stock';\n}\nfunction qtyAllowed(p, qty) {\n  return p?.available === true && Number.isSafeInteger(qty) && qty > 0 &&\n    Number.isSafeInteger(p.stock_quantity) && p.stock_quantity >= qty;\n}\n"],["getDocsFromServer,setDoc","getDocsFromServer,query,limit,startAfter,setDoc"],["q.addEventListener('input',draw);draw()}/* STYVOA_LAUNCH","q.addEventListener('input',draw);draw();return draw}/* STYVOA_LAUNCH"],["const snap=await getDocsFromServer(collection(db,'public_products'));shop(snap.docs.map(map).filter(valid))","const catalog = collection(db,'public_products');\nconst rows = [];\nlet cursor, refresh, note;\nasync function fetchMore() {\n  try {\n    while (true) {\n      const page = cursor ? query(catalog,startAfter(cursor),limit(20)) : query(catalog,limit(12));\n      const snap = await getDocsFromServer(page);\n      rows.push(...snap.docs.map(map).filter(valid));\n      if (!refresh) {\n        refresh = shop(rows);\n        note = e('p','Loading more products…','muted');\n        app.append(note);\n      } else refresh();\n      if (snap.size < (cursor ? 20 : 12)) { note.remove(); return; }\n      cursor = snap.docs[snap.docs.length-1];\n    }\n  } catch (error) {\n    if (!note) throw error;\n    const retry = action('Retry loading more products',()=>{\n      note.textContent='Loading more products…';\n      fetchMore();\n    });\n    note.replaceChildren(retry);\n  }\n}\nawait fetchMore();"],["function detail(rows){const id=new URLSearchParams(location.search).get('id');const p=rows.find(x=>x.id===id);if(!p){app.replaceChildren(e('h1','Product not available'));const link=e('a','Back to shop');link.href='/shop.html';app.append(link);return}document.title=p.name+' | Styvoa';styvoaProductSEO(p);app.replaceChildren();const back=e('a','← Back to shop');back.href='/shop.html';const layout=e('div',undefined,'detail'),gallery=e('section'),info=e('section');const main=image(p.photos[0],p.name,'main-photo'),thumbs=e('div',undefined,'thumbs');p.photos.forEach((src,i)=>{const b=e('button');b.type='button';b.setAttribute('aria-label','View photo '+(i+1));b.setAttribute('aria-pressed',String(i===0));b.append(image(src,p.name+' view '+(i+1)));b.onclick=()=>{main.src=src;for(const x of thumbs.children)x.setAttribute('aria-pressed',String(x===b))};thumbs.append(b)});gallery.append(main,thumbs);info.append(e('p',p.category,'muted'),e('h1',p.name),priceDisplay(p),e('p',stockLabel(p)),purchasePanel(p),e('h2','Description'),e('p',p.description||'Contact Styvoa for verified product details.'),e('h2','Key Features'),featureList(p),e('h2','Specifications'),e('p',p.specifications||'Contact Styvoa for confirmed specifications.','spec'),e('p','Check delivery coverage and final charges before payment.','muted'));layout.append(gallery,info);app.append(back,layout)}\n","function detail(rows){const id=new URLSearchParams(location.search).get('id');const p=rows.find(x=>x.id===id);if(!p){app.replaceChildren(e('h1','Product not available'));const link=e('a','Back to shop');link.href='/shop.html';app.append(link);return}document.title=p.name+' | Styvoa';styvoaProductSEO(p);app.replaceChildren();const back=e('a','← Back to shop');back.href='/shop.html';const layout=e('div',undefined,'detail'),gallery=e('section'),info=e('section');const main=image(p.photos[0],p.name,'main-photo'),thumbs=e('div',undefined,'thumbs');p.photos.forEach((src,i)=>{const b=e('button');b.type='button';b.setAttribute('aria-label','View photo '+(i+1));b.setAttribute('aria-pressed',String(i===0));b.append(image(src,p.name+' view '+(i+1)));b.onclick=()=>{main.src=src;for(const x of thumbs.children)x.setAttribute('aria-pressed',String(x===b))};thumbs.append(b)});gallery.append(main,thumbs);info.append(e('p',p.category,'muted'),e('h1',p.name),priceDisplay(p),e('p',stockLabel(p)),purchasePanel(p),...(p.description ? [e('h2','Description'),e('p',p.description)] : []),e('h2','Key Features'),featureList(p),...(p.specifications ? [e('h2','Specifications'),e('p',p.specifications,'spec')] : []),e('p','Check delivery coverage and final charges before payment.','muted'));layout.append(gallery,info);app.append(back,layout)}\n"]]
    changed=False
    for before,after in patches:
        if after in page: continue
        if page.count(before)!=1: raise SystemExit('Live catalog code differs. No release published.')
        page=page.replace(before,after,1)
        changed=True
    subprocess.run(['node','--input-type=module','--check'],input=page.encode(),check=True)
    if not changed:
        print('CATALOG CODE ALREADY LIVE'); return
    data=gzip.compress(page.encode(),mtime=0)
    digest=hashlib.sha256(data).hexdigest()
    op=api('sites/styvoa/versions:clone','POST',{'sourceVersion':old,'finalize':False,'exclude':{'regexes':['^/storefront[.]js$']}})
    for _ in range(90):
        if op.get('done'): break
        time.sleep(2)
        op=api(op['name'])
    if not op.get('done') or 'error' in op: raise SystemExit('Clone incomplete')
    version=op['response']['name']
    upload=api(version+':populateFiles','POST',{'files':{'/storefront.js':digest}})
    if digest in upload.get('uploadRequiredHashes',[]):
        req=Request(upload['uploadUrl']+'/'+digest,data=data,headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream'})
        with urlopen(req,timeout=90) as response: response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if current()!=old: raise SystemExit('Live release changed; retry.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Use progressive catalog, verified stock and product details'})
    if get(url+'?verify='+str(time.time_ns()))!=page.encode(): raise SystemExit('Release published; verification pending')
    print('CATALOG CODE LIVE')
if __name__=='__main__': main()
