// Old links can lead here before payment. Only a matching return may verify payment.
function routePayment() {
  const query = new URLSearchParams(location.search);
  const status = query.get('payu');
  const draft = readDraft();
  if (query.has('ref') || query.has('payu')) {
    if (!paymentReturnDraft()) {
      app.replaceChildren(e('h1','Check your order'),
        e('p','This payment reference does not match the current checkout. Check your orders before paying again.'),
        linkTo('View orders','/account.html#orders','action primary'));
      return;
    }
    if (status === 'success') return start();
    app.replaceChildren(e('h1','Payment not confirmed'),
      e('p','Check your order before trying again. Reference: ' + draft.requestId),
      linkTo('Check payment status','/payment.html?payu=success&ref=' + draft.requestId,'action primary'),
      linkTo('View orders','/account.html#orders','action'));
    return;
  }
  const direct = buySelection();
  if (direct || readCart().length) {
    location.replace(checkoutURL('/checkout.html', direct));
    return;
  }
  const item = draft?.items?.length === 1 && draft.items[0];
  if (draft?.requestId && !draft.complete && item && validId(item.id) &&
      Number.isInteger(item.qty) && item.qty > 0 && item.qty <= MAX_QTY) {
    location.replace(checkoutURL('/checkout.html',item));
    return;
  }
  app.replaceChildren(e('h1','No items selected'),linkTo('View orders','/account.html#orders','action'),
    linkTo('Shop products','/shop.html','action primary'));
}
routePayment();
