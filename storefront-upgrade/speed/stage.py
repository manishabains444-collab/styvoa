"""Upgrade V38 in the temporary Firebase release directory, preserving live checks."""
from pathlib import Path
import sys, hashlib

base = Path(__file__).resolve().parent
public = Path(sys.argv[1])
def read(name, digest=None):
    data = (public/name).read_bytes()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Unexpected source: "+name)
    return data.decode()

def change(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError("Unexpected markup near "+old[:50])
    return s.replace(old,new)

stock = 'storefront-stock-status-3c95d4f1fac003e6.js'
blank = 'styvoa-blank-product-v3.js'
shop = read('shop.html')
product = read('product.html')
if '/sty-stock-v39.js' not in shop:
    shop = change(shop,stock+'?v=sty-payfix-v3','sty-stock-v39.js',2)
    shop = change(shop,'sty-marketplace-catalog-v34.js','sty-catalog-v39.js')
    product = change(product,'defer src="/'+blank+'?v=sty-payfix-v3"', 'async fetchpriority="high" src="/sty-preview-v39.js"')
    for name, page, module in [('shop.html',shop,'sty-stock-v39.js'),('product.html',product,'styvoa-product-direct-checkout-v14.js')]:
        hint = '<link rel="modulepreload" href="/'+module+'">'
        page = change(page,hint,'')
        early = hint+'<link rel="preconnect" href="https://www.google.com">'
        for sdk in ['app','app-check','firestore','auth']:
            early += '<link rel="modulepreload" href="https://www.gstatic.com/firebasejs/13.4.0/firebase-'+sdk+'.js" crossorigin>'
        if name=='product.html':
            early += '<link rel="preload" as="script" href="/sty-preview-v39.js" fetchpriority="high">'
        (public/name).write_text(change(page,'<title>',early+'<title>'))

catalog = read('sty-marketplace-catalog-v34.js')
catalog = change(catalog,'more.hidden = matches <= limit;', 'if (more.hidden !== (matches <= limit)) more.hidden = matches <= limit;')
(public/'sty-catalog-v39.js').write_text(catalog)

js = read(stock,'68f8e9995d0a8f74c3f0b0a9edce5d266895085e39f607b6d47b834452ada3f8')
js = change(js,'query,limit,startAfter,','query,limit,startAfter,startAt,endBefore,orderBy,documentId,')
start = js.index('    const rows = [];',js.index('const refreshCatalog = async'))
end = js.index('    const search = instantShop',start)
js = js[:start]+"""    const cards = new Map();
    for (const card of instantShop.querySelectorAll('a.card[href]')) {
      const id = new URL(card.href).searchParams.get('id');
      if (id && /^[a-zA-Z0-9_-]+$/.test(id)) cards.set(id,card);
    }
    const docs = await loadRanges(collection(db,'public_products'), [...cards.keys()], batch => {
      for (const d of batch) {
        const card = cards.get(d.id), p = map(d);
        if (!card || !valid(p)) continue;
        const node = card.querySelector('.sty-stock');
        if (node) node.replaceWith(stySourceStockNode(p));
      }
    });
    const rows = docs.map(map).filter(valid);
""" +js[end:]
(public/'sty-stock-v39.js').write_text(js+'\n'+(base/'ranges.js').read_text())

preview = read(blank,'6870f266e29cacf8726eca7c8a18e01829e72d9a7adae1ce4e1e08537b6aaa9c')
preview = change(preview,"if(document.readyState==='loading')","if(product && preview() && $('#sty-v3-data')) start();else if(document.readyState==='loading')")
preview = change(preview,"im.src=row.image;","im.fetchPriority='high';im.src=row.image;")
(public/'sty-preview-v39.js').write_text(preview)
