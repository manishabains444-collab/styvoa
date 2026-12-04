"""Install the three-step manual checkout on the existing Styvoa live release."""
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







FLOW="async function checkoutPage(products,db){\n  const direct=buySelection(),lines=checkoutItems(products),old=readDraft();\n  app.replaceChildren(e('h1','Guest checkout'));\n  if(old?.requestId&&!old.complete){app.append(linkTo('Resume your payment',checkoutURL('/payment.html',direct),'action primary'));return}\n  if(!lines){app.append(linkTo('Review your cart','/cart.html'));return}\n  const progress=e('nav'),layout=e('div',undefined,'cart-layout'),steps=e('section'),summary=e('aside',undefined,'cart-summary');\n  progress.setAttribute('aria-label','Checkout progress');\n  layout.append(steps,summary);app.append(progress,layout);\n  const names=['Delivery address','Payment method','Review & place order'];\n  const form=e('form',undefined,'delivery-form'),grid=e('div',undefined,'delivery-grid'),status=e('p'),inputs={};\n  status.setAttribute('role','status');form.append(grid);\n  const key='styvoa.delivery.address';\n  function stored(){try{return JSON.parse(sessionStorage.getItem(key))||{}}catch{return {}}}\n  const saved={...old?.address,...stored()};\n  const values=()=>Object.fromEntries(Object.entries(inputs).map(([k,n])=>[k,n.value.trim()]));\n  let quote=null,quotedPin='',seq=0,step=0,method='',settings={},busy=false;\n  const price=n=>money(n/100);\n  const subtotal=()=>lines.reduce((s,i)=>s+i.unit*i.qty,0);\n  function eta(days){const date=new Date();date.setTime(date.getTime()+days*86400000);return 'Delivery by '+date.toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'Asia/Kolkata'})}\n  for(const [k,label,hint,max,pattern] of [\n    ['name','Full name','name',100],['phone','WhatsApp number','tel-national',10,'[6-9][0-9]{9}'],['email','Email','email',150],\n    ['street','House number and street','address-line1',200],['area','Area / locality','address-line2',100],['city','City','address-level2',80],\n    ['state','State / Union Territory','address-level1',80],['pin','PIN code','postal-code',6,'[1-9][0-9]{5}']]){\n    const labelEl=e('label',label),input=e('input');labelEl.className='delivery-field';input.name=k;input.required=true;input.maxLength=max;input.autocomplete='shipping '+hint;\n    if(pattern){input.pattern=pattern;input.inputMode='numeric'}if(k==='email')input.type='email';if(k==='phone')input.type='tel';\n    input.value=(k==='pin'&&sessionStorage.getItem('styvoa.cart.delivery-pin'))||saved[k]||'';inputs[k]=input;labelEl.append(input);grid.append(labelEl);\n  }\n  const check=action('Check PIN',()=>checkPin(),'action'),next=e('button','Continue to payment method','action primary');next.type='submit';\n  form.append(check,status,next);check.style.minHeight='48px';\n  form.oninput=ev=>{sessionStorage.setItem(key,JSON.stringify(values()));if(ev.target===inputs.pin){++seq;quote=null;quotedPin='';status.textContent='';drawSummary()}};\n  async function checkPin(){\n    const id=++seq,pin=inputs.pin.value.trim();quote=null;drawSummary();\n    if(!/^[1-9][0-9]{5}$/.test(pin)){status.textContent='Enter a valid six-digit Indian PIN.';inputs.pin.focus();return false}\n    status.textContent='Checking delivery…';\n    try{const result=await quoteDelivery(db,pin);if(id!==seq)return false;quote=result;quotedPin=pin;sessionStorage.setItem('styvoa.cart.delivery-pin',pin);status.textContent=eta(result.days);drawSummary();return true}\n    catch(err){if(id===seq)status.textContent=err.message;return false}\n  }\n  function drawSummary(){\n    summary.replaceChildren(e('h2','Order summary'));\n    for(const item of lines){\n      const product=products.find(p=>p.id===item.id),label=e('label',product.name+' · '+price(item.unit)),qty=e('select');\n      qty.setAttribute('aria-label','Quantity for '+product.name);\n      for(let n=1;n<=MAX_QTY&&qtyAllowed(product,n);n++){const option=e('option',String(n));option.value=String(n);qty.append(option)}\n      qty.value=String(item.qty);qty.disabled=busy;qty.onchange=()=>{item.qty=Number(qty.value);if(direct){direct.qty=item.qty;history.replaceState(null,'',checkoutURL('/checkout.html',direct))}else writeCart(lines.map(({id,qty})=>({id,qty})));drawSummary();if(step===2)go(2)};\n      label.append(qty);summary.append(label)\n    }\n    summary.append(e('p','Items total: '+price(subtotal())),e('p','Delivery charge: '+(quote?price(quote.delivery):'Enter PIN')),e('strong',quote?'Total payable: '+price(subtotal()+quote.delivery):'Total available after PIN check'));\n    if(quote)summary.append(e('p',eta(quote.days)));\n  }\n  form.onsubmit=async ev=>{\n    ev.preventDefault();if(busy)return;busy=true;next.disabled=true;next.textContent='Checking…';\n    try{if((!quote||quotedPin!==inputs.pin.value)&&!await checkPin())return;\n      const [control,upi,bank]=await Promise.all(['control','upi','bank'].map(k=>readConfig(db,k)));\n      if(!control)throw Error('Payment settings unavailable.');settings={control,upi,bank};go(1)\n    }catch(err){status.textContent=err.message}finally{busy=false;next.disabled=false;next.textContent='Continue to payment method';drawSummary()}\n  };\n  function go(n){\n    step=n;progress.replaceChildren();steps.replaceChildren();\n    names.forEach((name,i)=>{const b=action((i+1)+'. '+name,()=>go(i));b.disabled=i>=n;if(i===n)b.setAttribute('aria-current','step');progress.append(b)});\n    if(n===0){steps.append(form);return}\n    if(n===1){\n      steps.append(e('h2','Payment method'));\n      for(const [id,label] of [['upi','Pay by UPI'],['bank','Bank transfer']]){\n        if(settings.control.live&&!settings[id]?.enabled)continue;\n        steps.append(action(label,()=>{method=id;go(2)},'action primary'))\n      }\n      if(!steps.querySelector('button'))steps.append(e('p','Payment methods are currently unavailable.'));\n      return\n    }\n    const a=values(),message=e('p');message.setAttribute('role','status');\n    const button=action('Place Your Order',async()=>{\n      if(busy)return;busy=true;button.disabled=true;button.textContent='Placing order…';progress.inert=true;drawSummary();\n      try{\n        const [fresh,control,configured,uid]=await Promise.all([quoteDelivery(db,a.pin),readConfig(db,'control'),readConfig(db,method),guestUid()]);\n        if(control?.live!==settings.control.live||(control.live&&!configured?.enabled))throw Error('Payment settings changed. Edit your payment method.');\n        if(fresh.delivery!==quote.delivery||fresh.days!==quote.days){quote=fresh;throw Error('Delivery changed. Review your updated total and place your order again.')}\n        const requestId=crypto.randomUUID().replaceAll('-','');\n        const order={...a,uid,items:lines,subtotal:subtotal(),delivery:quote.delivery,total:subtotal()+quote.delivery,days:quote.days,method,live:control.live===true,createdAt:serverTimestamp()};\n        await setDoc(doc(db,'checkout_requests',requestId),order);saveDraft({requestId,address:a,items:lines,quote,live:order.live,method});location.assign(checkoutURL('/payment.html',direct));\n      }catch(err){message.textContent=err.message}finally{busy=false;button.disabled=false;button.textContent='Place Your Order';progress.inert=false;drawSummary()}\n    },'action primary');\n    steps.append(e('h2','Review your order'),e('p',[a.name,a.street,a.area,a.city,a.state,a.pin].join(', ')),e('p',a.phone+' · '+a.email),e('p',method==='upi'?'Pay by UPI':'Bank transfer'),e('p',settings.control.live?'Submit payment proof after placing your order.':'Test checkout — do not send money.'),button,message)\n  }\n  go(0);drawSummary();if(inputs.pin.value)checkPin();\n}\n"

