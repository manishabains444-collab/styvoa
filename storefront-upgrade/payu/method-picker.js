const payuLabel = e('label', 'PayU payment method');
const payuMethod = e('select');
payuMethod.append(e('option', 'Choose a payment method'));
payuMethod.options[0].value = '';
for (const [value, label] of [['upi', 'UPI QR'], ['banking', 'Net Banking'], ['card', 'Credit or debit card']]) {
  const option = e('option', label);
  option.value = value;
  payuMethod.append(option);
}
payuMethod.value = ['upi', 'banking', 'card'].includes(draft.payuPreference) ? draft.payuPreference : '';
payuLabel.append(payuMethod);
