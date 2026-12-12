  let refreshPayment = () => {}, checkingPin = false;
  {
    app.querySelector('h1').textContent = 'Secure checkout';
    app.classList.add('sty-secure-checkout');
    progress.remove();
    document.title = 'Secure checkout | Styvoa';
    // Only prepare reads. Order creation and signature requests require submit.
    let checks;
    function preflight(pin) {
      if (checks?.pin === pin && performance.now() - checks.start < 5000) return checks.task;
      const task = Promise.all([
        stySourceDeadline(quoteDelivery(db, pin), 8000),
        stySourceDeadline(readConfig(db, 'control'), 8000),
        stySourceDeadline(readConfig(db, 'payu'), 8000),
      ]);
      checks = { pin, start: performance.now(), task };
      task.catch(() => { if (checks?.task === task) checks = null; });
      return task;
    }
    let pinTimer;
    inputs.pin.addEventListener('input', () => {
      clearTimeout(pinTimer);
      checks = null;
      checkingPin = false;
      if (/^[1-9][0-9]{5}$/.test(inputs.pin.value)) {
        pinTimer = setTimeout(() => { if (!busy && !quote) void checkPin(); }, 300);
      }
    });
    check.addEventListener('click', () => clearTimeout(pinTimer));
    form.addEventListener('submit', () => clearTimeout(pinTimer), true);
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
    const bank = e('select');
    bank.setAttribute('aria-label','Choose your bank');
    bank.id = 'sty-bank-choice';
    bank.add(new Option('Choose your bank',''));
    for (const [code, name] of bankChoices) bank.add(new Option(name,code));
    if (resumePayU && bankChoices.has(old.bankCode)) bank.value = old.bankCode;
    const bankRow = e('div',undefined,'sty-bank-row');
    bankRow.append(bank);
    function toggleBank() {
      const active = payuPreference === 'banking';
      bank.disabled = !active;
      bank.required = active;
      bankRow.hidden = !active;
    }
    toggleBank();
    bank.addEventListener('change', () => refreshPayment());
    for (const [value, title, description] of [
      ['upi', 'UPI / Scan and pay', 'Scan a PayU QR code here with a UPI app.'],
      ['card', 'Credit or debit card', 'Enter your card details securely on PayU.'],
      ['banking', 'Net Banking', 'Choose your bank below.'],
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
        toggleBank();
        if (quote && quotedPin === inputs.pin.value.trim()) void preflight(quotedPin);
        refreshPayment();
        void prepareIdentity().then(({ user }) => user.getIdToken()).catch(() => {});
      });
      const copy = e('span', undefined, 'sty-pay-copy');
      copy.append(e('strong', title), e('small', description));
      label.append(radio, copy);
      methods.append(label);
      if (value === 'banking') methods.append(bankRow);
    }
    check.type = 'button';
    form.insertBefore(methods, next);
    form.append(status);
    let pending = old?.requestId && !old.complete ? old : null;
    const historyNote = e('section');
    const previous = e('p');
    const confirmNew = e('input');
    confirmNew.type = 'checkbox';
    const consent = e('label');
    consent.append(confirmNew, document.createTextNode(' I reviewed the updated total and want a separate order.'));
    historyNote.setAttribute('aria-label','Saved order');
    consent.style.setProperty('align-items','center');
    confirmNew.style.setProperty('width','18px','important');
    historyNote.append(previous, linkTo('View previous orders', '/account.html#orders', 'action'), consent);
    form.insertBefore(historyNote, next);
    const matches = address => canResumeOrder(pending, lines) &&
      Object.keys(address).every(key => address[key] === pending.address[key]) &&
      pending.quote.delivery === quote?.delivery && pending.quote.days === quote?.days;
    // Keep one submit button. Its form association also works in the order summary.
    form.id = 'sty-delivery-payment';
    next.setAttribute('form',form.id);
    const paymentSlot = e('div');
    next.before(paymentSlot);
    next.style.setProperty('width','100%','important');
    const desktop = window.matchMedia('(min-width: 900px)');
    function placePaymentButton() {
      if (desktop.matches) {
        if (next.parentElement !== summary) summary.prepend(next);
      } else if (next.parentElement !== form) {
        paymentSlot.after(next);
      }
    }
    desktop.addEventListener('change', placePaymentButton);
    refreshPayment = () => {
      placePaymentButton();
      if (busy) return;
      const ready = quote && quotedPin === inputs.pin.value.trim();
      const different = Boolean(pending && ready && !matches(values()));
      historyNote.hidden = !pending;
      consent.hidden = !different;
      consent.style.setProperty('display', different ? 'flex' : 'none', 'important');
      confirmNew.required = different;
      if (!different) confirmNew.checked = false;
      if (pending) previous.textContent = (different
        ? 'This checkout differs from the saved order. Check its status first if you already attempted payment. '
        : 'Saved order. Check its status before retrying if you already attempted payment. ') + pending.requestId;
      const needsBank = payuPreference === 'banking' && !bankChoices.has(bank.value);
      next.disabled = !ready || checkingPin || needsBank || !payuPreference;
      next.textContent = checkingPin ? 'Checking delivery…' : !ready ? 'Check PIN to continue'
        : needsBank ? 'Choose your bank'
        : payuPreference === 'card' ? 'Pay ' + price(subtotal() + quote.delivery) + ' by card'
        : payuPreference === 'upi' ? 'Pay ' + price(subtotal() + quote.delivery) + ' with UPI'
        : payuPreference === 'banking' ? 'Pay ' + price(subtotal() + quote.delivery) + ' by Net Banking' : 'Choose a payment method';
    };
    form.addEventListener('input', event => {
      if (event.target !== confirmNew && event.target.name !== 'styPayChoice') confirmNew.checked = false;
      refreshPayment();
    });
    summary.addEventListener('change', () => { confirmNew.checked = false; refreshPayment(); });
    form.onsubmit = async event => {
      event.preventDefault();
      if (busy || !['upi', 'banking', 'card'].includes(payuPreference)) return;
      const bankCode = payuPreference === 'banking' ? bank.value : '';
      if (payuPreference === 'banking' && !bankChoices.has(bankCode)) return;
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
        const [[fresh, control, payu], identity] = await Promise.all([
          preflight(address.pin),
          stySourceDeadline(prepareIdentity(), 10000),
          payuPreference==='upi' ? fetch(STY_QR_SERVICE,{credentials:'omit',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(5000)})
            .then(async r=>{if (!r.ok || (await r.json()).version!==29) throw Error();})
            .catch(()=>{throw Error('UPI QR is unavailable. Choose another payment method.');}) : null,
        ]);
        checks = null;
        status.textContent = 'Delivery verified.';
        if (fresh.delivery !== quote.delivery || fresh.days !== quote.days) {
          confirmNew.checked = false;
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
        const active = readDraft();
        if ((active?.requestId || '') !== (pending?.requestId || old?.requestId || '') ||
            (pending && active?.complete)) {
          throw Error('The saved order changed. Reload checkout and review your order.');
        }
        if (!direct && !sameOrderLines(checkoutItems(products), lines)) {
          throw Error('Your cart changed. Reload checkout to review the current items.');
        }
        if (!matches(address)) {
          if (pending && (!confirmNew.checked || consent.hidden)) {
            throw Error('Review the previous order and confirm the new total.');
          }
          next.textContent = 'Saving order…';
          await saveNewAddress();
          const requestId = crypto.randomUUID().replaceAll('-', '');
          const order = {
            ...address, uid: identity.uid, items: lines, subtotal: subtotal(), delivery: quote.delivery,
            total, days: quote.days, method: 'payu', live: true, createdAt: serverTimestamp(),
          };
          await setDoc(doc(db, 'checkout_requests', requestId), order);
          pending = { requestId, address, items: lines.map(line => ({ ...line })), quote, live: true, method: 'payu' };
        }
        saveDraft({ ...pending, payuPreference, bankCode });
        status.textContent = 'Order saved. Preparing secure payment…';
        next.textContent = 'Connecting to PayU…';
        const scanUri = await openDirectPayU(pending, payu, payuPreference, total, identity.user, bankCode, () => {
          next.textContent = payuPreference === 'upi' ? 'Opening UPI…' : payuPreference === 'card' ? 'Opening card payment…' : 'Opening Net Banking…';
        });
        leaving = true;
        status.textContent = '';
        const notice = e('section');
        form.after(notice);
        if (scanUri) {
          next.textContent = 'UPI payment';
          try { displayScan(notice,pending,scanUri,price(total)); }
          catch { renderPaymentStatus(notice,pending,DIRECT_PAYU_ENDPOINT); }
          return;
        }
        let shown = false;
        function showStatus(blocked) {
          if (shown) return;
          shown = true;
          next.textContent = blocked ? 'Payment redirect blocked' : 'Check payment status below';
          renderPaymentStatus(notice, pending, DIRECT_PAYU_ENDPOINT);
          notice.scrollIntoView({block:'nearest'});
        }
        const timer = setTimeout(() => showStatus(false), 12000);
        const violation = event => {
          if (event.effectiveDirective === 'form-action' && event.disposition === 'enforce') showStatus(true);
        };
        document.addEventListener('securitypolicyviolation', violation);
        window.addEventListener('pagehide', () => {
          clearTimeout(timer);
          document.removeEventListener('securitypolicyviolation', violation);
        }, {once:true});
        window.addEventListener('pageshow', ev => {
          if (ev.persisted) showStatus(false);
        }, {once:true});
      } catch (error) {
        checks = null;
        status.textContent = error.name === 'TimeoutError'
          ? 'The payment service took too long. Check your saved order before trying again.'
          : error.message || 'PayU could not open. Try again.';
        if (pending) {
          status.append(' ', linkTo('Check saved order', '/account.html#orders', 'action'));
        }
      } finally {
        if (!leaving) {
          busy = false;
          form.inert = false;
          next.disabled = false;
          refreshPayment();
          drawSummary();
        }
      }
    };
  }
