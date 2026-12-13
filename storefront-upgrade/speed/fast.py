"""V43: prioritize first paint without changing prices, stock or authentication."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
helpers = ['sty-source-ui-v1.js', 'sty-final-target-v2.js', 'sty-targeted-v9.js']
bundle = 'sty-ui-v43.js'
(root / bundle).write_text('\n;\n'.join((root / name).read_text() for name in helpers))
firebase = ''.join(
    f'<link rel="modulepreload" href="https://www.gstatic.com/firebasejs/13.4.0/firebase-{name}.js" crossorigin>'
    for name in ['app', 'app-check', 'firestore', 'auth']
)


def once(html, old, new):
    if html.count(old) != 1:
        raise ValueError('Unexpected source for ' + old)
    return html.replace(old, new)


for page in ['index', 'shop', 'product', 'cart']:
    path = root / (page + '.html')
    html = path.read_text()
    hints = f'<link rel="preload" href="/{bundle}" as="script" fetchpriority="low">'
    # These independent UI helpers operate on the already parsed app and header.
    for name in helpers:
        html = once(html, f'<script src="/{name}"></script>',
                    f'<script async src="/{bundle}"></script>' if name == helpers[0] else '')
    if page == 'index':
        hints = '<link rel="preload" as="image" href="/images/styvoa-white-sky-room.webp" fetchpriority="high">' + hints
        for css in ['tour/pannellum.css', 'styles/styvoa-studio-colours-v1.css', 'styles/styvoa-atelier-822ef255bc17.css']:
            rules = (root / css).read_text()
            if '</style' in rules.lower() or re.search(r"""url\(['"]?(?!data:|/)[a-zA-Z.][^:)]*\)""", rules):
                raise ValueError('Unexpected CSS dependency in ' + css)
            html = once(html, f'<link rel="stylesheet" href="/{css}">', '<style>' + rules + '</style>')
    if page in ['index','cart']:
        hints += firebase + '<link rel="preconnect" href="https://www.google.com">'
    if page == 'shop':
        # Filter the static cards without waiting behind analytics or Firebase imports.
        hints = '<link rel="preload" as="script" href="/sty-catalog-v42.js" fetchpriority="high">' + hints
        html = once(html, '<script defer src="/sty-catalog-v42.js">', '<script async fetchpriority="high" src="/sty-catalog-v42.js">')
        html = re.sub(r'loading="eager" fetchpriority="(high|auto)"', 'loading="lazy"', html)
        # Permit decoding visible images independently of rendering text.
        stock = (root / 'sty-stock-v42.js').read_text()
        stock = once(stock, "const im=image(p.photos[0],p.name);im.loading='lazy';",
                     "const im=e('img');im.alt=p.name;im.loading='lazy';im.decoding='async';im.src=p.photos[0];")
        (root / 'sty-stock-v43.js').write_text(stock)
        html = html.replace('/sty-stock-v42.js', '/sty-stock-v43.js')
    # Start the existing price check as soon as its module and page markup are ready.
    if page in ['product', 'shop', 'cart']:
        src = {'shop':'sty-stock-v43.js','product':'sty-product-live-v42.js','cart':'sty-cart-v42.js'}[page]
        marker = f'<script type="module" src="/{src}">'
        if html.index(marker) < html.index('id="app"'):
            raise ValueError('Expected app markup before module')
        html = once(html, marker, f'<script async type="module" src="/{src}">')
    html = html.replace('<style>', hints + '<style>', 1)
    if hints not in html or html.index(hints) > html.index('</head>'):
        raise ValueError('Expected early resource hints')
    path.write_text(html)
