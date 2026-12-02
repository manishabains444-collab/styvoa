"""Publish product-detail review and full specification display on the existing Styvoa Firebase site."""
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



def once(s, old, new):
    if s.count(old)!=1:
        raise ValueError("Layout needs review at " + old[:70])
    return s.replace(old,new,1)

def transform(home, js, shop):
    if 'id="design-home-v1"' in home:
        js=js.replace("function deliveryPreview(db,subtotal,existingPin){","function deliveryPreview(db,subtotal,existingPin,onQuote=()=>{}){").replace("const show=(delivery,label)=>{out.replaceChildren","const show=(delivery,label)=>{onQuote(delivery);out.replaceChildren").replace(",inputs.pin);form.append(grid,quotePreview",",inputs.pin,charge=>{submit.disabled=charge===null});form.append(grid,quotePreview")
        return home,js
    home=re.sub(r'<section class="business-strip".*?</section>', '', home,count=1,flags=re.S)
    start=home.index('<div class="reference-trust"')
    end=home.index('<div class="svc-panel">',start)
    home=home[:start]+home[end:]
    home=once(home,'A home worth<br>coming home to.','Apne room ki photo bhejo.<br>Ghar ka design hum banayenge.')
    home=once(home,'Shop beautiful home essentials, design your space, or let us find the product you need.','Room layouts, 360° design views and a shopping list for your space. We confirm the scope on WhatsApp before you pay. No payment is collected by this form.')
    home=re.sub(r'<div class="hero-actions">.*?</div>', '<div class="hero-actions"><a class="reference-button" href="#design">Design my home</a><a class="reference-button secondary-hero" href="/shop.html">Shop collection</a></div>',home,count=1,flags=re.S)
    home=home.replace('Home shopping · Interior design · Product sourcing','Room design · Whole home design · Product sourcing')
    home=once(home,'<a href="#shop">Shop</a>','')
    home=once(home,'<a href="#whole-home">Whole Home Design</a>','<a href="#whole-home">Whole Home Design</a><a href="/shop.html">Shop</a>')
    home=home.replace('aria-label="Shop navigation"','aria-label="Main navigation"').replace('Search furniture, decor and essentials','Search design services or products').replace('aria-label="Search products"','aria-label="Search designs and products"')
    preview=re.search(r'<div class="launch-preview">.*?</script>',home,re.S)[0]
    home=once(home,preview,'')
    home=once(home,'<h3>How it works</h3>',preview+'<h3>How it works</h3>')
    contact='<div class="design-contact" data-design-contact></div>'
    home=once(home,'<div class="svc-plans">',contact+'<div class="svc-plans">')
    home=once(home,'<form id="svc-form"',contact+'<form id="svc-form"')
    home=once(home,'</header>','<div data-street></div></header>')
    home=home.replace('<div class="reference-kicker">STYVOA · THE ART OF LIVING','<div class="reference-kicker">STYVOA · ROOM &amp; HOME DESIGN')
    home=once(home,'<section class="svc-section" id="design-request">','<section class="svc-section" aria-label="Design portfolio"><h2>Sample designs — illustrative</h2><figure><img id="design-sample" loading="lazy" alt="Illustrative living room with an olive sofa and warm wood furniture" style="width:100%;max-height:380px;object-fit:cover"><figcaption>Living room concept · Olive upholstery, wood finishes and layered lighting.</figcaption></figure></section><section class="svc-section" id="design-request">')
    cards=re.findall(r'<a class="card" data-search="[^"]*" href="/product\.html\?id=[^"]+">.*?</a>',shop,re.S)
    if len(cards)<100: raise ValueError("Full shop snapshot required")
    picks=[cards[0],cards[1],cards[2]]
    curated='<section id="design-home-v1" class="svc-section"><h2>Shop the living room design</h2><div id="app"><div class="grid">'+''.join(picks)+'</div></div><a href="/shop.html">Explore the full shop</a></section>'
    home=once(home,'<section class="svc-section svc-faq"',curated+'<section class="svc-section svc-faq"')
    home=once(home,'<footer class="sty-footer">','<footer class="sty-footer">'+contact+'<div data-street></div>')
    home=once(home,'</body>',"""<script>
document.querySelector('#design-sample').src=document.querySelector('.reference-scene img').src;
document.querySelector('.sty-search').addEventListener('submit',event=>{
 const q=event.currentTarget.elements.q.value.trim().toLowerCase();
 const target=/whole home|home design|ghar ka design/.test(q)?'whole-home':/design|package|room photo|360/.test(q)?'design':/product request|sourcing/.test(q)?'product-request':null;
 if(target){event.preventDefault();location.hash=target;}
});
</script></body>""")
    home=once(home,'</head>','<style>.hero-actions .reference-button:first-child{font-size:1.08em;padding:15px 24px}.design-contact{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}.design-contact:not(:empty),[data-street]:not(:empty){padding:.65rem 1rem}#design-home-v1 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:1rem}</style></head>')
    ids=re.findall(r'href="/product\.html\?id=([^"]+)"',''.join(picks))
    curated_js="""if(document.getElementById('design-home-v1')){
 const cards=Array.from(app.querySelectorAll('a.card'));
 await Promise.all(cards.map(async card=>{
 const id=new URL(card.href).searchParams.get('id');
 try{const snap=await getDocFromServer(doc(db,'public_products',id));
 if(!snap.exists()){card.remove();return}
 const p=map(snap);if(!valid(p)){card.remove();return}
 const info=e('div',undefined,'info');info.append(e('h3',p.name),priceDisplay(p),e('p',stockLabel(p),'muted'));
 const thumb=card.querySelector('img');card.replaceChildren(...(thumb?[thumb]:[]),info);
 }catch{ /* Keep the published product link available. */ }
 }));return;}
"""
    js=once(js,"const map=d=>({...d.data(),id:d.id});","const map=d=>({...d.data(),id:d.id});"+curated_js)
    js=js.replace("const cached=document.querySelector('#instant-catalog", "if(document.getElementById('design-home-v1'))return;const cached=document.querySelector('#instant-catalog")
    js=js.replace("const p=await readConfig(db,'delivery');if(g===seq){const valid=p?.allIndia===true&&Number.isFinite(p.defaultCharge)&&p.defaultCharge>=0;show(valid?cents(p.defaultCharge):null,valid?'(standard estimate)':'');", "if(g===seq){show(null,'');")
    js=js.replace("q.placeholder='Search products';","q.value=new URLSearchParams(location.search).get('q')||'';q.placeholder='Search products';")
    return home,js

