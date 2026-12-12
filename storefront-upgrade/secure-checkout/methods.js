// Only the presentation parameters vary. Keep the validated order, hash and callbacks intact.
const bankChoices = new Map([
  ['SBIB','State Bank of India'], ['HDFB','HDFC Bank'], ['ICIB','ICICI Bank'],
  ['PNBB','Punjab National Bank'], ['BBRB','Bank of Baroda'], ['162B','Kotak Mahindra Bank']
]);
// Re-enable inline QR only after the merchant S2S route is available.
const inlineQrEnabled = false;
function payuDisplayFields(fields, method, bank) {
  const {enforce_paymethod, ...order} = fields;
  if (method === 'upi' && !inlineQrEnabled && enforce_paymethod === 'qr') {
    return {...order, enforce_paymethod:'upi'};
  }
  if (method === 'upi') throw Error('UPI requires a PayU QR session.');
  if (method === 'banking' && enforce_paymethod === 'netbanking' && bankChoices.has(bank)) {
    return {...order, pg:'NB', bankcode:bank};
  }
  if (method === 'card' && enforce_paymethod === 'creditcard|debitcard') return fields;
  throw Error('Choose an available payment method.');
}
