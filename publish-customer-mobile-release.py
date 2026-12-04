"""Apply mobile-only styling to the existing Styvoa customer pages."""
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








STYLE="<style id=\"sty-mobile-layout-v1\">@media screen and (max-width:760px){\nbody{min-width:0;-webkit-text-size-adjust:100%}\nbody header.sty-header .sty-bar{box-sizing:border-box;width:100%;max-width:none;display:grid;grid-template-columns:minmax(76px,auto) minmax(0,1fr);gap:6px 10px;padding:8px 12px}\nbody header.sty-header .sty-brand{font-size:25px;color:#fff!important}\nbody header.sty-header .sty-bar .sty-search{grid-column:1/-1;grid-row:2;display:flex;width:100%;margin:0;min-width:0}\nbody header.sty-header .sty-search input{min-width:0;font-size:16px}\nbody header.sty-header .sty-search button{min-height:44px}\nbody header.sty-header nav.sty-links{display:flex;justify-content:flex-end;align-items:center;flex-wrap:wrap;gap:0 8px;margin:0;min-width:0}\nbody header.sty-header nav.sty-links a{display:inline-flex;align-items:center;min-height:36px;font-size:13px}\nbody header.sty-header nav.sty-subnav{display:flex;flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto;gap:14px;padding:0 12px;scroll-padding:12px}\nbody header.sty-header nav.sty-subnav a{flex:none;display:inline-flex;align-items:center;min-height:44px}\nheader:not(.sty-header){flex-wrap:wrap;gap:6px 12px;padding:10px 14px}\nheader:not(.sty-header) nav{display:flex;flex-wrap:wrap;gap:4px 12px}\nbody section.studio-hero{width:100%!important;box-sizing:border-box;grid-template-columns:minmax(0,1fr)!important;gap:16px!important;padding:20px 14px!important}\n.studio-hero>.studio-copy,.studio-hero>.studio-view{min-width:0;width:100%;max-width:100%;box-sizing:border-box}\nbody .studio-copy #studio-heading{font-size:clamp(30px,7.5vw,44px);line-height:1.08}\n.studio-actions{display:flex;flex-wrap:wrap;gap:8px}\n.studio-actions :is(button,a),.studio-toggle{min-height:44px}\nbody .dept-shortcuts{display:flex;flex-wrap:nowrap;overflow-x:auto;padding-block:3px}\n.dept-shortcuts a{display:inline-flex;align-items:center;flex:none;min-height:44px}\nbody .dept-grid,#instant-catalog .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px}\n#instant-catalog .card,.dept-grid a,.cart-layout>*,.detail>*,.svc-fields>*{min-width:0}\n#instant-catalog .info{padding:9px}#instant-catalog .info h2{font-size:15px;line-height:1.35;overflow-wrap:anywhere}\n.dept-grid img,#instant-catalog .card img{max-width:100%;object-fit:contain}\nhtml body :is(.svc-plans,.svc-how,.svc-fields,.svc-visual,.cart-layout,.delivery-grid,.detail){display:grid;grid-template-columns:minmax(0,1fr)!important;gap:14px}\n#app{box-sizing:border-box;width:100%;padding:18px 12px 32px}\n#app .cart-summary{position:static;box-sizing:border-box;min-width:0;max-width:100%}\n#app .delivery-form{padding:14px;margin:10px 0}\n#app .delivery-field input,#app input[type=search],.svc-form :is(input,textarea,select){font-size:16px;min-height:44px;box-sizing:border-box;max-width:100%}\n#app :is(.action,.qty-button,select){min-height:44px}\n#app .cart-item{gap:10px;padding:12px}#app .cart-photo{width:74px;height:74px}\n#app .payment-options{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px}\n#app .payment-option{min-width:0;padding:10px;overflow-wrap:anywhere}\n#app .payment-detail{overflow-wrap:anywhere}#app .payment-detail img{max-width:100%;height:auto}\n#app .purchase-actions{display:flex;flex-wrap:wrap}\nfooter{overflow-wrap:anywhere}body dialog{box-sizing:border-box;max-width:calc(100vw - 16px);max-height:92vh;max-height:92dvh;overflow:auto}\n}\n@media screen and (max-width:360px){#app .payment-options{grid-template-columns:minmax(0,1fr)!important}body header.sty-header nav.sty-links{gap:0 6px}.dept-head{flex-wrap:wrap}}</style>"
PAGES=('index','shop','product','cart','checkout','payment','account','help','shipping','design-payment','about','privacy','refund','terms')
def patch(page):
    if 'id="sty-mobile-layout-v1"' in page:return page
    if page.count('</head>')!=1:raise ValueError('Unexpected page structure')
    if not re.search(r"""<meta\b[^>]*\bname\s*=\s*["']viewport["']""",page,re.I):
        page=page.replace('</head>','<meta name="viewport" content="width=device-width,initial-scale=1"></head>',1)
    return page.replace('</head>',STYLE+'</head>',1)