def contact_module(js):
    setup=re.search(r'const firebaseApp=initializeApp\((\{[^;]+?\})\);const check=initializeAppCheck\(firebaseApp,(\{[^;]+?\})\);',js)
    if not setup: raise ValueError("Firebase configuration changed")
    return """import {initializeApp} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';
import {initializeAppCheck,ReCaptchaEnterpriseProvider,getToken} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app-check.js';
import {getFirestore,doc,getDocFromServer} from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-firestore.js';
const app=initializeApp(CONFIG,'styvoa-public-contact-v2');
try{const check=initializeAppCheck(app,CHECK);await getToken(check,false);
const snap=await getDocFromServer(doc(getFirestore(app),'public_support','contact'));
const v=snap.data()||{};
for(const el of document.querySelectorAll('[data-street],[data-business-address]'))el.textContent=String(v.address||'').trim();
for(const box of document.querySelectorAll('[data-design-contact]')){
 const add=(label,url)=>{const a=document.createElement('a');a.href=url;a.textContent=label;box.append(a,document.createTextNode(' '))};
 let digits=String(v.whatsapp||'').replace(/[^0-9]/g,'');if(digits.length===10)digits='91'+digits;
 if(/^[1-9][0-9]{7,14}$/.test(digits))add('Chat on WhatsApp','https://wa.me/'+digits);
 if(/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(v.email||''))add(v.email,'mailto:'+v.email);
 const hours=String(v.responseTime||v.hours||'').trim();if(hours)box.append(document.createTextNode(hours));
}
}catch{console.warn('Styvoa contact settings unavailable')}
""".replace('CONFIG',setup[1]).replace('CHECK',setup[2])


