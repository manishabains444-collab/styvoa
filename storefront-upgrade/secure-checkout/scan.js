async function getScanPayment(requestFields,idToken) {
  const response=await fetch(STY_QR_SERVICE,{
    method:'POST',credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',
    body:new URLSearchParams({...requestFields,idToken,payuPreference:'upi'}),
    signal:AbortSignal.timeout(34000)
  }).catch(()=>{ throw Error('QR connection interrupted [QR-CONNECT]. Check the saved order before retrying.'); });
  const data=await response.json().catch(()=>null);
  if(!response.ok || !data) {
    const code=data?.error;
    const messages=new Map([
      ['saved_attempt','This order already has a payment attempt. Check its status.'],
      ['verify','The saved order could not be verified.'],
      ['sign_order','The order or delivery quote needs review.'],
      ['sign_session','Your session could not be verified.'],
      ...['sign_http','sign_format','sign_timeout','sign_network','sign_rejected'].map(k=>[k,'Styvoa could not prepare this order for payment.']),
      ...['payu_redirect','payu_no_intent','payu_rejected','payu_format'].map(k=>[k,'PayU did not return a UPI payment link.']),
      ...['payu_http','payu_network','payu_timeout'].map(k=>[k,'Could not connect to PayU for a QR code.']),
      ...['payu_reference','qr','qr_format'].map(k=>[k,'The QR payment details could not be verified.'])
    ]);
    const label=messages.has(code)?code.toUpperCase():'REQUEST';
    const http=Number.isInteger(data?.http)&&data.http>=400&&data.http<=599?data.http:response.status;
    throw Error((messages.get(code)||'Could not prepare UPI payment.')+' [QR-'+label+'-'+http+'] Check the saved order before retrying.');
  }
  if(data.ref!==requestFields.udf1 || data.amount!==requestFields.amount ||
     typeof data.uri!=='string' || !data.uri.startsWith('upi://pay?') ||
     Number(new URL(data.uri).searchParams.get('am'))!==Number(data.amount)) {
    throw Error('The QR does not match this order [QR-MISMATCH]. Check the saved order before trying again.');
  }
  return data.uri;
}
function displayScan(host,order,uri,total) {
  const matrix=styQrMatrix(uri);
  const canvas=e('canvas');
  const scale=6;
  canvas.width=canvas.height=(matrix.length+8)*scale;
  canvas.style.cssText='width:min(100%,340px);height:auto;display:block;margin:auto';
  canvas.setAttribute('aria-label','PayU UPI payment QR code');
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='#000';
  matrix.forEach((row,y)=>row.forEach((bit,x)=>{if(bit)ctx.fillRect((x+4)*scale,(y+4)*scale,scale,scale)}));
  const panel=e('section');
  panel.style.cssText='text-align:center;padding:16px;background:white;min-width:0';
  const result=e('div');
  const check=action('Check payment status',()=>{
    check.remove();
    renderPaymentStatus(result,order,DIRECT_PAYU_ENDPOINT,()=>{clearTimeout(timeout);panel.remove()});
  },'action primary');
  panel.append(e('h2','Scan to pay '+total),canvas,e('p','Scan with a UPI app. Confirm the amount and recipient before paying.'),check);
  host.replaceChildren(panel,result);
  host.scrollIntoView({block:'center'});
  const timeout=setTimeout(()=>{canvas.remove();panel.replaceChildren(e('p','QR hidden. Check your payment status before trying again.'));if(!result.childNodes.length)panel.append(check)},300000);
  window.addEventListener('pagehide',()=>{clearTimeout(timeout);canvas.remove()},{once:true});
}
