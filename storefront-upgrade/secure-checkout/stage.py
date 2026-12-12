"""Stage a single-page Buy Now flow using the current checkout and PayU signer."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
BASE = "styvoa-checkout-fast-picker-v20.js"
PREVIOUS = ("styvoa-checkout-secure-v21.js", "styvoa-checkout-secure-v22.js", "styvoa-checkout-secure-v23.js", "styvoa-checkout-secure-v24.js")
NEXT = "styvoa-checkout-secure-v25.js"


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected checkout source near " + old[:90])
    return source.replace(old, new, 1)


def stage(public):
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
    helper = """
const DIRECT_PAYU_ENDPOINT = '""" + matches[0] + """';
async function openDirectPayU(draft, pc, payuPreference, total, user) {
  const hashEndpoint = DIRECT_PAYU_ENDPOINT;
  const preview = location.origin === 'https://styvoa--storefront-upgrade-9jo48rcx.web.app';
  if (checkoutAuth.currentUser?.uid !== user.uid) throw Error('Your checkout session changed. Try again.');
  const idToken = await stySourceDeadline(user.getIdToken(), 8000);
  const address = draft.address;
  const params = {
    key: String(pc.key).trim(), txnid: draft.requestId.slice(0,25),
    amount: (total / 100).toFixed(2), productinfo: 'Styvoa order ' + draft.requestId,
    firstname: String(address.name || 'Customer').trim().slice(0,60) || 'Customer',
    email: String(address.email || '').trim(), udf1: draft.requestId,
  };
""" + prepare + "\n}\n"
    source = replace(source, "async function checkoutPage(products,db){", helper + "async function checkoutPage(products,db){")
    source = replace(source, "  if(old?.requestId&&!old.complete){", """  const resumePayU=Boolean(direct&&old?.requestId&&!old.complete&&old.live===true&&old.method==='payu'&&old.address&&
    Array.isArray(old.items)&&old.items.length===1&&old.items[0].id===direct.id&&old.items[0].qty===direct.qty);
  if(old?.requestId&&!old.complete&&!resumePayU){""")
    source = replace(source, "  const saved=stored();", "  const saved=resumePayU?old.address:stored();")
    source = replace(source, "  go(payFirst&&!resumeDelivery?1:0);drawSummary();",
                     (ROOT / "direct.js").read_text(encoding="utf-8") + "  go(direct?0:payFirst&&!resumeDelivery?1:0);drawSummary();")
    source = replace(source, "if(!busy&&!editedAddress&&addressUnchanged&&step===0)chooseAddress(addressRows[0]||null,true);",
                     "if(!resumePayU&&!busy&&!editedAddress&&addressUnchanged&&step===0)chooseAddress(addressRows[0]||null,true);")
    page = public / "checkout.html"
    html = page.read_text(encoding="utf-8")
    entries = [f'src="/{name}"' for name in (BASE, *PREVIOUS, NEXT)]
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
    (public / NEXT).write_text(source, encoding="utf-8")
    for origin in ("https://script.google.com", "https://script.googleusercontent.com", "https://secure.payu.in"):
        tag = f'<link rel="preconnect" href="{origin}">'
        if tag not in html:
            html = replace(html, "</head>", tag + "\n</head>")
    page.write_text(html.replace(present[0], f'src="/{NEXT}"'), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    stage(parser.parse_args().public)