def studio(home):
    if 'id="styvoa-studio-style"' in home:
        return home
    preview=re.search(r'<div class="launch-preview">.*?</script>',home,re.S)
    if not preview: raise ValueError("Room preview not found")
    before=preview[0]
    controls=before[:before.index('<div class="launch-steps">')]
    payment=before[before.index('<div class="launch-steps">'):before.index('</div><script src="/launch-room.js"')]
    home=once(home,before,payment)
    start=home.index('<section class="reference-hero"')
    end=home.index('</section>',start)+len('</section>')
    photo=re.search(r'<img\b[^>]*>',home[start:end])[0]
    hero='''<section class="studio-hero" aria-labelledby="studio-heading"><div class="studio-copy">
    <p class="studio-eyebrow">STYVOA INTERIOR DESIGN</p>
    <h1 id="studio-heading">Aapka room.<br>Aapka 3D design.</h1>
    <p>Apne room ki photo bhejiye. Ek room ho ya poora ghar, hum aapke style aur budget ke hisaab se layout, 360° design views aur shopping list banate hain.</p>
    <div class="studio-actions"><a class="studio-primary" href="#design">Design my home ↗</a><a href="/shop.html">Shop collection</a></div>
    <small>Pehle WhatsApp par design confirm hoga. Uske baad payment. Request form free hai.</small></div>
    <div class="studio-view"><div class="studio-photo reference-scene">'''+photo+'''</div>
    <div id="studio-model" hidden>'''+controls+'''</div></div>
    <button type="button" class="studio-toggle" aria-controls="studio-model" aria-expanded="false">Explore room in 3D ↗</button>
    </div></section><script src="/launch-room.js" defer></script>'''
    home=home[:start]+hero+home[end:]
    css="""<style id="styvoa-studio-style">
.studio-hero{background:#ece9dd;color:#213c34;display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.3fr);align-items:center;gap:clamp(20px,3.8vw,68px);padding:clamp(26px,5vw,80px);overflow:hidden}
.studio-copy{max-width:570px}.studio-copy h1{font:500 clamp(2.8rem,5.6vw,6.6rem)/.99 Georgia,serif;letter-spacing:-.052em;margin:.32em 0}.studio-copy p:not(.studio-eyebrow){font-size:clamp(1rem,1.3vw,1.24rem);line-height:1.65}.studio-eyebrow{font-size:.78rem;letter-spacing:.18em;font-weight:700}.studio-actions{display:flex;align-items:center;flex-wrap:wrap;gap:1.2rem;margin:1.5rem 0 1rem}.studio-actions a{color:inherit}.studio-actions .studio-primary,.studio-toggle{background:#233f36;color:white;padding:.85rem 1.25rem;text-decoration:none;border-radius:2rem;font-weight:650}.studio-copy small{line-height:1.55;display:block}
.studio-view{position:relative;isolation:isolate;perspective:900px;background:#e1ddcd;border-radius:1rem;overflow:hidden;box-shadow:0 18px 45px #1c362522}.studio-view .studio-photo{display:block;position:relative;min-height:0;padding:0;aspect-ratio:1.36;overflow:hidden}.studio-view .studio-photo img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transform:scale(1.06) rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));transition:transform .22s ease-out}.studio-view [hidden]{display:none!important}.studio-toggle{display:block;position:relative;z-index:2;border:0;cursor:pointer;margin:.75rem auto}.studio-view .launch-preview{margin:0;padding:1rem}.studio-view canvas{width:100%;height:auto}.studio-view .launch-preview h3{margin-top:0}
@media(max-width:760px){.studio-hero{grid-template-columns:1fr;padding:24px 18px}.studio-actions{margin:1rem 0}.studio-view .studio-photo{aspect-ratio:1.7}}
@media(prefers-reduced-motion:reduce){.studio-view .studio-photo img{transition:none;transform:none}}</style>"""
    home=once(home,'</head>',css+'</head>')
    script="""<script>
(()=>{const box=document.querySelector('.studio-view'),photo=box.querySelector('.studio-photo'),model=box.querySelector('#studio-model'),button=box.querySelector('.studio-toggle');
button.onclick=()=>{const show=model.hidden;model.hidden=!show;photo.hidden=show;button.setAttribute('aria-expanded',String(show));button.textContent=show?'View room photo':'Explore room in 3D ↗';if(show)model.querySelector('button').focus()};
if(matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches){photo.onpointermove=ev=>{const b=photo.getBoundingClientRect();photo.style.setProperty('--rx',((.5-(ev.clientY-b.top)/b.height)*4)+'deg');photo.style.setProperty('--ry',(((ev.clientX-b.left)/b.width-.5)*5)+'deg')};photo.onpointerleave=()=>{photo.style.removeProperty('--rx');photo.style.removeProperty('--ry')}}
})();</script>"""
    return once(home,'</body>',script+'</body>')