def change(src,old,new):
    if src.count(old)!=1:raise ValueError('Existing checkout changed: '+old[:70])
    return src.replace(old,new,1)

def patch(src):
    start=src.index('function checkoutPage(products,db)')
    end=src.index('// STYVOA_OCR_V1',start)
    src=src[:start]+FLOW+'\n'+src[end:]
    src=change(src,"else if(location.pathname==='/checkout.html')checkoutPage(products,db);","else if(location.pathname==='/checkout.html'){checkoutAuth=getAuth(firebaseApp);checkoutPage(products,db);}")
    src=change(src,"action('Proceed to Checkout'","action('Proceed to Buy'")
    src=change(src,"qr.style.cssText='width:200px","qr.style.cssText='width:320px")
    src=change(src,"box.append(out,note);show(null,'');","const check=action('Check PIN',()=>{clearTimeout(timer);update()},'action primary');box.append(check,out,note);show(null,'');")
    src=src.replace("note.textContent='Enter PIN for exact coverage and charges.'","note.textContent='Enter a valid six-digit Indian PIN.'")
    src=src.replace("'Estimated delivery: '+q.days+' days'","deliveryLabel(q.days)")
    src=src.replace("'Estimated delivery: '+(quote.days===7?'3–7':String(quote.days))+' days (courier confirmation required)'","deliveryLabel(quote.days)")
    return "function deliveryLabel(days){return 'Delivery by '+new Date(Date.now()+days*86400000).toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'Asia/Kolkata'})}\n"+src

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):return get(SITE+p+'?v='+old.split('/')[-1]).decode()
    src=read('/storefront.js')
    if 'function deliveryLabel(days)' not in src:changes['/storefront.js']=patch(src).encode()
    for p,label in [('/checkout.html','Guest checkout'),('/payment.html','Review order &amp; payment'),('/cart.html','Your cart')]:
        page=read(p);out=page.replace('Loading product catalog…',label).replace('India only · Standard delivery 3–7 days','India delivery · Check your PIN for a delivery date')
        if p=='/checkout.html':
            out=re.sub(r'<script[^>]*src="/easy-delivery-v1\.js"[^>]*></script>','',out)
            if 'id="checkout-layout-v3"' not in out:out=out.replace('</head>','<style id="checkout-layout-v3">#app nav{display:flex;flex-wrap:wrap;gap:.5rem}#app .cart-summary label{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:.6rem 0}#app select{padding:.4rem}#app .cart-layout section button{margin:.3rem}#app [aria-current=step]{opacity:1;border:2px solid #315b46}@media(min-width:760px){#app aside.cart-summary{position:sticky;top:1rem}}button:disabled[aria-busy=true]::after{content:" …"}</style></head>',1)
        if page!=out:changes[p]=out.encode()
    if not changes:print('THREE STEP CHECKOUT ALREADY LIVE');return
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
        {"message":"Publish three-step guest checkout with manual payment"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("THREE STEP MANUAL CHECKOUT LIVE")

if __name__=="__main__": publish()

