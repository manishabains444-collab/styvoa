"""Stage a single-page Buy Now flow using the current checkout and PayU signer."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
BASE = "styvoa-checkout-fast-picker-v20.js"
PREVIOUS = ("styvoa-checkout-secure-v21.js", "styvoa-checkout-secure-v22.js", "styvoa-checkout-secure-v23.js", "styvoa-checkout-secure-v24.js", "styvoa-checkout-secure-v25.js", "styvoa-checkout-secure-v26.js", "styvoa-checkout-secure-v27.js", "styvoa-checkout-secure-v28.js", "styvoa-checkout-secure-v29.js", "styvoa-checkout-secure-v31.js", "styvoa-checkout-secure-v32.js", "styvoa-checkout-secure-v33.js")
NEXT = "styvoa-checkout-secure-v34.js"


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected checkout source near " + old[:90])
    return source.replace(old, new, 1)


def stage(public,worker):
    worker=worker.rstrip('/')
    if not re.fullmatch(r'https://styvoa-upi\.[a-z0-9-]+\.workers\.dev',worker):
        raise ValueError('Expected the styvoa-upi Worker URL')
    source = (public / BASE).read_text(encoding="utf-8")
    payment = (public / "styvoa-payment-direct-v15.js").read_text(encoding="utf-8")
    matches = re.findall(r"const hashEndpoint='([^']+)'", payment)
    if len(matches) != 1 or not re.fullmatch(r"https://script\.google\.com/macros/s/[\w-]+/exec", matches[0]):
        raise ValueError("Expected existing Apps Script payment endpoint")
    prepare = (ROOT.parent / "payu" / "prepare-payment.js").read_text(encoding="utf-8")
    prepare = replace(prepare, "const payuPreference = payuMethod.value;\n", "")
    prepare = replace(prepare, "  body: new URLSearchParams({ ...requestFields, idToken, payuPreference }),",
                      "  body: new URLSearchParams({ ...requestFields, idToken, payuPreference, ...(preview ? {returnSite:'preview'} : {}) }),")
    prepare = replace(prepare, "const callback = hashEndpoint + '?action=return&ref=' + params.udf1;",
                      "const callback = hashEndpoint + '?action=return&ref=' + params.udf1 + (preview ? '&site=preview' : '');")
    prepare = replace(prepare, "form.method = 'POST';", "form.method = 'POST';\nform.target = '_self';")
    status_helper = (ROOT / "status.js").read_text()
    prepare = replace(prepare, "Object.entries({ ...required, phone: fields.phone, hash: fields.hash })",
                      "Object.entries(payuDisplayFields({ ...required, phone: fields.phone, hash: fields.hash }, payuPreference, bank))")
    prepare = replace(prepare, 'const prepared = await fetch', "if (payuPreference === 'upi' && inlineQrEnabled) return getScanPayment(requestFields,idToken);\nconst prepared = await fetch")
    helper = status_helper + (ROOT / "methods.js").read_text() + (
        "const STY_QR_SERVICE = '" + worker + "/qr';\n" + (ROOT / 'qr.js').read_text() + (ROOT / 'scan.js').read_text()) + """