def english_home(home):
    if 'id="compact-studio"' in home:
        return home
    home=once(home,'Aapka room.<br>Aapka 3D design.','Interior design for your room or whole home')
    home=once(home,'Apne room ki photo bhejiye. Ek room ho ya poora ghar, hum aapke style aur budget ke hisaab se layout, 360° design views aur shopping list banate hain.','Send a photo of your space. We plan the layout around your style and budget, then give you 360° design views and a shopping list.')
    home=once(home,'Pehle WhatsApp par design confirm hoga. Uske baad payment. Request form free hai.','Your request is free. We confirm the scope on WhatsApp before you pay.')
    home=once(home,'<div class="studio-actions">','<p class="studio-rates">Single room ₹499 · Whole home ₹1,999</p><div class="studio-actions">')
    home=home.replace('Illustrative 3D layout, not a reconstruction of your uploaded room.','Sample layout. Drag to rotate, or use the camera button.')
    home=home.replace('<canvas id="launch-room"', '<canvas tabindex="0" aria-label="Sample room. Use the left and right arrow keys to rotate." id="launch-room"')
    home=re.sub(r'<html\b[^>]*>', '<html lang="en-IN">',home,count=1,flags=re.I)
    css="""<style id="compact-studio">
.studio-hero{grid-template-columns:minmax(0,1fr) minmax(0,440px);justify-content:center;gap:clamp(20px,4vw,60px);padding:clamp(22px,3.5vw,52px) max(5%,calc((100% - 1120px)/2))}
.studio-copy h1{font-size:clamp(2.15rem,4vw,4rem);line-height:1.04}.studio-copy .studio-rates{font-weight:650;font-size:1rem;margin:.8rem 0}
.studio-hero .studio-view{width:100%;max-width:440px;justify-self:center}
.studio-hero .studio-photo.reference-scene{height:clamp(150px,20vw,225px);min-height:0;aspect-ratio:auto}
.studio-view #launch-room{display:block;width:100%;max-height:205px;object-fit:contain;touch-action:pan-y;cursor:grab}.studio-view #launch-room:active{cursor:grabbing}
.studio-view :focus-visible,.studio-actions :focus-visible{outline:3px solid #977342;outline-offset:3px}
@media(max-width:760px){.studio-hero{grid-template-columns:1fr;padding:22px 18px;gap:18px}.studio-hero .studio-photo.reference-scene{height:145px}.studio-hero .studio-view{justify-self:start}.studio-view #launch-room{max-height:165px}}
</style>"""
    return once(home,'</head>',css+'</head>')

def orbit(room):
    if "let yaw=" in room: return room
    room=once(room,"let view=0;","let view=0;let yaw=Math.PI/4;")
    first=room.index("const angle=")
    last=room.index("function poly(",first)
    room=room[:first]+"""const cs=Math.cos(yaw),sn=Math.sin(yaw);
const project=(a,b,z)=>[410+(a*cs-b*sn)*120,279+(a*sn+b*cs)*36-z*76];"""+room[last:]
    room=once(room,"view=(view+1)%3;draw()","view=(view+1)%3;yaw=[Math.PI/4,.35,1.19][view];draw()")
    return once(room,"color.onchange=draw;", """let drag=null;
const rotate=delta=>{yaw=Math.max(.16,Math.min(1.41,yaw+delta));draw()};
c.onpointerdown=ev=>{drag=ev.clientX;c.setPointerCapture(ev.pointerId)};
c.onpointermove=ev=>{if(drag===null)return;rotate((ev.clientX-drag)*.006);drag=ev.clientX};
c.onlostpointercapture=()=>{drag=null};
c.onkeydown=ev=>{if(ev.key==='ArrowLeft'||ev.key==='ArrowRight'){ev.preventDefault();rotate(ev.key==='ArrowLeft'?-.09:.09)}};
color.onchange=draw;""")

