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
    url='https://styvoa.web.app/admin.html'
    page=get(url+'?customers='+old.split('/')[-1]).decode()
    for before,after in [["Customers:['customers']","Customers:['customers','checkout_requests','visitor_metrics']"],["if(page==='Customers'){p=panel('Customer records','Private contact records. Customer login accounts are managed separately in Firebase Authentication.');p.append(btn('+ Add customer',()=>edit('Add customer',customerFields,{},v=>put('customers',null,v)),'primary'));filterTable(p,d.customers,['Name','Phone','Email','Address','Actions'],r=>[r.name,r.phone,r.email,r.address,btn('Edit',()=>edit('Edit customer',customerFields,r,v=>put('customers',r.id,v)))]);}","if(page==='Customers'){p=panel('Customer records','Private contact records. Customer login accounts are managed separately in Firebase Authentication.');p.append(btn('+ Add customer',()=>edit('Add customer',customerFields,{},v=>put('customers',null,v)),'primary'));filterTable(p,d.customers,['Name','Phone','Email','Address','Actions'],r=>[r.name,r.phone,r.email,r.address,btn('Edit',()=>edit('Edit customer',customerFields,r,v=>put('customers',r.id,v)))]);\n const requests=[...d.checkout_requests].sort((a,b)=>(b.createdAt?.seconds||0)-(a.createdAt?.seconds||0));\n const checkouts=panel('Checkout contact details','Details supplied by the customer when an order reference was created.');\n filterTable(checkouts,requests,['Order reference','Created','Name','Phone','Email','Delivery address'],r=>[\n   r.id,date(r.createdAt),r.name||'—',r.phone||'—',r.email||'—',\n   [r.street,r.area,r.city,r.state,r.pin].filter(Boolean).join(', ')||'—'\n ]);\n const visitors=panel('Recent visitor activity','Visits with optional analytics enabled. Each row represents one browser account on one day. Guest visits have no contact details.');\n const cutoff=Math.floor((Date.now()+19800000)/86400000)-29;\n const visits=d.visitor_metrics.filter(r=>Number.isInteger(r.day)&&r.day>=cutoff&&r.pageViews>0&&r.uid&&r.id===r.uid+'-'+r.day)\n   .sort((a,b)=>b.day-a.day||String(a.uid).localeCompare(String(b.uid)));\n filterTable(visitors,visits,['Date (India)','Visitor ID','Page views','Product clicks','Checkout views'],r=>[\n   new Date(r.day*86400000).toISOString().slice(0,10),r.uid,r.pageViews,r.productClicks||0,r.checkoutViews||0\n ]);\n}"]]:
        if page.count(before)!=1:
            raise SystemExit('Admin version differs or already updated. No release published.')
        page=page.replace(before,after,1)
    import re
    for module in re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>',page,re.S):
        subprocess.run(['node','--input-type=module','--check'],input=module.encode(),check=True)
    data=gzip.compress(page.encode(),mtime=0)
    digest=hashlib.sha256(data).hexdigest()
    op=api('sites/styvoa/versions:clone','POST',{'sourceVersion':old,'finalize':False,'exclude':{'regexes':['^/admin[.]html$']}})
    for _ in range(90):
        if op.get('done'): break
        time.sleep(2)
        op=api(op['name'])
    if not op.get('done') or 'error' in op: raise SystemExit('Clone incomplete')
    version=op['response']['name']
    upload=api(version+':populateFiles','POST',{'files':{'/admin.html':digest}})
    if digest in upload.get('uploadRequiredHashes',[]):
        req=Request(upload['uploadUrl']+'/'+digest,data=data,headers={'Authorization':'Bearer '+token,'Content-Type':'application/octet-stream'})
        with urlopen(req,timeout=90) as response: response.read()
    api(version+'?updateMask=status','PATCH',{'status':'FINALIZED'})
    if current()!=old: raise SystemExit('Live release changed; retry.')
    api('sites/styvoa/channels/live/releases?'+urlencode({'versionName':version}),'POST',{'message':'Show submitted customer details and visitor activity in admin'})
    if get(url+'?verify='+str(time.time_ns()))!=page.encode(): raise SystemExit('Release published; verification pending')
    print('CUSTOMERS TAB LIVE')
if __name__=='__main__': main()
