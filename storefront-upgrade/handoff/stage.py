"""Stage checkout speed and PayU return recovery on the known live modules."""

import argparse
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
PAYMENT = "styvoa-payment-picker-v12.js"
UPDATED_PAYMENT = "styvoa-payment-handoff-v13.js"

speed = runpy.run_path(str(ROOT.parent / "checkout" / "stage.py"))
replace_once = speed["replace_once"]


def patch_payment(source):
    start = source.index("function checkoutItems(products)")
    end = source.index("\n", start)
    source = source[:start] + """function paymentReturnDraft(){
  const q=new URLSearchParams(location.search), draft=readDraft();
  if(!draft || !/^[a-f0-9]{32}$/.test(draft.requestId||'') ||
     q.get('ref')!==draft.requestId || !['failure','success'].includes(q.get('payu')) ||
     draft.method!=='payu' || !Array.isArray(draft.items) || !draft.items.length ||
     draft.items.length>5 || draft.items.some(x=>!x || !validId(x.id) ||
       !Number.isInteger(x.qty) || x.qty<1 || x.qty>MAX_QTY ||
       !Number.isSafeInteger(x.unit) || x.unit<=0) ||
     new Set(draft.items.map(x=>x.id)).size!==draft.items.length) return null;
  return draft;
}
function paymentSelection(){
  const original=paymentReturnDraft();
  return original ? original.items : (buySelection() ? [buySelection()] : readCart());
}
function paymentItemsMatch(current, saved){
  return Array.isArray(current) && Array.isArray(saved) && current.length===saved.length &&
    current.every(line=>saved.some(item=>item && item.id===line.id &&
      item.qty===line.qty && item.unit===line.unit));
}
""" + source[start:end].replace(
        "direct?[direct]:readCart()", "location.pathname==='/payment.html'?paymentSelection():direct?[direct]:readCart()",
    ) + source[end:]
    source = replace_once(
        source,
        "!draft||!items||JSON.stringify(items)!==JSON.stringify(draft.items)",
        "!draft||!paymentItemsMatch(items,draft.items)",
    )
    source = replace_once(
        source, "app.append(e('p','Return to checkout to review current prices and delivery.'));return",
        """app.append(e('p',!draft?'No checkout is saved in this tab. Open checkout in the original tab or start from your cart.':
      'The current products, quantities or prices differ from your saved checkout. Review the order again before paying.'));
      if(draft?.requestId)app.append(e('p','Saved order reference: '+draft.requestId));return""",
    )
    source = replace_once(
        source, "&&!buySelection()&&!readCart().length){",
        "&&!buySelection()&&!readCart().length&&!(location.pathname==='/payment.html'&&paymentReturnDraft())){",
    )
    source = replace_once(
        source, "const direct=buySelection(),items=direct?[direct]:readCart();const snaps=",
        "const direct=buySelection(),items=location.pathname==='/payment.html'?paymentSelection():direct?[direct]:readCart();const snaps=",
    )
    return source


def stage(public):
    page = public / "payment.html"
    html = page.read_text(encoding="utf-8")
    old = f'src="/{PAYMENT}"'
    new = f'src="/{UPDATED_PAYMENT}"'
    if html.count(old) + html.count(new) != 1:
        raise ValueError("Payment page is not using the expected v12 module")
    candidate = patch_payment((public / PAYMENT).read_text(encoding="utf-8"))
    speed["stage"](public)
    (public / UPDATED_PAYMENT).write_text(candidate, encoding="utf-8")
    page.write_text(html.replace(old, new), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    stage(parser.parse_args().public)
