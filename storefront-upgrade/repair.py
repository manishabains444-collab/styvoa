"""Apply storefront fixes to the staged preview and a temporary Firebase config."""
import json
from pathlib import Path
import re
import sys

public = Path(sys.argv[1]).resolve()
config = Path(sys.argv[2]).resolve()
root = public.parent
if config.parent != root or config.name == 'firebase.json':
    raise ValueError('Use a temporary config beside firebase.json')
settings = json.loads((root / 'firebase.json').read_text())
hosting = settings['hosting']
if not isinstance(hosting, dict) or (root / hosting['public']).resolve() != public:
    raise ValueError('Unexpected preview hosting directory')
redirects = hosting.setdefault('redirects', [])
if not hosting.get('cleanUrls') and not any(rule.get('source') == '/shop' for rule in redirects):
    redirects.insert(0, dict(source='/shop', destination='/shop.html', type=302))

changes = {}
for page in ('shop', 'product', 'checkout', 'payment', 'account', 'cart', 'index'):
    path = public / (page + '.html')
    html = re.sub(r'<!--sty34:start-->.*?<!--sty34:end-->', '', path.read_text(), flags=re.S)
    additions = []
    if page == 'shop':
        html = html.replace('/sty-marketplace-catalog-v2.js', '/sty-marketplace-catalog-v34.js')
        if html.count('/sty-marketplace-catalog-v34.js') != 1:
            raise ValueError('Check shop catalog script')
    if page == 'product':
        additions.append('<style>body:has(#sty-v3-preview) #sty-final-preview{display:none!important}</style>')
    if page == 'account' and 'id="sty-guest-check"' not in html and 'id="sty-login-v35"' not in html:
        anchor = 'Already ordered as a guest?</summary>'
        if anchor not in html:
            raise ValueError('Check guest account section')
        html = html.replace(anchor, anchor + '<p id="sty-guest-check"><a href="/payment.html?check=saved">Check last payment in this tab</a></p><p>Using another device? <a href="/help.html#raise-ticket">Contact support</a> with your order reference.</p>', 1)
    primary = re.search(r'<script type="module" src="(/[^"]+)"', html)
    urls = [primary[1]] if primary else []
    if page == 'checkout':
        checkout = (public / 'styvoa-checkout-secure-v34.js').read_text()
        urls.extend(re.findall(r"^import .*?from '(https://www\.gstatic\.com/firebasejs/[^']+)'", checkout, re.M))
    for url in dict.fromkeys(urls):
        if 'rel="modulepreload" href="' + url + '"' not in html:
            additions.append(f'<link rel="modulepreload" href="{url}">')
    if '</head>' not in html:
        raise ValueError(page)
    block = '<!--sty34:start-->' + ''.join(additions) + '<!--sty34:end-->'
    changes[path] = html.replace('</head>', block + '</head>', 1)
changes[public / 'sty-marketplace-catalog-v34.js'] = Path(__file__).with_name('catalog.js').read_text()
for path, content in changes.items():
    path.write_text(content)
config.write_text(json.dumps(settings, indent=2))