ROOM_PHOTO_RENDERER = "(()=>{\n'use strict';\nconst canvas=document.getElementById('launch-room'), source=document.querySelector('.studio-photo img');\nif(!canvas||!source)return;\nconst colour=document.getElementById('room-colour'),camera=document.getElementById('room-view');\nconst gl=canvas.getContext('webgl',{alpha:false,antialias:true,preserveDrawingBuffer:true});\nlet view=0,angle=0,tilt=0,zoom=1.05,drag=null;\nconst image=new Image();\nconst outline=[[190,190],[190,160],[201,155],[209,155],[207,143],[220,143],[230,146],[236,143],[306,142],[313,145],[327,143],[343,144],[343,151],[356,152],[369,157],[369,190],[357,194],[334,187],[305,185],[233,184],[205,192]];\nfunction inside(x,y){let hit=false;for(let i=0,j=outline.length-1;i<outline.length;j=i++){const [a,b]=outline[i],[c,d]=outline[j];if((b>y)!=(d>y)&&x<(c-a)*(y-b)/(d-b)+a)hit=!hit}return hit}\nlet texture,program;\nfunction shader(type,source){const sh=gl.createShader(type);gl.shaderSource(sh,source);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh}\nfunction init(){\n const v=shader(gl.VERTEX_SHADER,`attribute vec2 uv;varying vec2 coord;uniform vec3 camera;\n void main(){coord=uv;float floorDepth=smoothstep(.53,1.,uv.y);\n float table=(1.-smoothstep(.05,.16,length((uv-vec2(.50,.73))*vec2(1.,1.6))));\n float sofa=(1.-smoothstep(.10,.18,length((uv-vec2(.51,.61))*vec2(1.,1.4))));\n float depth=.08+.40*floorDepth+.22*sofa+.30*table;\n vec2 p=vec2(2.*uv.x-1.,1.-2.*uv.y)*camera.z;\n p+=camera.xy*(depth-.05);gl_Position=vec4(p,0.,1.);}`);\n const f=shader(gl.FRAGMENT_SHADER,'precision mediump float; varying vec2 coord; uniform sampler2D room; void main(){gl_FragColor=texture2D(room,coord);}');\n program=gl.createProgram();gl.attachShader(program,v);gl.attachShader(program,f);gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('Room rendering unavailable');gl.useProgram(program);\n const mesh=[];for(let y=0;y<48;y++)for(let x=0;x<96;x++)for(const [a,b] of [[0,0],[1,0],[0,1],[0,1],[1,0],[1,1]])mesh.push((x+a)/96,(y+b)/48);\n const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(mesh),gl.STATIC_DRAW);const at=gl.getAttribLocation(program,'uv');gl.enableVertexAttribArray(at);gl.vertexAttribPointer(at,2,gl.FLOAT,false,0,0);\n texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);for(const edge of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,edge,gl.CLAMP_TO_EDGE);\n for(const filter of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,filter,gl.LINEAR);\n}\nconst surface=document.createElement('canvas');\nfunction paint(){if(!image.naturalWidth)return;\n const ctx=surface.getContext('2d',{willReadFrequently:true});ctx.drawImage(image,0,0,surface.width,surface.height);\n if(colour.selectedIndex){const pixels=ctx.getImageData(0,0,surface.width,surface.height),d=pixels.data;\n for(let y=Math.floor(surface.height*.50);y<surface.height*.72;y++)for(let x=Math.floor(surface.width*.34);x<surface.width*.68;x++){\n const px=x*550/surface.width,py=y*275/surface.height;if(!inside(px,py)||px>332&&px<356&&py>151||px>211&&px<232&&py<164||px>307&&px<331&&py<164||px>232&&px<273&&py>160)continue;\n const n=4*(y*surface.width+x),l=.299*d[n]+.587*d[n+1]+.114*d[n+2],target=colour.selectedIndex===1?[1.34,1.18,.98]:[.68,.92,1.16];\n for(let k=0;k<3;k++)d[n+k]=l*target[k];}ctx.putImageData(pixels,0,0);}\n if(gl&&program)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,surface);draw();}\nfunction draw(){if(!surface.width)return;if(gl&&program){gl.viewport(0,0,canvas.width,canvas.height);gl.uniform3f(gl.getUniformLocation(program,'camera'),angle,tilt,zoom);gl.drawArrays(gl.TRIANGLES,0,96*48*6)}\n else {const ctx=canvas.getContext('2d');if(ctx){const w=surface.width/zoom,h=surface.height/zoom;ctx.drawImage(surface,(surface.width-w)*(.5+angle),(surface.height-h)*(.5+tilt),w,h,0,0,canvas.width,canvas.height)}}}\nfunction adjust(dx,dy){angle=Math.min(.28,Math.max(-.28,angle+dx));tilt=Math.min(.10,Math.max(-.10,tilt+dy));zoom=1.16;draw()}\ncanvas.onpointerdown=e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)};\ncanvas.onpointermove=e=>{if(drag){adjust((e.clientX-drag[0])*.002,(drag[1]-e.clientY)*.0015);drag=[e.clientX,e.clientY]}};\ncanvas.onlostpointercapture=()=>drag=null;canvas.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();adjust(e.key==='ArrowLeft'?-.04:.04,0)}};\ncamera.onclick=()=>{view=(view+1)%3;angle=[0,-.22,.22][view];tilt=0;zoom=[1.05,1.19,1.19][view];draw()};colour.onchange=paint;\nimage.onload=()=>{surface.width=Math.min(1400,image.naturalWidth);surface.height=Math.round(surface.width*image.naturalHeight/image.naturalWidth);canvas.width=surface.width;canvas.height=surface.height;if(gl)init();paint()};image.src=source.currentSrc||source.src;\n})();"

