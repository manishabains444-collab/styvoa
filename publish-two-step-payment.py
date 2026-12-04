"""Simplify existing member checkout and display verified payment outcome."""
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








DATA=json.loads("{\"checkoutChanges\":[[\"const names=['Delivery address','Payment method','Review & place order'];\",\"const names=['Delivery address','Payment'];\"],[\"if(!control)throw Error('Payment settings unavailable.');await saveNewAddress();settings={control,upi,bank};go(1)\",\"if(!control)throw Error('Payment settings unavailable.');await saveNewAddress();if((checkoutAuth.currentUser&&!checkoutAuth.currentUser.isAnonymous?checkoutAuth.currentUser.uid:'')!==memberUID)throw Error('Your account changed. Reload checkout.');saveDraft({address:values(),items:lines,quote,live:control.live===true,ownerUID:memberUID});location.assign(checkoutURL('/payment.html',direct))\"],[\"Continue to payment method\",\"Continue to payment\"],[\"form.append(check,status,next);check.style.minHeight='48px';\",\"form.append(status,next);\"],[\"if(old?.requestId&&!old.complete){\",\"if(old?.requestId&&!old.complete&&(old.ownerUID===undefined||old.ownerUID===(checkoutAuth?.currentUser&&!checkoutAuth.currentUser.isAnonymous?checkoutAuth.currentUser.uid:''))){\"],[\"  app.replaceChildren(e('h1','Checkout'));\",\"  if(checkoutAuth)await checkoutAuth.authStateReady();\\n  app.replaceChildren(e('h1','Checkout'));\"]],\"replacement\":\"  function go(n){step=0;progress.replaceChildren();const first=action('1. Delivery address',()=>{});first.disabled=true;first.setAttribute('aria-current','step');const second=action('2. Payment',()=>{});second.disabled=true;progress.append(first,second);steps.replaceChildren(form)}\\n\",\"payChanges\":[[\"app.replaceChildren(e('h1','Review order & payment'),\",\"app.replaceChildren(e('h1','Payment'),\"],[\"if(draft.complete){app.append(e('h2','Order request received'),e('p','Reference: '+draft.requestId),e('p',draft.live?'We will confirm your payment on WhatsApp within 24 hours after checking the actual receipt.':'Test submission received. No payment taken.'));return}\",\"if(draft.complete){await styvoaPaymentResult(db,draft,direct);return}\"],[\"const control=await readConfig(db,'control');if(!control)\",\"await checkoutAuth.authStateReady();if(draft.ownerUID!==undefined&&draft.ownerUID!==(checkoutAuth.currentUser&&!checkoutAuth.currentUser.isAnonymous?checkoutAuth.currentUser.uid:'')){app.append(e('p','This checkout belongs to another account. Return to delivery details.'));return}const control=await readConfig(db,'control');if(!control)\"],[\"saveDraft({requestId:draft.requestId,live:draft.live,complete:true,items});app.replaceChildren(e('h1','Order received'),e('p','Reference: '+draft.requestId),e('p',draft.live?'We will confirm your payment on WhatsApp within 24 hours after checking the actual receipt.':'Test submission received. No payment taken.'),linkTo('Continue shopping','/shop.html'))\",\"draft.complete=true;saveDraft(draft);await styvoaPaymentResult(db,draft,direct)\"]],\"statusFn\":\"\\n// STYVOA_VERIFIED_PAYMENT_RESULT_V1\\nasync function styvoaPaymentResult(db,draft,direct){\\n  document.title='Order status | Styvoa';\\n  app.replaceChildren(e('h1','Checking payment status…'));\\n  const panel=e('section',undefined,'payment-detail'),heading=e('h2','Payment under verification'),note=e('p'),refresh=action('Refresh payment status',()=>void load(),'action primary');\\n  app.append(panel);panel.append(heading,e('p','Order reference: '+draft.requestId),note,refresh,linkTo('My orders','/account.html#orders','action'),linkTo('Continue shopping','/shop.html','action'));\\n  async function load(){\\n    refresh.disabled=true;\\n    try{\\n      await checkoutAuth.authStateReady();\\n      const u=checkoutAuth.currentUser;\\n      if(!u)throw Error('Sign in with the account used for this order.');\\n      const snap=await getDocFromServer(doc(db,'checkout_requests',draft.requestId));\\n      if(!snap.exists()||snap.data().uid!==u.uid||checkoutAuth.currentUser?.uid!==u.uid)throw Error('Order is unavailable for this account.');\\n      const r=snap.data();\\n      if(r.live!==true){heading.textContent='Test payment submitted';note.textContent='No real payment was taken.'}\\n      else if(r.paymentStatus==='Verified'){heading.textContent='Payment successful';note.textContent=['Cancelled','Declined','Failed'].includes(r.orderStatus)?'Payment verified. Order status: '+r.orderStatus+'. Contact support about the order.':'Your payment is verified. Order status: '+(r.orderStatus||'Pending confirmation')+'.'}\\n      else if(r.paymentStatus==='Failed'||r.orderStatus==='Failed'){heading.textContent='Order failed';note.textContent='The order was marked failed. Contact support if money was debited. Do not pay twice.'}\\n      else if(['Cancelled','Declined'].includes(r.orderStatus)){heading.textContent='Order '+r.orderStatus.toLowerCase();note.textContent='Contact support if you have already transferred money.'}\\n      else{heading.textContent='Payment under verification';note.textContent='Payment proof received. We will confirm on WhatsApp within 24 hours. Do not pay again.'}\\n    }catch(err){heading.textContent='Payment status unavailable';note.textContent='Refresh to check again. Do not make another payment while the result is unknown.'}\\n    finally{refresh.disabled=false}\\n  }\\n  await load();\\n}\\n\"}")

