from html import unescape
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

CLIENT='const base=\'__WORKER_ORIGIN__\';\nexport async function api(path,body={},token){\n const r=await fetch(base+path,{method:\'POST\',headers:{\'Content-Type\':\'application/json\',...(token?{Authorization:\'Bearer \'+token}:{})},body:JSON.stringify(body),signal:AbortSignal.timeout(12000)});\n const data=await r.json();if(!r.ok)throw Error(data.error||\'Payment service unavailable.\');return data;\n}\nexport async function pay(body){\n const fingerprint=JSON.stringify(body),key=\'styvoa.payu.attempt\';\n let prior;try{prior=JSON.parse(sessionStorage.getItem(key))}catch{}\n const attempt=prior?.fingerprint===fingerprint?prior.id:crypto.randomUUID().replaceAll(\'-\',\'\');\n sessionStorage.setItem(key,JSON.stringify({fingerprint,id:attempt}));\n const data=await api(\'/_begin\',{...body,attempt});\n if(![\'https://test.payu.in/_payment\',\'https://secure.payu.in/_payment\'].includes(data.action))throw Error(\'Invalid payment destination.\');\n sessionStorage.setItem(\'styvoa.last.number\',data.number);sessionStorage.setItem(\'styvoa.last.phone\',body.address?.phone||body.phone);\n const f=document.createElement(\'form\');f.method=\'post\';f.action=data.action;\n for(const [name,value] of Object.entries(data.fields)){const input=document.createElement(\'input\');input.type=\'hidden\';input.name=name;input.value=value;f.append(input)}\n document.body.append(f);f.submit();\n}\nfunction el(tag,text){const n=document.createElement(tag);n.textContent=text||\'\';return n}\nexport function adminSettings(parent,auth){\n const form=el(\'form\');form.innerHTML=\'<h3>PayU Hosted Checkout</h3><label>Environment <select name="mode"><option value="test">Test</option><option value="live">Live</option></select></label><label>Merchant Key <input name="merchant" required autocomplete="off"></label><label>Merchant Salt <input name="salt" type="password" required autocomplete="new-password"></label><button>Save PayU settings</button> <button type="button">Use manual payments</button><p role="status"></p>\';\n const msg=form.querySelector(\'p\'),buttons=[...form.querySelectorAll(\'button\')];\n async function save(enabled){buttons.forEach(b=>b.disabled=true);try{const mode=form.elements.mode.value;await api(\'/_settings\',enabled?{enabled,mode,key:form.elements.merchant.value,salt:form.elements.salt.value}:{enabled},await auth.currentUser.getIdToken());form.reset();msg.textContent=enabled?\'PayU enabled in \'+mode+\' mode.\':\'Manual payments enabled.\'}catch(e){msg.textContent=e.message}finally{buttons.forEach(b=>b.disabled=false)}}\n form.onsubmit=e=>{e.preventDefault();save(true)};buttons[1].onclick=()=>save(false);parent.append(form);\n api(\'/_methods\').then(x=>msg.textContent=x.enabled?\'Current mode: \'+x.mode:\'Manual payments enabled.\').catch(e=>msg.textContent=e.message)\n}\nexport function designLink(id,auth,parent){\n const button=el(\'button\',\'Create design payment link\'),out=el(\'input\');button.type=\'button\';out.readOnly=true;out.hidden=true;out.setAttribute(\'aria-label\',\'Design payment link\');parent.append(button,out);\n button.onclick=async()=>{button.disabled=true;try{const d=await api(\'/_designLink\',{id},await auth.currentUser.getIdToken());out.value=d.url;out.hidden=false;out.select();try{await navigator.clipboard.writeText(d.url);button.textContent=\'Link copied\'}catch{button.textContent=\'Copy the selected link\'}}catch(e){button.textContent=e.message}finally{button.disabled=false}};\n}\nexport async function design(){\n const token=location.hash.slice(5),root=document.querySelector(\'main\');root.replaceChildren(el(\'h1\',\'Approved design payment\'));const status=el(\'p\');root.append(status);\n try{const [d,m]=await Promise.all([api(\'/_design\',{token}),api(\'/_methods\')]);root.append(el(\'h2\',d.service),el(\'p\',\'Design fee: ₹\'+(d.total/100).toFixed(2)));\n if(!m.enabled){status.textContent=\'Contact Styvoa to arrange manual payment for this approved design.\';return}\n const f=el(\'form\');f.innerHTML=\'<label>Full name <input name="customer" autocomplete="name" required></label><label>Email <input name="email" type="email" autocomplete="email" required></label><label>WhatsApp number <input name="phone" autocomplete="tel-national" inputmode="numeric" pattern="[6-9][0-9]{9}" required></label><button>Continue to PayU</button>\';root.append(f);f.onsubmit=async e=>{e.preventDefault();const b=f.querySelector(\'button\');b.disabled=true;try{await pay({designToken:token,name:f.elements.customer.value.trim(),email:f.elements.email.value.trim(),phone:f.elements.phone.value.trim()})}catch(err){status.textContent=err.message}finally{b.disabled=false}}\n }catch(e){status.textContent=e.message}\n}\nexport function tracking(){\n const f=document.querySelector(\'#tracking-form\'),out=document.querySelector(\'#result\');\n f.elements.number.value=location.hash.slice(1)||sessionStorage.getItem(\'styvoa.last.number\')||\'\';f.elements.phone.value=sessionStorage.getItem(\'styvoa.last.phone\')||\'\';\n async function load(){out.replaceChildren(el(\'p\',\'Checking order…\'));try{const number=f.elements.number.value.trim().toUpperCase(),phone=f.elements.phone.value.trim(),d=await api(\'/_track\',{number,phone});const receipt=(d.test?\'TEST · \':\'\')+\'Styvoa \'+number+\' · ₹\'+(d.total/100).toFixed(2)+\' · \'+d.state+\' · Payment: \'+d.payment;\n const copy=el(\'button\',\'Copy order number\');copy.onclick=()=>navigator.clipboard.writeText(number).then(()=>{copy.textContent=\'Copied\'}).catch(()=>{copy.textContent=number});\n const wa=el(\'a\',\'Share receipt on WhatsApp\');wa.href=\'https://wa.me/?text=\'+encodeURIComponent(receipt);wa.rel=\'noopener noreferrer\';out.replaceChildren(el(\'h2\',d.payment===\'Verified\'||d.payment===\'paid\'?\'Payment confirmed\':\'Order status\'),el(\'p\',receipt),copy,wa);\n if(d.eta)out.append(el(\'p\',\'Delivery by \'+new Date(d.eta+\'T12:00:00Z\').toLocaleDateString(\'en-IN\',{month:\'short\',day:\'numeric\'})));\n if(d.state===\'failed\'||d.state===\'paid\'||d.payment===\'Verified\')sessionStorage.removeItem(\'styvoa.payu.attempt\');\n }catch(e){out.textContent=e.message}}\n f.onsubmit=e=>{e.preventDefault();load()};if(f.elements.number.value&&f.elements.phone.value&&f.checkValidity())load()\n}\n'
STATUS='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>Track your order | Styvoa</title><style>*{box-sizing:border-box}body{font:16px/1.5 system-ui;background:#f8f6ef;color:#19352e;margin:auto;max-width:650px;padding:24px}main{background:white;padding:24px;border-radius:14px}label,input{display:block;width:100%;margin:.5rem 0}input,button{font:inherit;padding:.7rem}button,a{margin-right:1rem}</style><header><a href="/">Styvoa</a></header><main><h1>Track your order</h1><form id="tracking-form"><label>Order number<input name="number" required placeholder="STY-XXXXXXXX" maxlength="12"></label><label>WhatsApp number used at checkout<input name="phone" required type="tel" pattern="[6-9][0-9]{9}" inputmode="numeric"></label><button>Track order</button></form><section id="result" aria-live="polite"></section></main><script type="module" src="/track-payu.js"></script></html>\n'
def customize(src):
    if 'styPayuBegin' in src:return src
    if 'function deliveryLabel(days)' not in src:src=patch(src)
    def sub(a,b):
        nonlocal src
        src=change(src,a,b)
    src="import {api as styPayuApi,pay as styPayuBegin} from '/payu-client.js';\n"+src
    sub("settings={control,upi,bank};go(1)","settings={control,upi,bank,payu:await styPayuApi('/_methods').catch(()=>({enabled:false}))};go(1)")
    sub("for(const [id,label] of [['upi','Pay by UPI'],['bank','Bank transfer']])","if(settings.payu.enabled){steps.append(action(settings.payu.mode==='test'?'PayU test checkout':'Pay with PayU',()=>{method='payu';go(2)},'action primary'));return} for(const [id,label] of [['upi','Pay by UPI'],['bank','Bank transfer']])")
    sub("const [fresh,control,configured,uid]","if(method==='payu'){await styPayuBegin({items:lines,address:a,total:subtotal()+quote.delivery});return} const [fresh,control,configured,uid]")
    sub("e('p',method==='upi'?'Pay by UPI':'Bank transfer')","e('p',method==='payu'?'PayU Hosted Checkout':method==='upi'?'Pay by UPI':'Bank transfer')")
    sub("e('p',settings.control.live?'Submit payment proof after placing your order.'","e('p',method==='payu'?(settings.payu.mode==='test'?'Test payment — no live order.':'Continue securely on PayU after placing your order.'):settings.control.live?'Submit payment proof after placing your order.'")
    sub("b.disabled=i>=n;","if(i<n)b.textContent+=' · Edit';b.disabled=i>=n;")
    sub("const form=e('form'),l=e('label','Transaction ID / UTR *')","styPayuApi('/_manual',{id:draft.requestId,phone:draft.address.phone}).then(({number})=>{draft.number=number;saveDraft(draft);detail.querySelector('p').textContent='Order number: '+number;notice.textContent='Order number: '+number;field('Copy order number',number);sessionStorage.setItem('styvoa.last.number',number);sessionStorage.setItem('styvoa.last.phone',draft.address.phone)}).catch(()=>{});const form=e('form'),l=e('label','Transaction ID / UTR *')")
    sub("saveDraft({requestId:draft.requestId,live:draft.live,complete:true,items});","saveDraft({...draft,complete:true,items});")
    src=src.replace("e('p','Reference: '+draft.requestId)","e('p','Order number: '+(draft.number||draft.requestId)),linkTo('Track order & receipt','/order-status.html'+(draft.number?'#'+draft.number:''))")
    src=src.replace('next.disabled=true;next.textContent=',"next.disabled=true;next.setAttribute('aria-busy','true');next.textContent=").replace('next.disabled=false;next.textContent=',"next.disabled=false;next.removeAttribute('aria-busy');next.textContent=").replace('button.disabled=true;button.textContent=',"button.disabled=true;button.setAttribute('aria-busy','true');button.textContent=").replace('button.disabled=false;button.textContent=',"button.disabled=false;button.removeAttribute('aria-busy');button.textContent=")
    src=src.replace("await styPayuBegin({items:lines,address:a,total:subtotal()+quote.delivery})","await styPayuBegin({items:lines,address:a,total:subtotal()+quote.delivery,sendReceipt:receipt.checked})")
    src=src.replace("const a=values(),message=e('p');","const receipt=e('input');receipt.type='checkbox';const receiptLabel=e('label','Send my receipt on WhatsApp');receiptLabel.prepend(receipt);const a=values(),message=e('p');")
    src=src.replace("button,message)","...(method==='payu'?[receiptLabel]:[]),button,message)")
    return src

