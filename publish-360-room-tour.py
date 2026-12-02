"""Publish a spherical room tour on the existing Styvoa Firebase site."""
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




ASSETS = {
 "/tour/pannellum.js": ("https://cdn.jsdelivr.net/npm/pannellum@2.5.6/build/pannellum.js","a28b2f7b339fd0a602c6769df1dca6ad43af73bc8c6a5be67209715289c12a9a"),
 "/tour/pannellum.css": ("https://cdn.jsdelivr.net/npm/pannellum@2.5.6/build/pannellum.css","a7f1d7b86f1068f228d92f1b0aef95bd41d1e2e12785516573adbf552ee2793d"),
 "/tour/sample-room.jpg": ("https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/lythwood_room.jpg","6c7a6f1e9aab94d7810e142dfbcb2eaf73aa57861462b41e743a184c4f6fd5d3")
}
MODAL = """<dialog id="sty-tour" aria-labelledby="tour-title"><div class="tour-bar"><h2 id="tour-title">360° sample room tour</h2><button type="button" id="tour-close" autofocus>Close</button></div><div id="tour-frame" tabindex="0" aria-label="Interactive spherical room panorama"></div><p id="tour-status" role="status">Drag or swipe to look around. Use + and − to zoom.</p><small>Lythwood Room panorama · Poly Haven</small></dialog>"""
CSS = """<style>
#tour-open{border:0;cursor:pointer;margin:.6rem 0;padding:.8rem 1.2rem;border-radius:2rem;background:#213c34;color:#fff;font:inherit;font-weight:650}
#sty-tour{box-sizing:border-box;width:min(94vw,1100px);max-width:96vw;max-height:94dvh;padding:14px;border:0;border-radius:14px;background:#faf9f3;color:#223c34;overflow:auto}
#sty-tour::backdrop{background:rgba(10,23,20,.82)}.tour-bar{display:flex;align-items:center;justify-content:space-between;gap:10px}.tour-bar h2{margin:.3rem 0 .7rem;font:500 clamp(1.2rem,3vw,1.8rem) Georgia,serif}.tour-bar button{min-height:44px;padding:0 18px;cursor:pointer}
#tour-frame{width:100%;height:min(60dvh,570px);min-height:180px;background:#26332e}#tour-status{margin:.6rem 0}body:has(#sty-tour[open]){overflow:hidden}
</style>"""
JS = """(()=>{
const modal=document.querySelector('#sty-tour'),open=document.querySelector('#tour-open'),frame=document.querySelector('#tour-frame'),status=document.querySelector('#tour-status');
let viewer,loading;
function library(){
 if(window.pannellum)return Promise.resolve();
 if(!loading)loading=new Promise((resolve,reject)=>{const el=document.createElement('script');el.src='/tour/pannellum.js';el.onload=resolve;el.onerror=()=>{el.remove();loading=null;reject(Error())};document.head.append(el)});
 return loading;
}
open.onclick=async()=>{
 if(!modal.open)modal.showModal();
 if(viewer){viewer.resize();return}
 status.textContent='Loading the 360° sample room…';
 try{await library();if(!modal.open||viewer)return;
 viewer=pannellum.viewer(frame,{type:'equirectangular',panorama:'/tour/sample-room.jpg',autoLoad:true,hfov:85,minHfov:35,maxHfov:110,keyboardZoom:true,showControls:true,showFullscreenCtrl:false,disableKeyboardCtrl:false,showZoomCtrl:true});
 viewer.on('load',()=>{status.textContent='Drag or swipe to look around. Use the arrow keys to rotate and + or − to zoom.';if(modal.open)frame.focus()});
 viewer.on('error',()=>{status.textContent='The panorama could not load. Close the tour and open it again to retry.';});
 }catch{status.textContent='Could not load the tour. Close and reopen to retry.'}
};
document.querySelector('#tour-close').onclick=()=>modal.close();
modal.addEventListener('close',()=>{if(viewer){viewer.destroy();viewer=null}open.focus()});
modal.addEventListener('click',ev=>{if(ev.target===modal){const b=modal.getBoundingClientRect();if(ev.clientX<b.left||ev.clientX>b.right||ev.clientY<b.top||ev.clientY>b.bottom)modal.close()}});
})();"""
def patch(home):
    if 'id="tour-open"' in home: return home
    anchor='<div class="studio-actions">'
    if home.count(anchor)!=1: raise ValueError('Design hero changed')
    home=home.replace('Explore room in 3D ↗','View sofa colours')
    home=home.replace(anchor,anchor+'<button type="button" id="tour-open" aria-haspopup="dialog" aria-controls="sty-tour">Explore 3D Room · 360°</button>')
    button=re.search(r'<button type="button" id="tour-open".*?</button>',home)[0]
    home=home.replace(button,'',1)
    home=re.sub(r'(<a class="studio-primary"[^>]*>.*?</a>)',lambda match:match[0]+button,home,count=1) if '<a class="studio-primary"' in home else home.replace(anchor,anchor+button,1)
    return home.replace('</head>',CSS+'<link rel="stylesheet" href="/tour/pannellum.css"></head>',1).replace('</body>',MODAL+'<script src="/tour/open.js" defer></script></body>',1)

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    changes={"/index.html":patch(get(SITE+"/index.html?version="+old.split("/")[-1]).decode()).encode(),"/tour/open.js":JS.encode()}
    for path,(url,digest) in ASSETS.items():
        data=get(url)
        if hashlib.sha256(data).hexdigest()!=digest: raise ValueError('Unexpected asset: '+path)
        if path.endswith('.jpg'):
            try:
                import io
                from PIL import Image
                im=Image.open(io.BytesIO(data));im.thumbnail((4096,2048),Image.Resampling.LANCZOS)
                buf=io.BytesIO();im.save(buf,format="JPEG",quality=88,optimize=True);data=buf.getvalue()
            except ImportError:
                pass
        changes[path]=data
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
        {"message":"Add photographic 360 degree room popup"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    print("360 ROOM TOUR LIVE")

if __name__=="__main__": publish()
