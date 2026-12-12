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

function displayAccount(u) {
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
    $('login').hidden = false;
    return;
  }
  if (destination) {
    notice('Opening secure checkout…');
    location.replace(destination);
    return;
  }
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
        if (!confirm('This Google account already exists. Orders from this browser cannot be merged automatically. Switching accounts may remove access to them. Cancel to save your order reference first, or OK to sign in.')) {
          notice('Sign-in cancelled. Check your last payment below before switching accounts.');
          return;
        }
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
