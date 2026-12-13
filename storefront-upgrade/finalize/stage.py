"""Upgrade verified Styvoa V41 storefront files in the temporary hosting tree."""
from pathlib import Path
import sys
import json
from xml.etree import ElementTree as ET

root = Path(sys.argv[1])


def change(text, before, after):
    if before not in text:
        raise ValueError('Unexpected source near ' + before[:60])
    return text.replace(before, after)


def module(page, source, target, transform):
    path = root / (page + '.html')
    html = change(path.read_text(), '/' + source, '/' + target)
    js = (root / source.split('?')[0]).read_text()
    (root / target).write_text(transform(js))
    path.write_text(html)


def catalog(js):
    js = change(js, 'const pageSize = 24;', r"""
  const department = (new URLSearchParams(location.search).get('department') || '').trim().toLowerCase();
  const savedDepartments = new Map();
  for (const row of JSON.parse(document.getElementById('sty-v3-data')?.textContent || '[]')) {
    const tail = row.search.slice(row.name.length).trim().toLowerCase();
    savedDepartments.set(row.id, tail.replace(/ (living room|bedroom|kitchen|utility|dining room|bathroom|balcony|study)$/, ''));
  }
  function belongs(card) {
    if (!department) return true;
    const category = card.dataset.department || savedDepartments.get(new URL(card.href).searchParams.get('id'));
    return category?.trim().toLowerCase() === department;
  }
  const pageSize = 24;""")
    js = change(js, "if (searchInput && state.has('q'))", "if (searchInput && !searchInput.value && state.has('q') && grid.parentElement.id === 'instant-catalog')")
    js = change(js, 'const terms = words(', r"""const heading = grid.parentElement.querySelector('h1');
    if (department && heading) {
      const title = department.replace(/(^|\s)\S/g, c => c.toUpperCase());
      if (heading.textContent !== title) heading.textContent = title;
    }
    const terms = words(""")
    js = change(js, 'const queryMatches = terms.every', 'const queryMatches = belongs(card) && terms.every')
    return change(js, "'.sty-stock, .stock-label, .stock-status'", "'[data-sty-source-live], .sty-stock, .stock-label, .stock-status'")


def live(js):
    start = js.index('const filtered=rows.filter', js.index('function shop(rows)'))
    end = js.index('const im=image(', start)
    js = js[:start] + """for(const p of rows){
    const a=e('a',undefined,'card');
    a.href=url(p);
    a.dataset.search=[p.name,p.category,p.room].filter(Boolean).join(' ');
    a.dataset.department=p.category||'';
    """ + js[end:]
    js = change(js, "const term=q.value.toLowerCase().trim();", "")
    end = js.index('if(!filtered.length)', js.index('function shop(rows)'))
    js = js[:end] + """if(!rows.length)grid.append(e('p','The product catalog is being prepared.'))}draw();return draw}""" + js[js.index('/* STYVOA_LAUNCH_V3 */', end):]
    start = js.index('    const heading = instantShop')
    return js[:start] + """    const focused = document.activeElement === search;
    shop(rows);
    const next = app.querySelector('input[type=search]');
    next.value=typed;
""" + js[js.index('    if (focused)', start):]


def stock(js):
    return change(js, "const n=e('p',stockLabel(p),cls);",
                  "const n=e('p',qtyAllowed(p,1)?'':'Out of stock',cls);n.hidden=!n.textContent;")


def cart(js):
    js = change(stock(js), "out.replaceChildren(e('p','Items total: '+money(subtotal/100)),", "out.replaceChildren(")
    js = change(js, "Enter PIN / settings unavailable", "Enter delivery PIN")
    js = change(js, "note.textContent='Enter a valid six-digit Indian PIN.'", "note.textContent=value?'Enter a valid six-digit Indian PIN.':''")
    js = change(js, "notice.textContent='Could not save quantity.'}})", "notice.textContent='Could not save quantity.'}},false,p.stock_quantity)")
    return change(js, ",e('p','Subtotal: '+money(p.price*item.qty),'cart-subtotal')",
                  ",...(item.qty>1?[e('p','Subtotal: '+money(p.price*item.qty),'cart-subtotal')]:[])")


