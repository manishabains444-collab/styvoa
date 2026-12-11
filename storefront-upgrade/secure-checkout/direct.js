  if (direct) {
    app.querySelector('h1').textContent = 'Secure checkout';
    app.classList.add('sty-secure-checkout');
    progress.hidden = true;
    form.prepend(e('h2', 'Delivery address'));
    const methods = e('fieldset', undefined, 'sty-pay-group');
    methods.append(e('legend', 'Payment method'));
    if (resumePayU) payuPreference = old.payuPreference;
    let identityTask;
    function prepareIdentity() {
      if (!identityTask) {
        identityTask = guestUid().then(async uid => {
          const user = checkoutAuth.currentUser;
          if (user?.uid !== uid) throw Error('Your checkout session changed. Try again.');
          return { uid, user };
        }).finally(() => { identityTask = null; });
      }
      return identityTask;
    }
    for (const [value, title, description] of [
      ['upi', 'Scan and pay with UPI', 'Open the QR code on PayU.'],
      ['banking', 'Net Banking', 'Select your bank on PayU.'],
    ]) {
      const label = e('label', undefined, 'sty-pay-option');
      const radio = e('input');
      radio.name = 'styPayChoice';
      radio.type = 'radio';
      radio.value = value;
      radio.required = true;
      radio.checked = value === payuPreference;
      radio.addEventListener('change', () => {
        payuPreference = value;
        void prepareIdentity().then(({ user }) => user.getIdToken()).catch(() => {});
      });
      const copy = e('span', undefined, 'sty-pay-copy');
      copy.append(e('strong', title), e('small', description));
      label.append(radio, copy);
      methods.append(label);
    }
    check.type = 'button';
    form.insertBefore(methods, next);
    form.append(status);
    const buttonText = 'Continue to PayU';
    next.textContent = buttonText;
    let pending = resumePayU ? old : null;
    form.onsubmit = async event => {
      event.preventDefault();
      if (busy || !['upi', 'banking'].includes(payuPreference)) return;
      const address = values();
      if (!quote || quotedPin !== address.pin) {
        if (await checkPin()) status.textContent = 'Review the delivery charge and total, then continue to PayU.';
        return;
      }
      busy = true;
      form.inert = true;
      next.disabled = true;
      next.textContent = 'Verifying delivery and order…';
      drawSummary();
      let leaving = false;
      try {
        const [fresh, control, payu, identity] = await Promise.all([
          stySourceDeadline(quoteDelivery(db, address.pin), 8000),
          stySourceDeadline(readConfig(db, 'control'), 8000),
          stySourceDeadline(readConfig(db, 'payu'), 8000),
          stySourceDeadline(prepareIdentity(), 10000),
        ]);
        if (fresh.delivery !== quote.delivery || fresh.days !== quote.days) {
          quote = fresh;
          status.textContent = 'Delivery changed. Review the updated total before continuing.';
          return;
        }
        if (control?.live !== true || payu?.enabled !== true || !payu.key ||
            String(payu.hashUrl || '').trim() !== DIRECT_PAYU_ENDPOINT) {
          throw Error('Online payments are currently unavailable.');
        }
        if (checkoutAuth.currentUser?.uid !== identity.uid) {
          throw Error('Your checkout session changed. Try again.');
        }
        const total = subtotal() + quote.delivery;
        if (pending && (
          Object.keys(address).some(key => address[key] !== pending.address[key]) ||
          JSON.stringify(lines) !== JSON.stringify(pending.items) ||
          pending.quote?.delivery !== quote.delivery || pending.quote?.days !== quote.days
        )) {
          throw Error('An order is already saved. Restore its delivery and item details to retry, or contact Styvoa with reference ' + pending.requestId + '.');
        }
        if (!pending) {
          await saveNewAddress();
          const requestId = crypto.randomUUID().replaceAll('-', '');
          const order = {
            ...address, uid: identity.uid, items: lines, subtotal: subtotal(), delivery: quote.delivery,
            total, days: quote.days, method: 'payu', live: true, createdAt: serverTimestamp(),
          };
          await setDoc(doc(db, 'checkout_requests', requestId), order);
          pending = { requestId, address, items: lines.map(line => ({ ...line })), quote, live: true, method: 'payu' };
        }
        saveDraft({ ...pending, payuPreference });
        next.textContent = 'Connecting to PayU…';
        await openDirectPayU(pending, payu, payuPreference, total, identity.user);
        leaving = true;
        next.textContent = 'Opening PayU…';
        const handoffNotice = e('section', undefined, 'sty-payu-handoff-notice');
        const handoffStatus = e('p');
        handoffStatus.setAttribute('role', 'status');
        handoffNotice.append(handoffStatus);
        form.after(handoffNotice);
        const timer = setTimeout(() => {
          next.textContent = 'PayU is taking longer than expected';
          handoffStatus.textContent = 'Check your saved order before trying to pay again.';
          const statusUrl = '/payment.html?' + new URLSearchParams({payu:'success',ref:pending.requestId});
          handoffNotice.append(linkTo('Check payment status', statusUrl, 'action'));
        }, 12000);
        window.addEventListener('pagehide', () => clearTimeout(timer), {once:true});
      } catch (error) {
        status.textContent = error.message || 'PayU could not open. Try again.';
      } finally {
        if (!leaving) {
          busy = false;
          form.inert = false;
          next.disabled = false;
          next.textContent = buttonText;
          drawSummary();
        }
      }
    };
  }
