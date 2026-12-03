import { createHmac, timingSafeEqual } from 'node:crypto';

// Call only on the server. The order ID and amount come from the stored checkout.
export async function verifyCapturedPayment({ order, callback, credentials, request = fetch }) {
  const { gatewayOrderId, amountPaise } = order;
  const { keyId, keySecret } = credentials;
  if (!keyId || !keySecret || !/^order_[a-zA-Z0-9]+$/.test(gatewayOrderId) ||
      !Number.isSafeInteger(amountPaise) || amountPaise <= 0) {
    throw new Error('Payment configuration or stored order is incomplete.');
  }
  const { razorpay_order_id, razorpay_payment_id, razorpay_signature } = callback;
  if (razorpay_order_id !== gatewayOrderId || !/^pay_[a-zA-Z0-9]+$/.test(razorpay_payment_id) ||
      !/^[a-f0-9]{64}$/i.test(razorpay_signature)) {
    throw new Error('Payment response does not match this order.');
  }
  const signed = createHmac('sha256', keySecret)
    .update(gatewayOrderId + '|' + razorpay_payment_id).digest();
  if (!timingSafeEqual(signed, Buffer.from(razorpay_signature, 'hex'))) {
    throw new Error('Payment signature could not be verified.');
  }
  const response = await request('https://api.razorpay.com/v1/payments/' + razorpay_payment_id, {
    headers: { Authorization: 'Basic ' + Buffer.from(keyId + ':' + keySecret).toString('base64') },
    signal: AbortSignal.timeout(10000)
  });
  if (!response.ok) throw new Error('Payment verification is temporarily unavailable.');
  const payment = await response.json();
  if (payment.id !== razorpay_payment_id || payment.order_id !== gatewayOrderId ||
      payment.currency !== 'INR' || payment.amount !== amountPaise) {
    throw new Error('Gateway amount, currency or order does not match.');
  }
  return { captured: payment.status === 'captured' && payment.captured === true, paymentId: payment.id };
}
