"""Upgrade the verified V34 storefront. No Auth provider or Firestore rule changes."""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
public = Path(sys.argv[1]).resolve()
def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError('Unexpected build near ' + old[:60])
    return src.replace(old, new, 1)

def between(src, left, right, new):
    start = src.index(left)
    end = src.index(right, start)
    return src[:start] + new + src[end:]

account = 'account-profile-0bccf610528200e6.js'
checkout = 'styvoa-checkout-secure-v34.js'
newaccount = 'styvoa-account-v36.js'
newcheckout = 'styvoa-checkout-secure-v35.js'
a = (public/account).read_text()
a = once(a, 'signInWithPopup,linkWithPopup', 'signInWithPopup,signInWithCredential,linkWithPopup')
a = between(a, "$('google').onclick=", 'let savedProfile=', (root/'login.js').read_text())
a = between(a, 'onAuthStateChanged(auth,async u=>', 'import {onIdTokenChanged', 'onAuthStateChanged(auth,displayAccount);\n')
h = (public/'account.html').read_text().replace('styvoa-account-v35.js',newaccount)
if 'id="sty-login-v35"' not in h:
    h = once(h, '</head>', '<style id="sty-login-v35">'+(root/'login.css').read_text()+'</style></head>')
    h = between(h, '<a class="guest-shop"', '</section>', """<p class="login-help"><a href="/payment.html?check=saved">Check last payment in this tab</a><a href="/help.html">Need help signing in?</a></p>""")
    h = between(h, '<button id="link"', '<button id="logout"', '')
    h = h.replace(account,newaccount)
    h = once(h, 'Sign in to your account', 'Sign in or create an account')
c = (public/checkout).read_text()
c = once(c,'getAuth,signInAnonymously','getAuth')
c = once(c, next(line for line in c.splitlines() if line.startswith('async function guestUid()')), (root/'gate.js').read_text())
c = c.replace('guestUid()', 'memberUid()')
c = once(c,"if(location.pathname==='/checkout.html')checkoutAuth=getAuth(firebaseApp);",
    "if(location.pathname==='/checkout.html'){checkoutAuth=getAuth(firebaseApp);if(!await requireLogin())return;}")
c = once(c, "const memberUID=member?.uid||'';", """if (!member) { location.reload(); return; }
  const memberUID=member.uid;""")
c = once(c, "member?'Checkout':'Guest checkout'", "'Checkout'")
c = once(c, "(memberUID||'guest')", "memberUID")
c = once(c, 'const resumePayU = canResumeOrder(old, lines);',
         'const resumePayU = old?.ownerUid === signedCustomer()?.uid && canResumeOrder(old, lines);')
c = once(c, 'const matches = address => canResumeOrder(pending, lines)', 'const matches = address => pending?.ownerUid === memberUID && canResumeOrder(pending, lines)')
c = once(c, 'pending = { requestId, address,', 'pending = { ownerUid:memberUID, requestId, address,')
c = once(c, 'if (checkoutAuth.currentUser?.uid !== identity.uid)', 'if (identity.uid !== memberUID || signedCustomer()?.uid !== memberUID)')
c = once(c, "await setDoc(doc(db, 'checkout_requests', requestId), order);", """if (signedCustomer()?.uid !== memberUID) throw Error('Please sign in again.');
          await setDoc(doc(db, 'checkout_requests', requestId), order);""")
c = once(c, 'if (checkoutAuth.currentUser?.uid !== user.uid)', 'if (signedCustomer()?.uid !== user.uid || draft.ownerUid !== user.uid)')
c = once(c, 'document.body.append(form);\nform.submit();', """if (signedCustomer()?.uid !== user.uid) throw Error('Please sign in again.');
document.body.append(form);
form.submit();""")
page = (public/'checkout.html').read_text().replace(checkout,newcheckout)
for html, module in [(page,newcheckout),(h,newaccount)]:
    if html.count('src="/'+module+'"') != 1 or 'href="/'+module+'"' not in html:
        raise ValueError('Missing signed-in module '+module)
if 'signInAnonymously' in c or 'Guest checkout' in c or 'Shop as a guest' in h or "$('link')" in a:
    raise ValueError('Guest flow still present')
for name,data in [(newaccount,a),(newcheckout,c),('account.html',h),('checkout.html',page)]:
    (public/name).write_text(data)
print('V36 login and signed-in checkout staged')
