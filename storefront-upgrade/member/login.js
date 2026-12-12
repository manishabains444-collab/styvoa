function checkoutDestination(search) {
  const q = new URLSearchParams(search);
  if (q.get('next') !== 'checkout') return '';
  const id = q.get('buy'), qty = Number(q.get('qty'));
  if (!id || id.length > 150 || id.includes('/') || !Number.isInteger(qty) || qty < 1 || qty > 10)
    return '/checkout.html';
  return '/checkout.html?buy=' + encodeURIComponent(id) + '&qty=' + qty;
}

const destination = checkoutDestination(location.search);
if (destination) {
  document.title = 'Sign in for checkout | Styvoa';
  $('signin-title').textContent = 'Sign in to checkout';
  $('login').querySelector('.login-intro').textContent =
    'Continue with Google to choose your delivery address and payment method.';
}

// Only a previous anonymous session colliding with an existing Google UID needs this check.
async function previousReferences(uid) {
  let timer;
  try {
    const orders = getDocsFromServer(query(collection(db,'checkout_requests'),where('uid','==',uid)));
    const result = await Promise.race([orders,new Promise((_,reject)=>{
      timer=setTimeout(()=>reject(new Error('History check timed out')),6000);
    })]);
    return result.docs.filter(d=>d.data().live !== false).map(d=>d.id);
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

let closeSwitch = null;
function confirmSwitch(refs) {
  if (refs?.length === 0) return Promise.resolve(true);
  return new Promise(resolve=>{
    const panel = el('div');
    panel.id='order-switch';
    panel.setAttribute('role','group');
    panel.setAttribute('aria-label','Previous orders');
    panel.append(el('strong','Before you switch accounts'),
      el('p', refs ? 'Save these order references for support. These orders will not move to the other account.'
        : 'We could not check earlier orders. Switching may remove access to them. Save any order references first.'));
    if (refs) {
      const list=el('ul');
      list.style.cssText='overflow-wrap:anywhere;padding-left:18px;max-height:9rem;overflow:auto';
      for (const ref of refs) list.append(el('li',ref));
      panel.append(list);
    }
    const proceed=button('Continue sign-in',()=>finish(true));
    const stay=button('Stay here',()=>finish(false));
    for (const b of [proceed,stay]) {
      b.type='button';
      b.style.cssText='width:100%;min-height:44px;margin:5px 0';
    }
    function finish(value) {
      clearTimeout(timer);
      panel.remove();
      $('google').hidden=false;
      $('google').style.removeProperty('display');
      closeSwitch=null;
      resolve(value);
    }
    closeSwitch=finish;
    const timer=setTimeout(()=>finish(false),120000);
    panel.append(proceed,stay);
    $('google').after(panel);
    $('google').hidden=true;
    $('google').style.setProperty('display','none','important');
    stay.focus({preventScroll:true});
    panel.scrollIntoView({block:'nearest'});
  });
}
window.addEventListener('pagehide',()=>closeSwitch?.(false));

// A restored member opening Account must still be able to view their profile.
let sawLogin = false;
function displayAccount(u) {
  closeSwitch?.(false);
  const g = ++generation;
  user = u;
  editing = null;
  savedProfile = null;
  ++profileRead;
  $('memberDetails').hidden = true;
  $('memberDetails').replaceChildren();
  $('addressForm').hidden = true;
  $('addresses').replaceChildren();
  $('orders').replaceChildren();
  $('profile').textContent = '';
  $('account').hidden = true;
  $('login').hidden = true;
  notice('');
  if (!u || u.isAnonymous) {
    sawLogin = true;
    $('login').hidden = false;
    return;
  }
  if (destination) {
    notice('Opening secure checkout…');
    location.replace(destination);
    return;
  }
  if (sawLogin && new URLSearchParams(location.search).get('next') !== 'design-payment'
      && !['#orders','#addresses','#shopping-lists','#create-list','#logout'].includes(location.hash)) {
    location.replace('/shop.html');
    return;
  }
  sawLogin = false;
  $('account').hidden = false;
  $('profile').textContent = [u.displayName,u.email].filter(Boolean).join(' · ');
  $('memberDetails').hidden = false;
  $('memberDetails').replaceChildren(el('p','Opening your customer profile…'));
  getToken(check,false).then(() => {
    if (activeMember(u,g)) return memberStart(u,g);
  }).catch(() => {
    if (activeMember(u,g)) {
      notice('Profile connection failed.');
      $('memberDetails').replaceChildren(button('Retry profile',()=>displayAccount(u)));
    }
  });
}

$('google').onclick = async () => {
  const control = $('google');
  if (control.disabled) return;
  control.disabled = true;
  control.setAttribute('aria-busy','true');
  control.textContent = 'Opening Google…';
  notice('');
  try {
    const previous = auth.currentUser;
    if (previous?.isAnonymous) {
      // Upgrade the same UID to preserve its order history whenever possible.
      try {
        const result = await linkWithPopup(previous,provider);
        await result.user.getIdToken(true);
        if (auth.currentUser?.uid === previous.uid && !result.user.isAnonymous)
          displayAccount(result.user);
      } catch (error) {
        if (error.code !== 'auth/credential-already-in-use') throw error;
        const credential = GoogleAuthProvider.credentialFromError(error);
        if (!credential || auth.currentUser?.uid !== previous.uid) throw error;
        const sameSession = () => auth.currentUser?.uid === previous.uid && auth.currentUser.isAnonymous;
        control.textContent = 'Checking previous orders…';
        const refs = await previousReferences(previous.uid);
        if (!sameSession() || !await confirmSwitch(refs) || !sameSession()) return;
        control.textContent = 'Signing in…';
        await signInWithCredential(auth,credential);
      }
    } else if (!previous) {
      await signInWithPopup(auth,provider);
    } else {
      displayAccount(previous);
    }
  } catch (error) {
    const messages = {
      'auth/popup-closed-by-user':'Sign-in cancelled. Try again when ready.',
      'auth/popup-blocked':'Allow pop-ups for Styvoa and try again.',
      'auth/network-request-failed':'Check your connection and try again.'
    };
    notice(messages[error.code] || 'Google sign-in could not finish. Please try again.');
  } finally {
    control.disabled = false;
    control.removeAttribute('aria-busy');
    control.textContent = 'Continue with Google';
  }
};
$('logout').onclick = () => signOut(auth);
