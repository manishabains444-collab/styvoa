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
    const heading=e('h2','Delivery address');
    const addressLine=e('p',undefined,'sty-address-line');
    const addressTop=e('div',undefined,'sty-address-top');
    const change=action('Change',()=>{
      collapse(false);
      inputs.name.focus();
    },'sty-address-change');
    addressTop.append(heading,change);
    form.prepend(addressTop,addressLine);
    function collapse(on) {
      const a=values();
      const compact=on && !member && quote && quotedPin===a.pin &&
        Object.values(inputs).every(n=>n.validity.valid && n.value.trim());
      if(member){change.hidden=addressLine.hidden=true;return}
      grid.hidden=check.hidden=Boolean(compact);
      change.hidden=addressLine.hidden=!compact;
      heading.textContent=compact?'Delivering to '+a.name:'Delivery address';
      addressLine.textContent=compact?[a.street,a.area,a.city,a.state,a.pin,'India'].join(', '):'';
    }
    collapse(false);
    grid.addEventListener('invalid',()=>collapse(false),true);
    let closeAfterPin=false;
    check.addEventListener('click',()=>{closeAfterPin=true},true);
    inputs.pin.addEventListener('input',()=>{closeAfterPin=false});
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
    const bankRow = e('div',undefined,'sty-bank-row');
    const search=e('input');
    search.type='search';
    search.autocomplete='off';
    search.placeholder='Search by bank name, SBI, PNB…';
    search.setAttribute('aria-label','Search banks');
    search.setAttribute('aria-controls',bank.id);
    search.addEventListener('keydown',ev=>{
      if (ev.key==='Enter') {ev.preventDefault();bank.focus()}
    });
    const count=e('small');
    count.setAttribute('role','status');
    const destination=e('p');
    destination.setAttribute('aria-live','polite');
    bank.size=6;
    function listBanks(selected) {
      const rows=matchingBanks(search.value);
      bank.replaceChildren(new Option('Choose bank on PayU','hosted'), ...rows.map(([code,name])=>new Option(name,code)));
      bank.selectedIndex=-1;
      if(selected && (selected==='hosted' || rows.some(([code])=>code===selected))) bank.value=selected;
      bank.hidden=false;
      count.textContent=rows.length ? rows.length+' bank option'+(rows.length===1?'':'s')+' · Retail and corporate' : 'No matching bank. Try a different name.';
    }
    listBanks(resumePayU ? old.bankCode : '');
    search.addEventListener('input',()=>{listBanks('');refreshPayment()});
    bankRow.append(search,count,bank,destination);
    function toggleBank() {
      const active = payuPreference === 'banking';
      search.disabled = bank.disabled = !active;
      bank.required = active;
      bankRow.hidden = !active;
    }
    toggleBank();
    bank.addEventListener('change', () => refreshPayment());
    for (const [value, title, description] of [
      ['upi', inlineQrEnabled?'Scan and pay with UPI':'UPI on PayU', inlineQrEnabled?'Scan with your UPI app.':'On-page QR is unavailable. Continue to PayU for UPI.'],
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
        if(quote && !member) collapse(true);
        if (quote && quotedPin === inputs.pin.value.trim()) void preflight(quotedPin);
        refreshPayment();
        void prepareIdentity().then(({ user }) => user.getIdToken()).catch(() => {});
      });
      const copy = e('span', undefined, 'sty-pay-copy');
      copy.append(e('strong', title), e('small', description));
      const symbol=e('span',undefined,'sty-method-icon');
      symbol.setAttribute('aria-hidden','true');
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.setAttribute('viewBox','0 0 32 24');
      const path=document.createElementNS(svg.namespaceURI,'path');
      path.setAttribute('d',({
        banking:'M2 9L16 2L30 9ZM4 21H28M7 12V18M13 12V18M19 12V18M25 12V18',
        card:'M5 3H27Q30 3 30 6V18Q30 21 27 21H5Q2 21 2 18V6Q2 3 5 3ZM2 9H30M6 16H13',
        upi:'M4 8H26L21 3M28 16H6L11 21'
      })[value]);
      svg.append(path);
      symbol.append(svg);
      label.append(radio, copy, symbol);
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
    historyNote.append(previous, linkTo('Check payment status','/payment.html?check=saved','action'), linkTo('View previous orders', '/account.html#orders', 'action'), consent);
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
      if (payuPreference==='banking' && validBankSelection(bank.value)) {
        if(next.parentElement!==bankRow) bankRow.append(next);
      } else if (desktop.matches) {
        if (next.parentElement !== summary) summary.prepend(next);
      } else if (next.parentElement !== form) {
        paymentSlot.after(next);
      }
    }
    desktop.addEventListener('change', placePaymentButton);
    refreshPayment = () => {
      placePaymentButton();
      if(closeAfterPin && !checkingPin && quote){closeAfterPin=false;collapse(true)}
      if (!member && !quote && grid.hidden) collapse(false);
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
      const chosen=bankChoices.get(bank.value);
      const hosted=bank.value==='hosted';
      destination.hidden=!chosen && !hosted;
      destination.textContent=hosted ? 'Choose your bank on PayU after pressing Pay.' : chosen ? 'Selected bank: '+chosen+'. PayU may ask you to confirm your bank. Log in only on the bank’s website.' : '';
      const needsBank = payuPreference === 'banking' && !validBankSelection(bank.value);
      next.disabled = !ready || checkingPin || needsBank || !payuPreference;
      next.textContent = checkingPin ? 'Checking delivery…' : !ready ? 'Check PIN to continue'
        : needsBank ? 'Choose your bank'
        : payuPreference === 'card' ? 'Pay ' + price(subtotal() + quote.delivery) + ' by card'
        : payuPreference === 'upi' ? 'Pay ' + price(subtotal() + quote.delivery) + (inlineQrEnabled?' with UPI':' via UPI on PayU')
        : payuPreference === 'banking' ? 'Pay via '+(hosted?'Net Banking on PayU':chosen)+' · '+price(subtotal() + quote.delivery) : 'Choose a payment method';
    };
    form.addEventListener('input', event => {
      if (event.target !== confirmNew && event.target.name !== 'styPayChoice') confirmNew.checked = false;
      refreshPayment();
    });
    summary.addEventListener('change', () => { confirmNew.checked = false; refreshPayment(); });
    form.onsubmit = async event => {
      event.preventDefault();
      if (event.submitter!==next && payuPreference==='banking') return;
      if (busy || !['upi', 'banking', 'card'].includes(payuPreference)) return;
      const bankCode = payuPreference === 'banking' ? bank.value : '';
      if (payuPreference === 'banking' && !validBankSelection(bankCode)) return;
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
          inlineQrEnabled && payuPreference==='upi' ? fetch(STY_QR_SERVICE,{credentials:'omit',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(5000)})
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
          status.append(' ', linkTo('Check payment status', '/payment.html?check=saved', 'action'));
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