const DIRECT_PAYU_ENDPOINT = '""" + matches[0] + """';
async function openDirectPayU(draft, pc, payuPreference, total, user, bank, onSigning) {
  const hashEndpoint = DIRECT_PAYU_ENDPOINT;
  const preview = location.origin === 'https://styvoa--storefront-upgrade-9jo48rcx.web.app';
  if (checkoutAuth.currentUser?.uid !== user.uid) throw Error('Your checkout session changed. Try again.');
  const idToken = await stySourceDeadline(user.getIdToken(), 8000);
  onSigning();
  const address = draft.address;
  const params = {
    key: String(pc.key).trim(), txnid: draft.requestId.slice(0,25),
    amount: (total / 100).toFixed(2), productinfo: 'Styvoa order ' + draft.requestId,
    firstname: String(address.name || 'Customer').trim().slice(0,60) || 'Customer',
    email: String(address.email || '').trim(), udf1: draft.requestId,
  };
""" + prepare + "\n}\n"
    source = replace(source, "async function checkoutPage(products,db){",
                     helper + (ROOT / "recovery.js").read_text() + "async function checkoutPage(products,db){")
    source = replace(source, """  if(old?.requestId&&!old.complete){app.append(linkTo('Resume your payment',checkoutURL('/payment.html',direct),'action primary'));return}
  if(!lines){app.append(linkTo('Review your cart','/cart.html'));return}""",
                     """  const resumePayU = canResumeOrder(old, lines);
  if (!lines) {
    app.append(e('p','Check stock and quantities in your cart. You can check out with up to five different items.'),
      linkTo('Review your cart','/cart.html','action primary'),linkTo('View orders','/account.html#orders','action'));
    return;
  }""")
    source = replace(source, "    if(step===2&&reviewActions)summary.append(reviewActions);", "    refreshPayment();")
    source = replace(source, "    status.textContent='Checking delivery…';",
                     "    checkingPin=true;refreshPayment();status.textContent='Checking delivery…';")
    source = replace(source, "    catch(err){if(id===seq)status.textContent=err.message;return false}",
                     "    catch(err){if(id===seq)status.textContent=err.message;return false}\n    finally{if(id===seq){checkingPin=false;refreshPayment()}}")
    source = replace(source, "  const saved=stored();", "  const saved=resumePayU?old.address:stored();")
    source = replace(source, "  go(payFirst&&!resumeDelivery?1:0);drawSummary();",
                     (ROOT / "direct.js").read_text(encoding="utf-8") + "  go(0);drawSummary();")
    source = replace(source, "if(!busy&&!editedAddress&&addressUnchanged&&step===0)chooseAddress(addressRows[0]||null,true);",
                     "if(!resumePayU&&!busy&&!editedAddress&&addressUnchanged&&step===0)chooseAddress(addressRows[0]||null,true);")
    page = public / "checkout.html"
    html = page.read_text(encoding="utf-8")
    entries = [f'src="/{name}"' for name in (BASE, *PREVIOUS, NEXT, "styvoa-checkout-secure-v35.js")]
    present = [entry for entry in entries if entry in html]
    if len(present) != 1 or html.count(present[0]) != 1:
        raise ValueError("Expected v20 checkout entry")
    html = re.sub(r'<script async src="/styvoa-checkout-early-choice-v(?:18|20)\.js"></script>', "", html)
    csp = re.compile(r'(connect-src [^;"]+)')
    html, count = csp.subn(lambda m: m[0] if "https://script.google.com" in m[0] else
                            m[0] + " https://script.google.com https://script.googleusercontent.com", html, count=1)
    if count != 1:
        raise ValueError("Checkout connection policy missing")
    html, count = re.subn(r'(form-action [^;"]+)', lambda m: m[0] if "https://secure.payu.in" in m[0] else
                            "form-action https://secure.payu.in" if m[0].strip() == "form-action 'none'" else
                            m[0] + " https://secure.payu.in", html, count=1)
    if count != 1:
        raise ValueError("Checkout form policy missing")
    # Hosted checkout may redirect the POST to PayU's payment-options page.
    form_policy = re.search(r'form-action [^;"]+', html)[0]
    destination = "https://api.payu.in/public/"
    if destination not in form_policy.split():
        html = replace(html, form_policy, form_policy + " " + destination)
    html = csp.sub(lambda m:m[0] if worker in m[0].split() else m[0]+" "+worker,html,count=1)
    payment_page = public / "payment.html"
    payment_html = payment_page.read_text(encoding="utf-8")
    new_payment = "styvoa-payment-direct-v19.js"
    if not payment.rstrip().endswith("start();"):
        raise ValueError("Unexpected payment bootstrap")
    payment = (payment.rstrip()[:-len("start();")] + "\n" + status_helper +
               "\nconst STATUS_ENDPOINT = '" + matches[0] + "';\n" +
               (ROOT / "payment-route.js").read_text())
    payment_html, n = re.subn(r'src="/styvoa-payment-direct-v(?:15|16|17|18|19)\.js"',
                              f'src="/{new_payment}"', payment_html)
    if n != 1:
        raise ValueError("Expected the direct PayU payment module")
    (public / new_payment).write_text(payment, encoding="utf-8")
    payment_page.write_text(payment_html, encoding="utf-8")
    (public / NEXT).write_text(source, encoding="utf-8")
    for origin in ("https://script.google.com", "https://script.googleusercontent.com", "https://secure.payu.in"):
        tag = f'<link rel="preconnect" href="{origin}">'
        if tag not in html:
            html = replace(html, "</head>", tag + "\n</head>")
    css = (ROOT / "methods.css").read_text()
    html = re.sub(r'<style id="sty-payment-modes">.*?</style>\n?', '', html, flags=re.S)
    html = replace(html, "</head>", '<style id="sty-payment-modes">' + css + '</style>\n</head>')
    page.write_text(html.replace(present[0], f'src="/{NEXT}"'), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument('--worker',required=True)
    args=parser.parse_args()
    stage(args.public,args.worker)
