function signedCustomer() {
  const u = checkoutAuth?.currentUser;
  return u && !u.isAnonymous && u.uid ? u : null;
}

async function memberUid() {
  await checkoutAuth.authStateReady();
  const customer = signedCustomer();
  if (!customer) throw Error('Please sign in again to checkout.');
  return customer.uid;
}

async function requireLogin() {
  await checkoutAuth.authStateReady();
  if (signedCustomer()) return true;
  const selection = buySelection();
  const q = new URLSearchParams({next:'checkout'});
  if (selection) {
    q.set('buy',selection.id);
    q.set('qty',String(selection.qty));
  }
  const login = '/account.html?' + q.toString();
  app.replaceChildren(linkTo('Sign in to checkout',login,'action primary'));
  location.replace(login);
  return false;
}
