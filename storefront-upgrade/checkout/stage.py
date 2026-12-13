"""Stage faster checkout startup against the deployed v18 delivery module."""

import argparse
from pathlib import Path

CURRENT = "styvoa-checkout-fast-picker-v18.js"
UPDATED = "styvoa-checkout-fast-picker-v19.js"


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Checkout source differs at: " + old.splitlines()[0][:100])
    return source.replace(old, new, 1)


def patch(source):
    source = replace_once(
        source, "stage='App Check token';await",
        "if(location.pathname==='/checkout.html')checkoutAuth=getAuth(firebaseApp);stage='App Check token';await",
    )
    source = replace_once(
        source,
        "else if(location.pathname==='/checkout.html'){checkoutAuth=getAuth(firebaseApp);checkoutPage(products,db);}",
        "else if(location.pathname==='/checkout.html'){await checkoutPage(products,db);}",
    )
    source = replace_once(
        source,
        "  if(member){\n    const result=await Promise.allSettled([getDocsFromServer(addressBook),getDocFromServer(doc(db,'customer_profiles',member.uid))]);",
        """  async function loadSavedAddresses(){
    const result=await Promise.allSettled([
      stySourceDeadline(getDocsFromServer(addressBook),8000),
      stySourceDeadline(getDocFromServer(doc(db,'customer_profiles',member.uid)),8000)
    ]);""",
    )
    source = replace_once(source, "  const defaultContact={", "  const defaultContact=()=>({")
    source = replace_once(source, "email:member?.email||''};", "email:member?.email||''});")
    source = replace_once(source, "...defaultContact,...row.data,email:member.email||defaultContact.email", "...defaultContact(),...row.data,email:member.email||defaultContact().email")
    source = replace_once(source, "...defaultContact,...(restore?saved:{})", "...defaultContact(),...(restore?saved:{})")
    source = replace_once(
        source,
        """    if(addressLoadError)addressChoice.append(e('p','Saved addresses could not be loaded. Refresh to retry, or add a new address.','muted'));
    else if(!addressRows.length)addressChoice.append(e('p','No saved addresses yet. Add your delivery address below.','muted'));
    addressChoice.append(choices);form.prepend(addressChoice);form.append(saveLabel);""",
        """    addressChoice.append(savedAddressStatus,choices);form.prepend(addressChoice);form.append(saveLabel);""",
    )
    source = replace_once(source, "  if(member){\n    addressChoice.append", """  const savedAddressStatus=e('p','Loading saved addresses…','muted');
  savedAddressStatus.setAttribute('role','status');
  let editedAddress=false;
  form.addEventListener('input',()=>{editedAddress=true});
  if(member){
    addressChoice.append""")
    source = replace_once(
        source,
        "  go(payFirst&&!resumeDelivery?1:0);drawSummary();if(member){chooseAddress(addressRows[0]||null,true)}else if(inputs.pin.value)checkPin();",
        """  go(payFirst&&!resumeDelivery?1:0);drawSummary();
  if(member){
    chooseAddress(null,true);
    const initialAddress=values();
    void loadSavedAddresses().then(()=>{
      if(!app.contains(form)&&step===0)return;
      savedAddressStatus.textContent=addressLoadError
        ? 'Saved addresses could not be loaded. You can enter your delivery address.'
        : addressRows.length ? '' : 'No saved addresses yet.';
      const addressUnchanged=Object.entries(values()).every(([key,value])=>value===initialAddress[key]);
      if(!busy&&!editedAddress&&addressUnchanged&&step===0)chooseAddress(addressRows[0]||null,true);
      else renderAddresses();
    });
  }else if(inputs.pin.value)void checkPin();""",
    )
    source = replace_once(source, "try{const result=await quoteDelivery(db,pin);if(id!==seq)", "try{const result=await stySourceDeadline(quoteDelivery(db,pin),8000);if(id!==seq)")
    return source


def stage(public):
    page = public / "checkout.html"
    html = page.read_text(encoding="utf-8")
    if html.count(f'src="/{CURRENT}"') + html.count(f'src="/{UPDATED}"') != 1:
        raise ValueError("Checkout is not using the expected v18 module")
    candidate = patch((public / CURRENT).read_text(encoding="utf-8"))
    (public / UPDATED).write_text(candidate, encoding="utf-8")
    page.write_text(html.replace(f'src="/{CURRENT}"', f'src="/{UPDATED}"'), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    stage(parser.parse_args().public)
