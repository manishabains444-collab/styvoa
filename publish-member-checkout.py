"""Connect checkout to the existing signed-in customer address book."""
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








CHANGES=json.loads("[[\"  app.replaceChildren(e('h1','Guest checkout'));\",\"  app.replaceChildren(e('h1','Checkout'));\"],[\"  const progress=e('nav'),layout=\",\"  // STYVOA_MEMBER_ADDRESS_CHECKOUT_V1\\n  if(checkoutAuth)await checkoutAuth.authStateReady();\\n  const initialUser=checkoutAuth?.currentUser||null;\\n  const member=initialUser&&!initialUser.isAnonymous?initialUser:null;\\n  const memberUID=member?.uid||'';\\n  const addressBook=member?collection(db,'customer_accounts',member.uid,'addresses'):null;\\n  const addressKeys=['name','phone','street','area','city','state','pin'];\\n  let addressRows=[],memberProfile={},addressLoadError=false;\\n  app.replaceChildren(e('h1',member?'Checkout':'Guest checkout'));\\n  if(member){\\n    const result=await Promise.allSettled([getDocsFromServer(addressBook),getDocFromServer(doc(db,'customer_profiles',member.uid))]);\\n    if(checkoutAuth.currentUser?.uid!==member.uid){location.reload();return}\\n    if(result[0].status==='fulfilled')addressRows=result[0].value.docs.map(d=>({id:d.id,data:d.data()}));\\n    else addressLoadError=true;\\n    if(result[1].status==='fulfilled'&&result[1].value.exists())memberProfile=result[1].value.data();\\n  }\\n  if(checkoutAuth)checkoutAuth.onAuthStateChanged(u=>{\\n    if((u&&!u.isAnonymous?u.uid:'')!==memberUID)location.reload();\\n  });\\n  const progress=e('nav'),layout=\"],[\"const key='styvoa.delivery.address';\",\"const key='styvoa.delivery.address.'+(memberUID||'guest');\"],[\"const saved={...old?.address,...stored()};\",\"const saved=stored();\"],[\"(k==='pin'&&sessionStorage.getItem('styvoa.cart.delivery-pin'))||saved[k]||''\",\"(!member&&k==='pin'&&sessionStorage.getItem('styvoa.cart.delivery-pin'))||saved[k]||''\"],[\"  const check=action('Check PIN'\",\"  const addressChoice=e('section'),choices=e('div'),saveLabel=e('label'),saveAddress=e('input');\\n  addressChoice.className='sty-checkout-address-choice';\\n  saveAddress.type='checkbox';saveAddress.checked=true;\\n  saveLabel.className='sty-checkout-save-address';saveLabel.append(saveAddress,document.createTextNode(' Save this address to My Account'));\\n  let selectedAddress=null;\\n  const defaultContact={name:[memberProfile.firstName,memberProfile.lastName].filter(Boolean).join(' ')||member?.displayName||'',phone:memberProfile.mobile||'',email:member?.email||''};\\n  function applyAddress(data){\\n    for(const [k,input] of Object.entries(inputs))input.value=String(data[k]??'');\\n    ++seq;quote=null;quotedPin='';status.textContent='';drawSummary();\\n    if(/^[1-9][0-9]{5}$/.test(inputs.pin.value))void checkPin();\\n  }\\n  function chooseAddress(row,restore=false){\\n    if(busy)return;\\n    selectedAddress=row;\\n    if(row){\\n      applyAddress({...defaultContact,...row.data,email:member.email||defaultContact.email});\\n      const valid=Object.values(inputs).every(input=>input.checkValidity());\\n      grid.hidden=valid;saveLabel.hidden=valid;saveAddress.checked=!valid;\\n      if(!valid)status.textContent='Complete the missing details for this address.';\\n    }else{\\n      grid.hidden=false;saveLabel.hidden=false;saveAddress.checked=true;\\n      applyAddress({...defaultContact,...(restore?saved:{})});\\n    }\\n    renderAddresses();\\n  }\\n  function renderAddresses(){\\n    choices.replaceChildren();\\n    for(const row of addressRows){\\n      const card=e('label'),radio=e('input'),body=e('span');\\n      card.className='sty-address-option';radio.type='radio';radio.name='sty-saved-address';radio.checked=selectedAddress?.id===row.id;\\n      radio.onchange=()=>chooseAddress(row);\\n      body.append(e('strong',String(row.data.name||'Saved address')),e('span',addressKeys.filter(k=>!['name','phone'].includes(k)).map(k=>row.data[k]).filter(Boolean).join(', ')),e('span',String(row.data.phone||'')));\\n      card.append(radio,body);choices.append(card);\\n    }\\n    const card=e('label'),radio=e('input');card.className='sty-address-option';radio.type='radio';radio.name='sty-saved-address';radio.checked=!selectedAddress;radio.onchange=()=>chooseAddress(null);\\n    card.append(radio,e('strong','Add a new address'));choices.append(card);\\n  }\\n  if(member){\\n    addressChoice.append(e('h2','Choose a delivery address'));\\n    if(addressLoadError)addressChoice.append(e('p','Saved addresses could not be loaded. Refresh to retry, or add a new address.','muted'));\\n    else if(!addressRows.length)addressChoice.append(e('p','No saved addresses yet. Add your delivery address below.','muted'));\\n    addressChoice.append(choices);form.prepend(addressChoice);form.append(saveLabel);\\n  }\\n  async function saveNewAddress(){\\n    if(!member||saveLabel.hidden||!saveAddress.checked)return;\\n    if(checkoutAuth.currentUser?.uid!==member.uid)throw Error('Your account changed. Reload checkout.');\\n    const a=values(),data=Object.fromEntries(addressKeys.map(k=>[k,a[k]]));\\n    if(addressRows.some(r=>addressKeys.every(k=>String(r.data[k]||'')===data[k])))return;\\n    const ref=doc(addressBook);\\n    await setDoc(ref,{...data,updatedAt:serverTimestamp()});\\n    addressRows.push({id:ref.id,data});\\n  }\\n  const check=action('Check PIN'\"],[\"ev.preventDefault();if(busy)return;busy=true;next.disabled=true;next.textContent='Checking…';\",\"ev.preventDefault();if(busy)return;busy=true;form.inert=true;next.disabled=true;next.textContent='Checking…';\"],[\"if(!control)throw Error('Payment settings unavailable.');settings={control,upi,bank};go(1)\",\"if(!control)throw Error('Payment settings unavailable.');await saveNewAddress();settings={control,upi,bank};go(1)\"],[\"finally{busy=false;next.disabled=false;next.textContent='Continue to payment method';drawSummary()}\",\"finally{busy=false;form.inert=false;next.disabled=false;next.textContent='Continue to payment method';drawSummary()}\"],[\"go(0);drawSummary();if(inputs.pin.value)checkPin();\",\"go(0);drawSummary();if(member){chooseAddress(addressRows[0]||null,true)}else if(inputs.pin.value)checkPin();\"]]")
CSS="<style id=\"sty-member-checkout-v1\">.sty-checkout-address-choice{margin:0 0 1rem}.sty-checkout-address-choice h2{font-size:1.25rem;margin:.3rem 0 .8rem}.sty-address-option{display:flex!important;align-items:flex-start;gap:10px;border:1px solid #d4ddd6;border-radius:8px;padding:12px;margin:8px 0;cursor:pointer;background:#fff}.sty-address-option:has(input:checked){border:2px solid #315b46;background:#f1f7f3;padding:11px}.sty-address-option input,.sty-checkout-save-address input{width:auto!important;min-width:16px;margin:4px 0!important;flex:none;accent-color:#315b46}.sty-address-option span{display:block;overflow-wrap:anywhere}.sty-checkout-save-address{display:flex;gap:8px;align-items:center;margin:10px 0}.sty-checkout-save-address[hidden],.delivery-grid[hidden]{display:none!important}</style>"