def support(js):
    js = change(js, ',signInAnonymously', '')
    js = change(js, "$('guest').onclick=()=>signInAnonymously(auth).catch(e=>msg(e.message));", '')
    js = change(js, 'const u=user,g=gen;if(!u)return;', 'const u=user,g=gen;if(!u||u.isAnonymous)return;')
    js = change(js, "$('login').hidden=!!u;$('guest').hidden=!!u;", "$('login').hidden=!!u&&!u.isAnonymous;")
    return change(js, """if(!u){msg('Sign in or continue as guest to submit a private request.');return}$('form').hidden=false;msg(u.isAnonymous?'Guest session: retain this browser session to see replies.':'Submit a request or check replies.');""",
                  """if(!u||u.isAnonymous){msg('Sign in to submit a private request.');if(u?.isAnonymous)await tickets(u,g);return}$('form').hidden=false;msg('Submit a request or check replies.');""")


shop = root / 'shop.html'
html = change(shop.read_text(), '<script type="module" src="/sty-departments.js"></script>', '')
start = html.index('<script>(()=>{const list=document.getElementById("instant-catalog")')
shop.write_text(html[:start] + html[html.index('</script>', start)+9:])
module('shop', 'sty-stock-v41.js', 'sty-stock-v42.js', live)
module('shop', 'sty-catalog-v39.js', 'sty-catalog-v42.js', catalog)
module('shop', 'styvoa-blank-product-v3.js?v=sty-payfix-v3', 'sty-wishlist-v42.js',
       lambda s: change(s,'productPreview();filterSearch();','productPreview();'))
module('product', 'sty-product-live-v40.js', 'sty-product-live-v42.js', stock)
module('cart', 'storefront-stock-status-44d4874d2ed42361.js?v=sty-payfix-v3', 'sty-cart-v42.js', cart)
module('help', 'help.js?v=launch1', 'sty-help-v42.js', support)
module('design-payment', 'design-payment.js', 'sty-design-payment-v42.js',
       lambda s: change(s, 'original guest browser', 'original browser'))

footer = ('India only · Prepaid orders · UPI / bank transfer when enabled · Payments verified manually.',
          'India only · Prepaid shopping via PayU · No cash on delivery')
payment = 'Product orders are prepaid through PayU. Available methods are shown at checkout. Cash on delivery is not available.'
for name, edits in {
    'index': [footer, ('Prepaid UPI or bank transfer; no cash on delivery. Payment is verified manually.', payment),
              ('View requests linked to your current account or guest session.', 'View design requests linked to your account or this browser.'),
              ('No. You can submit a guest request or use Google sign-in to keep your account history.', 'Sign in to buy products. You can send a design request without signing in.'),
              ('Could not start a guest session.', 'Could not start your request.')],
    'contact': [footer],
    'terms': [('UPI and bank transfer only; no COD.', payment)],
    'help': [('UPI or bank transfer. Cash on delivery is not available. Payment is verified before dispatch.', payment),
             ('<button id="guest" hidden>Continue as guest</button>', '')],
    'privacy': [('Google or guest sign-in links requests to your account.', 'Sign in with Google or email to access your account. Design requests made without signing in are linked to your browser session.')],
    'design-payment': [('Use the same Google or guest browser session as your request.', 'Use the same account or browser you used for your design request.')]
}.items():
    path = root / (name + '.html')
    text = path.read_text()
    for old, new in edits:
        text = change(text, old, new)
    path.write_text(text)

# Publish matching XML and plain-text sitemaps from the actual shop links.
shop_html = shop.read_text()
catalog_data = shop_html.split('id="sty-v3-data">', 1)[1].split('</script>', 1)[0]
products = [row['href'] for row in json.loads(catalog_data)]
if not products or len(set(products)) != len(products) or any(
        not path.startswith('/product.html?id=') or ('href="' + path + '"') not in shop_html
        for path in products):
    raise ValueError('Unexpected product URLs')
pages = ['/', '/shop.html', '/about.html', '/help.html', '/contact.html',
         '/privacy.html', '/terms.html', '/refund.html', '/shipping.html']
urls = ['https://styvoa.web.app' + path for path in pages + products]
tree = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
for url in urls:
    ET.SubElement(ET.SubElement(tree, 'url'), 'loc').text = url
ET.ElementTree(tree).write(root / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
(root / 'sitemap.txt').write_text('\n'.join(urls) + '\n')
