"""Render one product in #app. Only Firebase's live renderer supplies purchase controls."""
from pathlib import Path
from hashlib import sha256
import sys
root = Path(sys.argv[1])
page = root/'product.html'
src = page.read_text()
if 'src="/sty-product-view-v40.js"' not in src:
    start = src.index('<section id="sty-v3-preview"')
    end = src.index('<!-- sty-v3-end -->',start)
    src = src[:start]+'<script async fetchpriority="high" src="/sty-product-view-v40.js"></script>'+src[end:]
    src = src.replace('/sty-preview-v39.js','/sty-product-view-v40.js')
    src = src.replace('body:has(#sty-v3-preview) #sty-final-preview','body[data-sty-storefront=product] #sty-final-preview')
    css = """<style>
#app .sty-pending40{display:contents}
#app .sty-pending40 .main-photo{width:100%;height:clamp(240px,35vw,420px);object-fit:contain}
#app .sty-price40{font-size:28px!important;margin:14px 0 0!important;color:#0f1111!important}
#app .sty-status40{font-size:15px;line-height:1.5;margin:0 0 14px}
#app :is(.sty-retry40,.sty-save40){display:block;width:100%;padding:9px 12px!important;margin:10px 0 0;border:1px solid #87949c!important;border-radius:24px!important;background:white!important;color:#172433!important;cursor:pointer}
</style>"""
    src = src.replace('</head>',css+'</head>',1)
    page.write_text(src.replace('/styvoa-product-direct-checkout-v14.js','/sty-product-live-v40.js'))
live = (root/'styvoa-product-direct-checkout-v14.js').read_bytes()
if sha256(live).hexdigest()!='8d79141f589577532bdae075de31bf7ff96e8ea6128fcfce8610a22c7990c1aa':
    raise ValueError('Unexpected product module')
before = "const snap=await getDocFromServer(doc(db,'public_products',id));detail("
after = "const snap=await stySourceDeadline(getDocFromServer(doc(db,'public_products',id)),12000);detail("
assert live.decode().count(before)==1
(root/'sty-product-live-v40.js').write_text(live.decode().replace(before,after))
(root/'sty-product-view-v40.js').write_bytes(Path(__file__).with_name('product.js').read_bytes())