from html import escape,unescape
from urllib.error import HTTPError
CSS="""<style id="sty-unified390">body header.sty-u{position:static!important;display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;padding:12px 4%;background:#172b3a;color:white}header.sty-u a,body header.sty-u nav a{color:white!important;background:transparent!important;text-decoration:none}body header.sty-u nav{background:transparent!important;display:flex;flex-wrap:wrap;gap:16px;width:100%}.sty-u .wordmark{font:bold 28px Georgia}.sty-u form{display:flex;flex:1;max-width:720px;margin:0}.sty-u input{flex:1;min-width:0;margin:0;padding:10px;font:16px system-ui}.sty-u button{min-height:44px}.sty-u .menu-toggle{display:none}.spec{white-space:pre-wrap!important;max-height:none!important;overflow:visible!important;display:block!important}.sty-skel{background:linear-gradient(100deg,#edf0eb,#fafbf9,#edf0eb);padding:16px;min-height:70px;border-radius:8px}#app [aria-current=step]:disabled{opacity:1!important;background:#244b40!important;color:white!important}
@media(max-width:760px){body header.sty-u{display:grid!important;grid-template-columns:minmax(0,1fr) auto;padding:8px 12px}header.sty-u .menu-toggle{display:block}header.sty-u form{grid-column:1/-1;width:100%}body header.sty-u nav{display:none!important;grid-column:1/-1}body header.sty-u nav.open{display:grid!important;grid-template-columns:1fr 1fr;gap:4px}header.sty-u nav a{min-height:44px;display:flex;align-items:center}body :is(main,article,section,aside,header,footer,form,.info,.card){min-width:0;box-sizing:border-box;overflow-wrap:anywhere}body :is(img,canvas,input,select,textarea){max-width:100%;box-sizing:border-box}body #app .payment-options,body .svc-visual,body .svc-form,body #app .cart-layout,body #app .delivery-grid,body #app .detail{grid-template-columns:minmax(0,1fr)!important}body #app .cart-layout>.cart-summary{position:static!important;order:2}body :is(button,.action,.qty-button){min-width:44px;min-height:44px}body .card :is(h2,h3,.price){display:block!important;white-space:normal!important;overflow:visible!important;max-height:none!important}body #app .card{min-width:0}body footer,body .purchase-actions{position:static!important}}
</style>"""
JS="""const bar=document.querySelector('header.sty-u');
if(bar){const btn=bar.querySelector('button.menu-toggle'),nav=bar.querySelector('nav');function set(open){btn.setAttribute('aria-expanded',String(open));nav.classList.toggle('open',open)}btn.onclick=()=>set(btn.getAttribute('aria-expanded')!=='true');nav.onclick=()=>set(false);bar.onkeydown=e=>{if(e.key==='Escape'){set(false);btn.focus()}};bar.querySelector('form').onsubmit=e=>{e.preventDefault();const q=e.target.elements.q.value.trim();location.assign(/whole home design/i.test(q)?'/#whole-home':/room design|design a room/i.test(q)?'/#design':'/shop.html?q='+encodeURIComponent(q))}}
const early=document.querySelector('#sty-early-cart');if(early){try{const data=JSON.parse(document.querySelector('#sty-cart-prices').textContent),q=new URLSearchParams(location.search),rows=q.has('buy')?[{id:q.get('buy'),qty:Number(q.get('qty'))}]:JSON.parse(localStorage.getItem('styvoa.cart.v1')||'[]');let total=0;let valid=rows.length>0;for(const r of rows){const p=data[r.id];if(!p||!Number.isInteger(r.qty)||r.qty<1){valid=false;continue}const n=document.createElement('p');n.textContent=p.name+' × '+r.qty;early.append(n);total+=Math.round(p.price*100)*r.qty}if(valid){const b=document.createElement('b');b.textContent='Items total: '+new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(total/100);early.append(b)}}catch{}}
"""
def data(path,body=None):
    r=Request('https://firestore.googleapis.com/v1/projects/styvoa/databases/(default)/documents'+path,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},data=json.dumps(body).encode() if body else None)
    with urlopen(r,timeout=60) as resp:return json.load(resp)
