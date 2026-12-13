// The status service only reads the saved order. Never create or resubmit a payment here.
function renderPaymentStatus(host, order, endpoint, onFinal) {
  const ref = order.requestId;
  const copy = action('Copy reference', async () => {
    try { await navigator.clipboard.writeText(ref); copy.textContent='Reference copied'; }
    catch { copy.textContent='Select the reference above to copy'; }
  },'action');
  const title = e('h2','Checking payment status');
  const message = e('p');
  message.setAttribute('role','status');
  const refresh = action('Check again', () => check(false), 'action primary');
  const orders = linkTo('View orders','/account.html#orders','action');
  const help = linkTo('Get help','/help.html','action');
  const controls = e('div');
  controls.style.cssText = 'display:flex;flex-wrap:wrap;align-items:center;gap:12px';
  controls.append(refresh, copy, orders, help);
  const panel = e('section');
  panel.style.cssText = 'background:white;border:1px solid #d5d9d9;border-radius:8px;padding:20px;margin:16px auto;overflow-wrap:anywhere';
  panel.append(title,message,e('p','Order reference: ' + ref),controls);
  host.replaceChildren(panel);
  let timer, running = false, attempts = 0, done = false;
  async function check(auto) {
    if (running || done || !host.isConnected) return;
    clearTimeout(timer);
    running = true;
    refresh.disabled = true;
    refresh.textContent = 'Checking…';
    try {
      const response = await fetch(endpoint + '?action=verify&ref=' + encodeURIComponent(ref), {
        credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(15000)
      });
      if (!response.ok) throw Error();
      const result = await response.json();
      if (result.verified === true && result.status === 'success') {
        done = true;
        onFinal?.();
        title.textContent = 'Payment successful';
        message.textContent = 'Payment confirmed. Track delivery in Your orders.';
        refresh.remove();
        if (readDraft()?.requestId === ref) {
          try { saveDraft({requestId:ref,live:order.live,complete:true,items:order.items}); } catch {}
        }
      } else if (result.status === 'pending') {
        title.textContent = 'Payment not confirmed yet';
        message.textContent = 'If you were charged, do not pay again. If the QR code or bank page never opened, contact support with your order reference.';
        if (auto && ++attempts < 3) {
          message.textContent += ' Checking again in 10 seconds.';
          timer = setTimeout(() => check(true), 10000);
        }
      } else if (result.status === 'failure' && result.verified === false) {
        onFinal?.();
        title.textContent = 'Payment unsuccessful';
        message.textContent = 'Check your order and bank statement before trying again.';
        if (!controls.querySelector('[data-return-shop]')) {
          const shop = linkTo('Return to shop','/shop.html','action');
          shop.dataset.returnShop = 'true';
          controls.append(shop);
        }
      } else throw Error();
    } catch {
      title.textContent = 'Unable to check payment';
      message.textContent = 'Check again or use your order reference to contact support. Do not pay again if you were charged.';
    } finally {
      running = false;
      refresh.disabled = false;
      refresh.textContent = 'Check again';
    }
  }
  window.addEventListener('pagehide', () => clearTimeout(timer), {once:true});
  void check(true);
}
