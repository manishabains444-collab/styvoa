"""Update the home shopping and product sourcing section on the existing Styvoa Firebase site."""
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





MODULE="export function parseViews(text){\n const rows=text.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);\n if(rows.length>24)throw Error('Use up to 24 views.');\n return rows.map(row=>{\n const split=row.indexOf('|');if(split<1)throw Error('Use one line per view: Room or detail name | HTTPS image URL');\n const label=row.slice(0,split).trim(),url=new URL(row.slice(split+1).trim());\n if(!label||label.length>80||url.protocol!=='https:'||url.username||url.password||url.href.length>3000)throw Error('Check the view name and secure image URL.');\n return {label,url:url.href};});\n}\nexport function attachTour(card,request,stillOwner){\n if(!['Design Ready','Completed'].includes(request.status)||request.service==='Product Request'||!Array.isArray(request.designViews)||!request.designViews.length)return;\n const button=document.createElement('button');button.type='button';button.textContent='Explore my room in 360°';card.append(button);\n button.onclick=()=>{\n if(!stillOwner())return;\n const dialog=document.createElement('dialog');dialog.setAttribute('aria-label','Your completed design');dialog.style.cssText='width:min(1000px,94vw);max-height:92vh;border:0;border-radius:12px;padding:14px';\n const title=document.createElement('h2'),select=document.createElement('select'),close=document.createElement('button'),frame=document.createElement('iframe'),hint=document.createElement('p');\n title.textContent='Your completed design';select.setAttribute('aria-label','Room or viewpoint');close.textContent='Close';close.type='button';frame.title='Interactive room design';frame.referrerPolicy='no-referrer';frame.style.cssText='width:100%;height:min(62vh,600px);border:0;margin-top:10px';hint.textContent='Drag to look around. Use the zoom controls to inspect finishes and fittings.';\n const views=request.designViews.filter(x=>typeof x?.url==='string'&&/^https:\\/\\//i.test(x.url)&&typeof x.label==='string');\n if(!views.length)return;\n views.forEach((v,i)=>select.add(new Option(v.label,String(i))));const show=()=>{if(!stillOwner()){dialog.close();return}frame.src='/customer-room-view.html#'+encodeURIComponent(views[Number(select.value)].url)};\n close.onclick=()=>dialog.close();select.onchange=show;dialog.onclose=()=>{frame.remove();dialog.remove();button.focus()};\n dialog.append(title,select,close,hint,frame);document.body.append(dialog);dialog.showModal();show();close.focus();\n };\n}"
VIEWER="<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"robots\" content=\"noindex,nofollow\"><meta name=\"referrer\" content=\"no-referrer\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Your room design | Styvoa</title><link rel=\"stylesheet\" href=\"/tour/pannellum.css\"><style>html,body,#view{height:100%;margin:0}#message{position:absolute;bottom:0;background:white;font:16px system-ui}</style></head><body><div id=\"view\"></div><p id=\"message\" role=\"status\"></p><script src=\"/tour/pannellum.js\"></script><script>\nconst message=document.querySelector('#message');try{\n const url=new URL(decodeURIComponent(location.hash.slice(1)));if(url.protocol!=='https:'||url.username||url.password)throw Error();\n const view=pannellum.viewer('view',{type:'equirectangular',panorama:url.href,autoLoad:true,minHfov:12,maxHfov:110,hfov:82,showFullscreenCtrl:false,crossOrigin:'anonymous'});\n view.on('error',()=>{message.textContent='This design could not open. Please raise a support ticket with your request reference.'});\n}catch{message.textContent='Room design unavailable.'}\n</script></body></html>"
def patch(admin,home):
    if 'Deliver 360° design' not in admin:
        anchor="actions(btn('View / update',()=>open(r)),r.uid&&r.service"
        if admin.count(anchor)!=1:raise ValueError("Room Requests layout changed")
        admin=admin.replace(anchor,"""actions(btn('View / update',()=>open(r)),r.uid&&r.service!=='Product Request'?btn('Deliver 360° design',()=>deliverTour(r)):E('span'),r.uid&&r.service""")
        anchor="const roomFields="
        if admin.count(anchor)!=1: raise ValueError("Missing request editor")
        admin=admin.replace(anchor,"""async function deliverTour(r){
 const previous=Array.isArray(r.designViews)?r.designViews:[];
 const text=previous.map(v=>v.label+' | '+v.url).join('\\n');
 edit('Deliver completed room design',[F('views','Room or detail name | HTTPS panorama image URL (one per line)','textarea',{required:true,wide:true})],{views:text},async v=>{
   const {parseViews}=await import('/customer-design-tour.js');
   const designViews=parseViews(v.views);if(!designViews.length)throw Error('Add a completed room panorama.');
   await verify();const ref=doc(db,'room_requests',r.id);
   await runTransaction(db,async tx=>{const snap=await tx.get(ref),record=snap.data();
     if(!record||record.uid!==r.uid||record.service==='Product Request'||record.status==='Cancelled')throw Error('Request unavailable.');
     if(JSON.stringify(record.designViews||[])!==JSON.stringify(previous))throw Error('Design changed. Refresh before saving.');
     tx.update(ref,{designViews,status:record.status==='Completed'?'Completed':'Design Ready',...stamp()});
   });
 },'Add direct links to the 2:1 spherical renders for this customer. Use a high-resolution render for each room or inspection point. Image hosting must allow cross-origin viewing. Saving releases the views to this request.');
}
"""+anchor)
    if 'attachTour(card,r,' not in home:
        anchor='card.append(title,detail);hist.append(card)'
        if home.count(anchor)!=1:raise ValueError('Customer history changed')
        home=home.replace(anchor,"card.append(title,detail);hist.append(card);if(r.designViews?.length){const {attachTour}=await import('/customer-design-tour.js');attachTour(card,r,()=>auth.currentUser?.uid===user.uid)}")
    return admin,home

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current();paths=file_map(old)
    if not all(p in paths for p in ['/tour/pannellum.js','/tour/pannellum.css']):raise ValueError("Tour viewer missing")
    tag="?release="+old.split("/")[-1]
    admin,home=patch(get(SITE+"/admin.html"+tag).decode(),get(SITE+"/index.html"+tag).decode())
    changes={"/admin.html":admin.encode(),"/index.html":home.encode(),"/customer-design-tour.js":MODULE.encode(),"/customer-room-view.html":VIEWER.encode()}
    for script in [MODULE,*re.findall(r'<script[^>]*type="module"[^>]*>(.*?)</script>',admin+home,re.S)]:
        subprocess.run(["node","--input-type=module","--check"],input=script.encode(),check=True)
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
        {"message":"Deliver customer-specific room panoramas in request history"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("CUSTOMER DESIGN TOURS LIVE")

if __name__=="__main__": publish()