def pages(read,worker):
    changes={}
    def put(p,s):
        if read(p)!=s:changes[p]=s.encode()
    put('/storefront.js',customize(read('/storefront.js')))
    put('/payu-client.js',CLIENT.replace('__WORKER_ORIGIN__',worker))
    put('/order-status.html',STATUS)
    put('/track-payu.js',"import {tracking} from '/payu-client.js'; tracking();")
    put('/design-entry.js',"if(location.hash.startsWith('#pay=')){const {design}=await import('/payu-client.js');await design()}else{await import('/design-payment.js')}")
    preview="(()=>{\n const root=document.querySelector('#app');\n if(!root||root.querySelector('.card')||root.children.length>1)return;\n try{\n const params=new URLSearchParams(location.search),route=location.pathname;\n const cart=JSON.parse(localStorage.getItem('styvoa.cart.v1')||'[]'),direct=params.get('buy');\n const rows=route==='/product.html'?[{id:params.get('id'),qty:1}]:direct?[{id:direct,qty:Number(params.get('qty'))||1}]:cart;\n const data=JSON.parse(document.getElementById('sty-checkout-preview-data').textContent);\n const section=document.createElement('section'),title=document.createElement('h1');title.textContent=({'/product.html':'Product details','/checkout.html':'Guest checkout','/cart.html':'Your cart','/payment.html':'Order & payment'})[route];section.append(title);\n for(const row of rows.slice(0,5)){const p=data[row.id];if(!p)continue;const item=document.createElement('div'),photo=document.createElement('img'),name=document.createElement('span');photo.width=72;photo.height=72;photo.alt='';photo.src=p.photo;name.textContent=p.name+' × '+row.qty;item.append(photo,name);section.append(item)}\n const note=document.createElement('p');note.setAttribute('role','status');note.textContent='Checking current availability and prices…';section.append(note);root.replaceChildren(section);\n }catch{}\n})();\n"
    catalog=read('/shop.html')
    tiles=re.findall(r'<a class="card"[^>]*href="/product\.html\?id=([A-Za-z0-9_-]+)"[^>]*>\s*<img[^>]*src="(/catalog-thumbs/[^"]+)"[^>]*>.*?<h2>(.*?)</h2>',catalog,re.S)
    snapshot=json.dumps({i:{'photo':img,'name':unescape(re.sub('<[^>]+>','',name))} for i,img,name in tiles},ensure_ascii=True).replace('<','\\u003c')
    put('/checkout-preview.js',preview)
    for p in ['/admin.html','/checkout.html','/cart.html','/payment.html','/shipping.html','/design-payment.html','/product.html']:
        page=read(p)
        if not page:continue
        page=page.replace("connect-src 'self' ","connect-src 'self' "+worker+" ",1) if worker not in page else page
        if p in ['/checkout.html','/design-payment.html']:page=page.replace("form-action 'none'","form-action https://test.payu.in https://secure.payu.in")
        if p=='/admin.html' and 'payuSettings(' not in page:
            page=change(page,'const auth=getAuth(app)',"import {adminSettings as payuSettings,designLink} from '/payu-client.js';const auth=getAuth(app)")
            page=change(page,"const policy=d.settings.find(x=>x.id==='delivery_policy'),deliveryReady=","payuSettings(p,auth);const policy=d.settings.find(x=>x.id==='delivery_policy'),deliveryReady=")
            page=change(page,"actions(btn('View / update',()=>open(r)),r.uid","actions((()=>{const box=E('span');if(r.designPaymentStatus==='Approved')designLink(r.id,auth,box);return box})(),btn('View / update',()=>open(r)),r.uid")
            page=page.replace("r.uid&&r.service!=='Product Request'&&r.status==='Received'&&!r.designPaymentStatus","r.service!=='Product Request'&&r.status==='Received'&&!r.designPaymentStatus")
            page=page.replace("r.method==='upi'?'UPI':'Bank transfer'","r.method==='payu'?'PayU':r.method==='upi'?'UPI':'Bank transfer'")
        if p=='/design-payment.html':page=page.replace('src="/design-payment.js"','src="/design-entry.js"')
        if p=='/checkout.html':page=re.sub(r'<script[^>]*src="/easy-delivery-v1\.js"[^>]*></script>','',page)
        if p in ['/checkout.html','/cart.html','/product.html','/payment.html']:
            if 'id="sty-checkout-preview-data"' not in page:
                page=page.replace('</main>','</main><script type="application/json" id="sty-checkout-preview-data">'+snapshot+'</script><script src="/checkout-preview.js"></script>',1)
            label={'/checkout.html':'Guest checkout','/cart.html':'Your cart','/product.html':'Product details','/payment.html':'Order &amp; payment'}[p]
            page=page.replace('Loading product catalog…',label).replace('India only · Standard delivery 3–7 days','India delivery · Check your PIN for a delivery date')
            if 'id="payu-loading"' not in page:page=page.replace('</head>','<style id="payu-loading">#app button:disabled[aria-busy=true]::after{content:"";display:inline-block;width:.8em;height:.8em;margin-left:.5em;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:styspin 1s linear infinite}@keyframes styspin{to{transform:rotate(1turn)}}@media(min-width:760px){#app aside.cart-summary{position:sticky;top:.75rem}}</style></head>',1)
        if p=='/shipping.html' and 'href="/order-status.html"' not in page:page=page.replace('</main>','<p><a href="/order-status.html">Track with order number and WhatsApp number</a></p></main>',1)
        put(p,page)
    return changes

def publish():
    global token
    import sys
    worker=sys.argv[1].rstrip('/') if len(sys.argv)==2 else ''
    if not re.fullmatch(r'https://styvoa-payments\.[a-z0-9-]+\.workers\.dev',worker):raise ValueError('Supply your deployed styvoa-payments Worker HTTPS URL.')
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);memo={}
    def read(p):
        if p not in paths:return ''
        if p not in memo:memo[p]=get(SITE+p+'?release='+old.split('/')[-1]).decode()
        return memo[p]
    changes=pages(read,worker)
    if not changes:print('PAYU CHECKOUT ALREADY DEPLOYED');return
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
    print("PAYU CHECKOUT DEPLOYED")

if __name__=="__main__": publish()