def compare_views(home):
    if 'id="studio-compare"' in home: return home
    home=once(home,"button.onclick=()=>{const show=model.hidden;model.hidden=!show;photo.hidden=show;button.setAttribute('aria-expanded',String(show));button.textContent=show?'View room photo':'Explore room in 3D ↗';if(show)model.querySelector('button').focus()};","function compare(open){model.hidden=!open;photo.hidden=false;box.classList.toggle('comparing',open);button.setAttribute('aria-expanded',String(open));photo.setAttribute('aria-expanded',String(open));button.textContent=open?'Close comparison':'Compare room views';}\nbutton.onclick=()=>compare(model.hidden);\nphoto.onclick=()=>compare(true);\nphoto.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();compare(true)}};")
    home=once(home,'<div class="studio-photo reference-scene">','<div class="studio-photo reference-scene" role="button" tabindex="0" aria-label="Compare room views" aria-controls="studio-model" aria-expanded="false">')
    home=once(home,'>Explore room in 3D ↗</button>','>Compare room views</button>')
    home=once(home,'<div class="studio-actions">','<p>Click the room photo to see the original photo and interactive preview side by side.</p><div class="studio-actions">')
    home=once(home,'</head>',"""<style id="studio-compare">
.studio-photo[role=button]{cursor:pointer}.studio-photo:focus-visible{outline:3px solid #765c37;outline-offset:-4px}
.studio-hero .studio-view.comparing{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.65rem;grid-column:1/-1;max-width:920px;width:100%;align-items:start;padding:.75rem;box-sizing:border-box}
.comparing .studio-toggle{grid-column:1/-1}.studio-hero .comparing .studio-photo.reference-scene{height:auto;aspect-ratio:2/1;margin-top:2.4rem}.comparing .studio-photo:after{content:'Original room photo';position:absolute;bottom:0;left:0;background:#233f36;color:white;padding:.2rem .5rem;font-size:.78rem}.comparing .launch-preview{margin:0;padding:0;min-width:0}.comparing .launch-preview h3{font-size:1rem;margin:0 0 .45rem}.comparing .launch-preview p{font-size:.85rem}.comparing #studio-model{min-width:0}.comparing select,.comparing button{max-width:100%}
</style></head>""")
    return home

