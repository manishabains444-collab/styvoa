"""Keep the deployed email configuration and change only the account login handler."""
from pathlib import Path
import sys

public = Path(sys.argv[1])
page = public / 'account.html'
html = page.read_text()
target = 'styvoa-account-v38.js'
old = target if target in html else 'styvoa-account-v37.js'
if html.count('/'+old) != 2:
    raise ValueError('Expected account module and preload')
js = (public / old).read_text()
start = js.index('function checkoutDestination(search)')
end = js.index('let savedProfile=', start)
handler = Path(__file__).with_name('login.js').read_text()
(public / target).write_text(js[:start] + handler + js[end:])
page.write_text(html.replace('/'+old, '/'+target))
