// Old links can lead here before payment. Only a matching return may verify payment.
function routePayment() {
  const query = new URLSearchParams(location.search);
  const draft = readDraft();
  if (query.has('ref') || query.has('payu')) {
    if (!paymentReturnDraft()) {
      app.replaceChildren(e('h1','Check your order'),
        e('p','This payment reference does not match the current checkout. Check your orders before paying again.'),
        linkTo('View orders','/account.html#orders','action primary'));
      return;
    }
    // A return flag is never proof of payment. Verify both outcomes.
    document.title = 'Order payment | Styvoa';
    renderPaymentStatus(app, draft, STATUS_ENDPOINT);
    return;
  }
  if (query.get('check')==='saved') {
    if (draft?.live===true && /^[a-f0-9]{32}$/.test(draft.requestId||'') &&
        (draft.method==='payu'||draft.complete===true)) {
      document.title='Payment status | Styvoa';
      renderPaymentStatus(app,draft,STATUS_ENDPOINT);
    } else {
      app.replaceChildren(e('h1','No saved payment in this tab'),
        e('p','Open the original checkout tab or contact support with your order reference.'),
        linkTo('View orders','/account.html#orders','action'),linkTo('Get help','/help.html','action'));
    }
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
