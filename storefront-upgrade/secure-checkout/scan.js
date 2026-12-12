async function getScanPayment(requestFields,idToken) {
  const response=await fetch(STY_QR_SERVICE,{
    method:'POST',credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',
    body:new URLSearchParams({...requestFields,idToken,payuPreference:'upi'}),
    signal:AbortSignal.timeout(34000)
  });
  const data=await response.json();
  if(!response.ok || data.ref!==requestFields.udf1 || data.amount!==requestFields.amount ||
     typeof data.uri!=='string' || !data.uri.startsWith('upi://pay?') ||
     Number(new URL(data.uri).searchParams.get('am'))!==Number(data.amount)) {
    throw Error('PayU could not provide a QR code. Check the saved order before trying again.');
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
