// Only the presentation parameters vary. Keep the validated order, hash and callbacks intact.
const bankChoices = new Map([
  ['SBIB','State Bank of India'], ['HDFB','HDFC Bank'], ['ICIB','ICICI Bank'],
  ['PNBB','Punjab National Bank'], ['BBRB','Bank of Baroda'], ['162B','Kotak Mahindra Bank'],
  ['other','Other banks on PayU']
]);
function payuDisplayFields(fields, method, bank) {
  const {enforce_paymethod, ...order} = fields;
  if (method === 'upi' && enforce_paymethod === 'qr') {
    // Some hosted pages ignore an isolated QR filter. Keep the UPI and QR categories.
    return {...order, drop_category:'creditcard|debitcard|netbanking|cashcard|emi|NEFTRTGS|SODEXO|bnpl'};
  }
  if (method === 'banking' && enforce_paymethod === 'netbanking' && bankChoices.has(bank)) {
    return {...order, enforce_paymethod:bank === 'other' ? 'netbanking' : bank};
  }
  if (method === 'card' && enforce_paymethod === 'creditcard|debitcard') return fields;
  throw Error('Choose an available payment method.');
}