def patch(src):
    start=src.index('async function checkoutPage(products,db)')
    end=src.index('// STYVOA_OCR_V1',start)
    segment=src[start:end]
    if 'STYVOA_MEMBER_ADDRESS_CHECKOUT_V1' in segment:
        return src
    for a,b in CHANGES:
        if segment.count(a)!=1:
            raise RuntimeError('Unexpected live checkout: '+a[:90]+'; no release published.')
        segment=segment.replace(a,b,1)
    return src[:start]+segment+src[end:]

def publish():
    global token
    token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    old=current();paths=file_map(old)
    def read(path):
        return get(SITE+path+'?version='+old.split('/')[-1]).decode()
    page=read('/checkout.html')
    refs=re.findall(r'<script\b[^>]*\bsrc=["\'](/?storefront(?:[-.][\w-]+)?\.js)(?:\?[^"\']*)?["\']',page,re.I)
    if len(refs)!=1:
        raise RuntimeError('Cannot identify checkout module; no release published.')
    path='/'+refs[0].lstrip('/')
    if path not in paths:
        raise RuntimeError('Checkout module missing in live release.')
    src=read(path);updated=patch(src)
    if updated==src:
        print('MEMBER CHECKOUT ALREADY LIVE');return
    if "checkoutAuth=getAuth(firebaseApp);checkoutPage(products,db)" not in updated:
        raise RuntimeError('Checkout authentication initialization differs; no release published.')
    asset='/storefront-member-checkout-'+hashlib.sha256(updated.encode()).hexdigest()[:16]+'.js'
    pattern=r'(<script\b[^>]*\bsrc=["\'])'+re.escape(refs[0])+r'(?:\?[^"\']*)?(["\'])'
    page,n=re.subn(pattern,lambda m:m[1]+asset+m[2],page,flags=re.I)
    if n!=1 or '</head>' not in page:
        raise RuntimeError('Checkout page layout differs.')
    page=page.replace('</head>',CSS+'</head>',1)
    changes={'/checkout.html':page.encode(),asset:updated.encode()}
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
            with urlopen(req,timeout=90) as response: response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if file_map(version)!=expected or current()!=old:
        raise RuntimeError('Live version or file list changed. No release published.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Use signed-in customer saved addresses at checkout'})
    for p,data in changes.items():
        if get(SITE+quote(p)+'?verify='+str(time.time_ns()))!=data:
            raise RuntimeError('Published; verification pending for '+p)
    print('MEMBER CHECKOUT LIVE')

if __name__=='__main__': publish()