def decorate(p,page,track,contact,products):
    page=patch(page)
    links=[('Home','/'),('Design a Room','/#design'),('Whole Home Design','/#whole-home'),('Shop','/shop.html'),('Request a Product','/#product-request'),('Track Order',track),('Cart','/cart.html'),('My Account','/account.html')]
    nav=''.join('<a href="'+u+'">'+n+(' (<span id="cart-count">0</span>)' if n=='Cart' else '')+'</a>' for n,u in links)
    hd='<header class="sty-u"><a class="wordmark" href="/">Styvoa</a><button class="menu-toggle" aria-expanded="false" aria-controls="sty-navigation">☰ Menu</button><form action="/shop.html" role="search"><input type="search" name="q" aria-label="Search products and design services" placeholder="Search Styvoa"><button>Search</button></form><nav id="sty-navigation">'+nav+'</nav></header>'
    if '<header' in page:page=re.sub(r'<header\b[^>]*>.*?</header>',lambda _:hd,page,count=1,flags=re.S)
    else:page=re.sub(r'(<body\b[^>]*>)',lambda m:m[0]+hd,page,count=1)
    if 'id="sty-unified390"' not in page:page=page.replace('</head>',CSS+'</head>',1)
    if 'src="/sty-u-nav.js"' not in page:page=page.replace('</body>','<script defer src="/sty-u-nav.js"></script></body>',1)
    page=re.sub(r'<aside\b[^>]*id="styvoa-launch-help"[^>]*>.*?</aside>','',page,flags=re.S)
    page=re.sub(r'<div class="sty-business">.*?</div>','',page,flags=re.S)
    address=contact.get('address','').strip()
    ph=re.sub(r'\D','',contact.get('whatsapp',''));ph='91'+ph if len(ph)==10 else ph
    business='<div class="sty-business">'+('<address>'+escape(address)+'</address>' if address else '')+('<p>WhatsApp: <a class="sty-real-wa" href="https://wa.me/'+ph+'">+'+ph+'</a></p>' if 8<=len(ph)<=15 else '')+'</div>'
    seen=set()
    def foot(m):
        def dedup(a):
            u=unescape(a[1]);key='track' if u in ['/order-status.html','/shipping.html#tracking','/account.html#orders'] else u
            if key in seen:return ''
            seen.add(key);return a[0]
        return re.sub(r'<a\b[^>]*href="([^"]+)"[^>]*>.*?</a>',dedup,m[0],flags=re.S)
    page=re.sub(r'<footer\b[^>]*>.*?</footer>',foot,page,flags=re.S)
    if '</footer>' not in page:page=page.replace('</body>','<footer></footer></body>')
    extra=''.join('<a href="'+url+'">'+name+'</a> ' for key,name,url in [('track','Track order',track),('/refund.html','Returns &amp; cancellations','/refund.html'),('/help.html','Help Centre','/help.html')] if key not in seen)
    i=page.rfind('</footer>');page=page[:i]+extra+business+page[i:]
    if p=='/about.html':page=page.replace('</main>',business+'</main>',1)
    def card(m):
        v=products.get(m[1]);card=re.sub(r'<p class="sty-stock">.*?</p>','',m[0])
        if not v:return card
        n=v['stock'];label='Stock pending verification' if n is None else 'Out of stock' if n==0 else 'Only '+str(n)+' left' if n<=5 else str(n)+' in stock'
        return card[:-4]+'<p class="sty-stock">'+label+'</p></a>'
    page=re.sub(r'<a class="card"[^>]*href="/product\.html\?id=([^"&]+)"[^>]*>.*?</a>',card,page,flags=re.S)
    if p in ['/cart.html','/product.html','/checkout.html','/help.html'] and 'class="sty-skel"' not in page:
        msg={'/cart.html':'Checking current prices…','/product.html':'Loading product details…','/checkout.html':'Preparing checkout…','/help.html':'Loading help…'}[p]
        skeleton='<div class="sty-skel" role="status">'+msg+('<div id="sty-early-cart"></div>' if p=='/cart.html' else '')+'</div>'
        if p=='/help.html':page=re.sub(r'<p[^>]*>(?:Loading|Checking)[^<]{0,100}</p>',lambda _:skeleton,page,count=1)
        else:page=re.sub(r'(<main id="app">)(?:<p[^>]*>.*?</p>)?',lambda m:m[1]+skeleton,page,count=1,flags=re.S)
    if p=='/cart.html':
        page=re.sub(r'<script type="application/json" id="sty-cart-prices">.*?</script>','',page,flags=re.S)
        page=page.replace('</main>','</main><script type="application/json" id="sty-cart-prices">'+json.dumps(products).replace('<','\\u003c')+'</script>',1)
    return page
