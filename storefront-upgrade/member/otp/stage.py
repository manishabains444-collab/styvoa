"""Only enable the additional login after validating the configured backend."""
import sys, re, json
from pathlib import Path
root = Path(__file__).resolve().parent
public = Path(sys.argv[1])
url = sys.argv[2].rstrip('/')
if not re.fullmatch('https://script[.]google[.]com/macros/s/[a-zA-Z0-9_-]{20,}/exec',url):
    raise ValueError('Expected the separate login Apps Script deployment')
status = json.loads(Path(sys.argv[3]).read_text())
if status.get('version') != 37 or status.get('project')=='styvoa' or not re.fullmatch('AIza[a-zA-Z0-9_-]{35}',status.get('webKey','')):
    raise ValueError('Verify isolated password project and sender setup first')
cfg = json.dumps(dict(url=url,key=status['webKey']))
html=(public/'account.html').read_text()
script=(public/'styvoa-account-v36.js').read_text()
if html.count('/styvoa-account-v36.js')!=2 or html.count('<p class="login-help">')!=1 or 'id="mail-login"' in html:
    raise ValueError('Expected login V36')
html=html.replace('/styvoa-account-v36.js','/styvoa-account-v37.js')
html=html.replace('<p class="login-help">',(root/'login.html').read_text()+'<p class="login-help">')
html=html.replace('</head>','<style id="sty-email-v37">'+(root/'login.css').read_text()+'</style></head>',1)
script=script.replace('signInWithPopup,signInWithCredential','signInWithPopup,signInWithCustomToken,signInWithCredential')
script=script.replace("provider.setCustomParameters({prompt:'select_account'});","")
script+='\n'+(root/'email.js').read_text()+'\nsetupEmailLogin('+cfg+');\n'
(public/'styvoa-account-v37.js').write_text(script)
(public/'account.html').write_text(html)