def improve(home,js,shop):
    if 'id="studio-heading"' in home and 'id="design-home-v1"' not in home:
        home=re.sub(r'<section class="business-strip".*?</section>', '',home,count=1,flags=re.S)
        start=home.index('<div class="reference-trust"')
        home=home[:start]+home[home.index('<div class="svc-panel">',start):]
        contact='<div class="design-contact" data-design-contact></div>'
        home=once(home,'<div class="svc-plans">',contact+'<div class="svc-plans">')
        home=once(home,'<form id="svc-form"',contact+'<form id="svc-form"')
        home=once(home,'</header>','<div data-street></div></header>')
        home=home.replace('Search furniture, decor and essentials','Search design services or products').replace('aria-label="Search products"','aria-label="Search designs and products"')
        home=once(home,'<section class="svc-section" id="design-request">','<section class="svc-section"><h2>Sample designs — illustrative</h2><img id="design-sample" alt="Living room concept with olive upholstery and warm wood finishes" loading="lazy" style="width:100%;max-height:260px;object-fit:cover"></section><section class="svc-section" id="design-request">')
        cards=re.findall(r'<a class="card" data-search="[^"]*" href="/product\.html\?id=[^"]+">.*?</a>',shop,re.S)
        if len(cards)<100: raise ValueError("Full shop snapshot required")
        picks=[cards[0],cards[1],cards[2]]
        curated='<section id="design-home-v1" class="svc-section"><h2>Shop the living room design</h2><div id="app"><div class="grid">'+''.join(picks)+'</div></div><a href="/shop.html">Explore the full shop</a></section>'
        home=once(home,'<section class="svc-section svc-faq"',curated+'<section class="svc-section svc-faq"')
        home=once(home,'<footer class="sty-footer">','<footer class="sty-footer">'+contact+'<div data-street></div>')
        home=once(home,'</body>',"""<script>
    document.querySelector('#design-sample').src=document.querySelector('.reference-scene img').src;
    document.querySelector('.sty-search').addEventListener('submit',event=>{
     const q=event.currentTarget.elements.q.value.trim().toLowerCase();
     const target=/whole home|home design|ghar ka design/.test(q)?'whole-home':/design|package|room photo|360/.test(q)?'design':/product request|sourcing/.test(q)?'product-request':null;
     if(target){event.preventDefault();location.hash=target;}
    });
    </script></body>""")
        home=once(home,'</head>','<style>.hero-actions .reference-button:first-child{font-size:1.08em;padding:15px 24px}.design-contact{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}.design-contact:not(:empty),[data-street]:not(:empty){padding:.65rem 1rem}#design-home-v1 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:1rem}</style></head>')
        ids=re.findall(r'href="/product\.html\?id=([^"]+)"',''.join(picks))
        curated_js="""if(document.getElementById('design-home-v1')){
     const cards=Array.from(app.querySelectorAll('a.card'));
     await Promise.all(cards.map(async card=>{
     const id=new URL(card.href).searchParams.get('id');
     try{const snap=await getDocFromServer(doc(db,'public_products',id));
     if(!snap.exists()){card.remove();return}
     const p=map(snap);if(!valid(p)){card.remove();return}
     const info=e('div',undefined,'info');info.append(e('h3',p.name),priceDisplay(p),e('p',stockLabel(p),'muted'));
     const thumb=card.querySelector('img');card.replaceChildren(...(thumb?[thumb]:[]),info);
     }catch{ /* Keep the published product link available. */ }
     }));return;}
    """
        js=once(js,"const map=d=>({...d.data(),id:d.id});","const map=d=>({...d.data(),id:d.id});"+curated_js)
        js=js.replace("const cached=document.querySelector('#instant-catalog", "if(document.getElementById('design-home-v1'))return;const cached=document.querySelector('#instant-catalog")
        js=js.replace("const p=await readConfig(db,'delivery');if(g===seq){const valid=p?.allIndia===true&&Number.isFinite(p.defaultCharge)&&p.defaultCharge>=0;show(valid?cents(p.defaultCharge):null,valid?'(standard estimate)':'');", "if(g===seq){show(null,'');")
        js=js.replace("q.placeholder='Search products';","q.value=new URLSearchParams(location.search).get('q')||'';q.placeholder='Search products';")

    else:
        home,js=transform(home,js,shop)
    nav='<nav class="sty-subnav" aria-label="Main navigation"><a href="/">Home</a><a href="#design">Design a Room</a><a href="#whole-home">Whole Home Design</a><a href="/shop.html">Shop</a><a href="#product-request">Request a Product</a><a href="/account.html#orders">Track Order</a></nav>'
    home=re.sub(r'<nav class="sty-subnav".*?</nav>',lambda _:nav,home,count=1,flags=re.S)
    home=re.sub(r'(<a href="/help.html#raise-ticket">Raise a support ticket</a>)(?:\s*\1)+',r'\1',home)
    home=re.sub(r'<div class="launch-steps">.*?</div>(<a href="/design-payment.html">.*?</a>)',r'',home,count=1,flags=re.S) if 'class="launch-steps"' in home else home
    if 'href="/design-payment.html"' not in home:
        home=once(home,'<h3>My design &amp; product requests</h3>','<h3>My design &amp; product requests</h3><p><a href="/design-payment.html">View an approved design request and payment options</a></p>')
    home=home.replace('Thoughtful furniture, home decor and essentials for Indian homes.','Interior design for rooms and whole homes across India.').replace('Browse the catalog, choose your products and review your delivery charge before payment.','Share your room photo, choose a package and receive a layout and shopping list for your space.')
    return home,js