def storefront(s):
    if '/*sty-stock390*/' in s:return s
    for a,b in [("info.append(e('h2',p.name),priceDisplay(p));","info.append(e('h2',p.name),priceDisplay(p),e('p',stockLabel(p)));"),("info.append(e('h3',p.name),priceDisplay(p));","info.append(e('h3',p.name),priceDisplay(p),e('p',stockLabel(p)));"),("priceDisplay(p));if(qtyAllowed(p,item.qty))","priceDisplay(p),e('p',stockLabel(p)));if(qtyAllowed(p,item.qty))"),("e('p','Quantity and delivery availability will be confirmed before checkout.','muted')","e('p',stockLabel(p),'muted')"),("styvoaProductSEO(p);app.replaceChildren();","styvoaProductSEO(p);if(/^lack coffee table/i.test(p.name)&&/90.*55/.test(p.name)&&!String(p.specifications||'').includes('Height: 45 cm'))p.specifications=[p.specifications,'Height: 45 cm','Length: 90 cm','Width: 55 cm'].filter(Boolean).join('\\n');app.replaceChildren();")]:s=s.replace(a,b)
    eta="function styPinDate(days){const dt=new Date(Date.now()+(days*24+5.5)*3600000);return 'Delivery by '+dt.toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'UTC'})}\n"
    s=s.replace("'Estimated delivery: '+q.days+' days'","styPinDate(q.days)").replace("'Estimated delivery: '+(quote.days===7?'3–7':String(quote.days))+' days (courier confirmation required)'","styPinDate(quote.days)")
    s=re.sub(r"function deliveryLabel\(days\)\{[^\n]+?\}\n","function deliveryLabel(days){return styPinDate(days)}\n",s,count=1)
    s=re.sub(r"  function eta\(days\)\{[^\n]*\}\n","  function eta(days){return styPinDate(days)}\n",s,count=1)
    s=s.replace('function detail(rows){','function detail(rows,db){').replace('detail(snap.exists()&&valid(map(snap))?[map(snap)]:[])','detail(snap.exists()&&valid(map(snap))?[map(snap)]:[],db)')
    s=s.replace("layout.append(gallery,info);app.append(back,layout)","if(db){const pin=sessionStorage.getItem('styvoa.cart.delivery-pin');if(/^[1-9][0-9]{5}$/.test(pin||'')){const when=e('p','','muted');info.append(when);quoteDelivery(db,pin).then(q=>when.textContent=styPinDate(q.days)).catch(()=>when.textContent='Check delivery for your PIN in the cart.')}}layout.append(gallery,info);app.append(back,layout)")
    return '/*sty-stock390*/\n'+eta+s
def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):return get(SITE+p+'?v='+old.split('/')[-1]).decode()
    rows=data(':runQuery',{'structuredQuery':{'from':[{'collectionId':'public_products'}],'select':{'fields':[{'fieldPath':x} for x in ['name','price','stock_quantity']]}}})
    products={}
    for row in rows:
        if 'document' not in row:continue
        d=row['document'];f={k:next(iter(v.values())) for k,v in d['fields'].items()}
        products[d['name'].split('/')[-1]]={'name':f['name'],'price':float(f['price']),'stock':int(f['stock_quantity']) if 'stock_quantity' in f else None}
    try:contact={k:x.get('stringValue','') for k,x in data('/public_support/contact').get('fields',{}).items()}
    except HTTPError as ex:
        if ex.code!=404:raise
        contact={}
    if not contact.get('address'):print('Admin business address is empty.')
    track='/order-status.html' if '/order-status.html' in paths else '/shipping.html#tracking'
    for p in paths:
        if p.count('/')!=1 or not p.endswith('.html') or p in ['/admin.html','/404.html'] or p.startswith('/google'):continue
        src=read(p);out=decorate(p,src,track,contact,products)
        if src!=out:changes[p]=out.encode()
    for p in ['/storefront.js','/launch-contact.js']:
        src=read(p);out=storefront(src) if p=='/storefront.js' else src.replace("if (/^(mailto:","if (!a.classList.contains('sty-real-wa') && /^(mailto:")
        if src!=out:changes[p]=out.encode()
    changes['/sty-u-nav.js']=JS.encode()
    packed = {path: gzip.compress(value, mtime=0) for path, value in changes.items()}
    hashes = {p: hashlib.sha256(v).hexdigest() for p, v in packed.items()}
    config = api(old).get("config", {})
    config["redirects"]=[{"glob":"/shop","location":"/shop.html","statusCode":301}]+[r for r in config.get("redirects",[]) if r.get("glob")!="/shop"]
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
        {"message":"Publish responsive Styvoa customer pages"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("STYVOA CUSTOMER PAGES LIVE")

if __name__=="__main__": publish()

