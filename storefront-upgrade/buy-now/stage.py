"""Stage a compact, choice-first Buy Now flow on the current checkout preview."""

import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
EARLY = "styvoa-checkout-early-choice-v18.js"
MAIN = "styvoa-checkout-fast-picker-v19.js"
EARLY_NEW = "styvoa-checkout-early-choice-v20.js"
MAIN_NEW = "styvoa-checkout-fast-picker-v20.js"
PRODUCT = "storefront-stock-status-0302fb0dc5acf0ce.js"
PRODUCT_NEW = "styvoa-product-direct-checkout-v14.js"


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected checkout source near " + old[:85])
    return source.replace(old, new, 1)


def early(source):
    source = replace(source, "choice:'all'", "choice:''")
    source = replace(source, "Pay by any UPI app','Google Pay, PhonePe, Paytm or another UPI app",
                     "Scan and pay with UPI','PayU shows the QR after you review your total")
    source = replace(source, ",['all','···','See all options on PayU','Choose any available method at PayU']", "")
    source = replace(source, "state.choice=key", "state.choice=key;button.disabled=false")
    source = replace(source, "button.type='button';button.addEventListener", "button.type='button';button.disabled=true;button.addEventListener")
    return replace(source, """  bar.append(button);app.replaceChildren(make('h1','Choose a payment method'),intro,picker,bar)""",
                   """  bar.append(button);
  const summary=make('aside',null,'cart-summary');
  summary.append(make('h2','Order summary'),make('p','Delivery charge and total appear after the PIN check.'));
  const content=make('section',null,'sty-payment-content');
  content.append(intro,picker,bar);
  const layout=make('div',null,'cart-layout');
  layout.append(content,summary);
  app.replaceChildren(make('h1','Secure checkout'),layout)""")


def main(source):
    source = replace(source, "['upi','card','banking','all'].includes(early?.choice)?early.choice:'all'",
                     "['upi','card','banking'].includes(early?.choice)?early.choice:''")
    source = replace(source, "['More ways to pay',['banking','all']]", "['Net Banking',['banking']]")
    source = replace(source, "upi:'Pay by any UPI app',card:", "upi:'Scan and pay with UPI',banking:'Net Banking',card:")
    source = replace(source, "input.addEventListener('change',()=>{payuPreference=id});",
                     "input.addEventListener('change',()=>{payuPreference=id;next.disabled=false});")
    return replace(source, """const bar=e('div',undefined,'sty-pay-bar');bar.append(next);""",
                   """next.disabled=!payuPreference;
        const bar=e('div',undefined,'sty-pay-bar');bar.append(next);""")


def stage_product(public):
    page = public / "product.html"
    html = page.read_text(encoding="utf-8")
    updated = f'src="/{PRODUCT_NEW}"'
    if html.count(updated) == 1 and (public / PRODUCT_NEW).is_file():
        return
    entry = re.compile(r'src="/' + re.escape(PRODUCT) + r'(?:\?[^"]*)?"')
    matches = entry.findall(html)
    if len(matches) != 1:
        raise ValueError("Product page is not using the expected preview storefront module")
    source = (public / PRODUCT).read_text(encoding="utf-8")
    old = "action('Buy Now',()=>{location.assign('/cart.html?buy='+encodeURIComponent(p.id)+'&qty='+qty)}"
    new = old.replace("/cart.html?buy=", "/checkout.html?buy=")
    (public / PRODUCT_NEW).write_text(replace(source, old, new), encoding="utf-8")
    page.write_text(replace(html, matches[0], updated), encoding="utf-8")


def stage(public):
    page = public / "checkout.html"
    html = page.read_text(encoding="utf-8")
    for current, updated in [(EARLY, EARLY_NEW), (MAIN, MAIN_NEW)]:
        old, new = f'src="/{current}"', f'src="/{updated}"'
        if html.count(old) + html.count(new) != 1:
            raise ValueError("Unexpected checkout module: " + current)
        html = html.replace(old, new)
    html = re.sub(r'<style id="sty-buy-now">.*?</style>\n?', "", html, flags=re.S)
    css = (ROOT / "checkout.css").read_text(encoding="utf-8")
    html = replace(html, "</head>", f'<style id="sty-buy-now">\n{css}</style>\n</head>')
    first = early((public / EARLY).read_text(encoding="utf-8"))
    later = main((public / MAIN).read_text(encoding="utf-8"))
    stage_product(public)
    (public / EARLY_NEW).write_text(first, encoding="utf-8")
    (public / MAIN_NEW).write_text(later, encoding="utf-8")
    page.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    stage(parser.parse_args().public)