def patch(src,kind):
    if kind=='checkout':
        if 'STYVOA_MEMBER_ADDRESS_CHECKOUT_V1' not in src:
            raise RuntimeError('Install the saved address checkout update first.')
        start=src.index('async function checkoutPage(products,db)')
        end=src.index('// STYVOA_OCR_V1',start)
        segment=src[start:end]
        if 'STYVOA_TWO_STEP_V1' in segment:return src
        if 'styPayuBegin' in segment:raise RuntimeError('Gateway checkout differs; review integration before deployment.')
        for a,b in DATA['checkoutChanges']:
            if a not in segment:raise RuntimeError('Checkout changed: '+a[:80])
            segment=segment.replace(a,b)
        i=segment.index('  function go(n){')
        j=segment.index('  go(0);drawSummary();',i)
        segment=segment[:i]+'  // STYVOA_TWO_STEP_V1\n'+DATA['replacement']+segment[j:]
        return src[:start]+segment+src[end:]
    if 'STYVOA_VERIFIED_PAYMENT_RESULT_V1' in src:return src
    if 'styPayuBegin' in src:raise RuntimeError('Gateway checkout differs; review integration before deployment.')
    start=src.index('async function paymentPage(')
    end=src.index('function cartPage(',start)
    segment=src[start:end]
    for a,b in DATA['payChanges']:
        if segment.count(a)!=1:raise RuntimeError('Payment code changed: '+a[:80])
        segment=segment.replace(a,b,1)
    return src[:start]+DATA['statusFn']+segment+src[end:]

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old);changes={}
    def read(p):return get(SITE+p+'?version='+old.split('/')[-1]).decode()
    for kind in ('checkout','payment'):
        pagepath='/'+kind+'.html'
        page=read(pagepath)
        pattern=r'(<script\b[^>]*\bsrc=["\'])(/?storefront(?:[-.][\w-]+)?\.js)(?:\?[^"\']*)?(["\'])'
        refs=list(re.finditer(pattern,page,re.I))
        if len(refs)!=1:raise RuntimeError('Cannot identify '+kind+' module.')
        path='/'+refs[0][2].lstrip('/')
        if path not in paths:raise RuntimeError('Missing live '+kind+' module.')
        src=read(path);updated=patch(src,kind)
        if updated==src:continue
        asset='/storefront-two-step-'+kind+'-'+hashlib.sha256(updated.encode()).hexdigest()[:16]+'.js'
        page=re.sub(pattern,lambda m:m[1]+asset+m[3],page,count=1,flags=re.I)
        changes[pagepath]=page.encode();changes[asset]=updated.encode()
    if not changes:print('TWO STEP PAYMENT ALREADY LIVE');return
    packed={p:gzip.compress(value,mtime=0) for p,value in changes.items()}
    hashes={p:hashlib.sha256(v).hexdigest() for p,v in packed.items()}
    config=api(old).get('config',{})
    version=api('sites/styvoa/versions','POST',{'config':config})['name']
    expected={**paths,**hashes}
    chunks=list(expected.items())
    uploads={hashes[p]:data for p,data in packed.items()}
    for offset in range(0,len(chunks),500):
        result=api(version+':populateFiles','POST',{'files':dict(chunks[offset:offset+500])})
        for digest in result.get('uploadRequiredHashes',[]):
            req=Request(result['uploadUrl']+'/'+digest,data=uploads[digest],headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream'})
            with urlopen(req,timeout=90) as response:response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if file_map(version)!=expected or current()!=old:raise RuntimeError('Live version or file list changed. No release published.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Two step checkout with verified payment outcome'})
    for p,data in changes.items():
        if get(SITE+quote(p)+'?verify='+str(time.time_ns()))!=data:raise RuntimeError('Published; verification pending for '+p)
    print('TWO STEP PAYMENT LIVE')

if __name__=='__main__':publish()
