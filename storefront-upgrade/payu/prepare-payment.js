const payuPreference = payuMethod.value;
if (!['upi', 'card', 'banking'].includes(payuPreference)) throw Error('Choose a payment method.');
const { phone, ...requestFields } = params;
const prepared = await fetch(hashEndpoint + '?action=prepare', {
  method: 'POST',
  body: new URLSearchParams({ ...requestFields, idToken, payuPreference }),
  credentials: 'omit',
  signal: AbortSignal.timeout(20000),
});
if (!prepared.ok) throw Error('Payment service is unavailable. Try again.');
const { fields } = await prepared.json();
const callback = hashEndpoint + '?action=return&ref=' + params.udf1;
const required = {
  ...requestFields,
  surl: callback,
  furl: callback,
  notifyurl: hashEndpoint + '?action=notify',
  enforce_paymethod: { upi: 'qr', card: 'creditcard|debitcard', banking: 'netbanking' }[payuPreference],
};
if (!fields || Object.entries(required).some(([key, value]) => fields[key] !== value)
    || !/^[a-f0-9]{128}$/.test(fields.hash || '')
    || !/^\+?[0-9]{10,15}$/.test(fields.phone || '')) {
  throw Error('Payment could not be verified. Check your order and try again.');
}
const form = document.createElement('form');
form.method = 'POST';
form.action = 'https://secure.payu.in/_payment';
for (const [name, value] of Object.entries({ ...required, phone: fields.phone, hash: fields.hash })) {
  const input = document.createElement('input');
  input.type = 'hidden';
  input.name = name;
  input.value = value;
  form.append(input);
}
document.body.append(form);
form.submit();