def publish():
    global token
    token=subprocess.check_output(["gcloud","auth","print-access-token"],text=True).strip()
    old=current()
    paths=file_map(old)
    def read(path): return get(SITE+path+"?release="+old.split("/")[-1]).decode()
    home,js=improve(read("/index.html"),read("/storefront.js"),read("/shop.html"))
    home=english_home(studio(home)).replace('Interactive room concept','Explore the living room').replace('Sample layout. Drag to rotate, or use the camera button.','Drag to shift the viewpoint, or choose a camera view and sofa colour.').replace('Illustrative 3D layout, not a reconstruction of your uploaded room.','Drag to explore this sample living room.').replace('src="/launch-room.js"','src="/launch-room.js?v=photo-studio-1"')
    home=compare_views(home)
    if not all(x in home for x in ('Interior design for your room or whole home','studio-photo reference-scene','launch-room.js?v=photo-studio-1')) or 'Aapka room.' in home:
        raise RuntimeError("Homepage verification failed before publication.")
    changes={"/index.html":home.encode(),"/storefront.js":js.encode(),"/design-contact-v2.js":contact_module(js).encode()}
    for path in ("/index.html","/help.html","/about.html","/terms.html","/privacy.html","/shop.html","/cart.html","/checkout.html","/payment.html","/product.html","/shipping.html","/refund.html"):
        if path not in paths: continue
        page=home if path=="/index.html" else read(path)
        if path=="/payment.html":
            page=page.replace("Payment ke baad apna transaction reference ya screenshot isi WhatsApp number par bhejo:", "After payment, send your transaction reference or screenshot to this WhatsApp number:").replace("Website par I Have Paid se proof bhi submit karein.", "Use the I Have Paid button to submit your payment proof.")
        if '/design-contact-v2.js' not in page:
            if path!="/index.html":
                page=re.sub(r'</header>', '<div data-street></div></header>',page,count=1,flags=re.I)
                page=re.sub(r'</footer>', '<div data-street></div></footer>',page,count=1,flags=re.I)
                if 'data-street' not in page: page=once(page,'</body>','<address data-street></address></body>')
            page=once(page,'</body>','<script type="module" src="/design-contact-v2.js"></script></body>')
        changes[path]=page.encode()
    changes["/launch-room.js"]=ROOM_PHOTO_RENDERER.encode()
    for p in ("/storefront.js","/design-contact-v2.js","/launch-room.js"):
        subprocess.run(["node","--input-type=module","--check"],input=changes[p],check=True)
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
        {"message":"Lead with room and whole-home design"})
    for path, content in changes.items():
        if get(SITE + quote(path) + "?verify=" + str(time.time_ns())) != content:
            raise RuntimeError("Published, verification pending for " + path)
    live=get(SITE+'/?studio='+str(time.time_ns())).decode()
    if 'id="studio-compare"' not in live or 'Interior design for your room or whole home' not in live or 'launch-room.js?v=photo-studio-1' not in live or 'Aapka room.' in live:
        raise RuntimeError('Published, but the public homepage has not served the English photo studio yet.')
    print('DESIGN HOMEPAGE CHECKED')

if __name__=='__main__': publish()
