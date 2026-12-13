const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const read = name => readFileSync(path.join(__dirname, name),'utf8');
const item = {id:'x', qty:1, unit:429000};
const draft = {requestId:'b'.repeat(32),live:true,method:'payu',address:{},quote:{},items:[item]};
const {canResumeOrder} = vm.runInNewContext(read('recovery.js')+';({canResumeOrder})');
assert.ok(canResumeOrder(draft,[item]));
for (const changes of [{qty:2},{unit:100},{id:'z'}]) {
  assert.ok(!canResumeOrder(draft,[{...item,...changes}]));
}
assert.ok(!canResumeOrder({...draft,complete:true},[item]));
assert.ok(!canResumeOrder(draft,null));
assert.ok(!canResumeOrder({...draft,items:[item,item]},[item,item]));
const second = {...item,id:'y'};
assert.ok(canResumeOrder({...draft,items:[second,item]},[item,second]));

function route({search='', direct=null, cart=[], valid=false, saved=draft}) {
  let result;
  const context = {
    URLSearchParams, MAX_QTY:10, validId:id=>id==='x',
    location:{search,replace:url=>result=url},readDraft:()=>saved,
    buySelection:()=>direct, readCart:()=>cart, paymentReturnDraft:()=>valid?saved:null,
    checkoutURL:(url,line)=>url+(line?'?buy='+line.id+'&qty='+line.qty:''),
    document:{},STATUS_ENDPOINT:'mock',renderPaymentStatus:()=>result='verify',app:{replaceChildren:title=>result=title},
    e:(tag,text)=>text,linkTo:()=>null
  };
  vm.runInNewContext(read('payment-route.js'),context);
  return result;
}
assert.equal(route({direct:second}),'/checkout.html?buy=y&qty=1');
assert.equal(route({cart:[second]}),'/checkout.html');
assert.equal(route({}),'/checkout.html?buy=x&qty=1');
assert.equal(route({saved:null}),'No items selected');
assert.equal(route({search:'?payu=success&ref=unknown'}),'Check your order');
assert.equal(route({search:'?payu=success&ref='+draft.requestId,valid:true}),'verify');
assert.equal(route({search:'?payu=failure&ref='+draft.requestId,valid:true}),'verify');
console.log('Checkout and payment recovery tests passed');

const display = vm.runInNewContext(read('methods.js')+';payuDisplayFields');
const signed = {amount:'4290.00',hash:'mock',txnid:'example',surl:'test',enforce_paymethod:'netbanking'};
const banks=vm.runInNewContext(read('methods.js')+';matchingBanks');
assert.equal(banks('').length,70);
assert.equal(new Set(banks('').map(([code])=>code)).size,70);
assert.ok(banks('sbi').some(([code])=>code==='SBIB'));
assert.ok(banks('pnb').some(([code])=>code==='PNBB'));
assert.equal(banks('missingbank').length,0);
for (const [code] of banks('')) {
  const result = display(signed,'banking',code);
  assert.equal(result.pg,'NB'); assert.equal(result.bankcode,code); assert.ok(!('enforce_paymethod' in result));
  assert.equal(result.hash,signed.hash);
  assert.equal(result.amount,signed.amount);
  assert.ok(!('drop_category' in result));
}
assert.throws(()=>display(signed,'banking',''));
assert.throws(()=>display(signed,'banking','unknown'));
assert.throws(()=>display(signed,'card',''));
const upi=display({...signed,enforce_paymethod:'qr'},'upi','');
assert.equal(upi.enforce_paymethod,'upi');
assert.equal(upi.hash,signed.hash);
assert.equal(upi.amount,signed.amount);
assert.throws(()=>display(signed,'upi',''));
assert.throws(()=>display(signed,'banking','other'));
assert.equal(display(signed,'banking','hosted'),signed);
assert.throws(()=>display({...signed,enforce_paymethod:'upi'},'banking','hosted'));
assert.equal(display({...signed,enforce_paymethod:'creditcard|debitcard'},'card','').enforce_paymethod,'creditcard|debitcard');
console.log('Payment method checks passed');
assert.equal(route({search:'?check=saved',cart:[item]}),'verify');
assert.equal(route({search:'?check=saved',saved:null}),'No saved payment in this tab');
assert.equal(route({search:'?check=saved',saved:{...draft,live:false}}),'No saved payment in this tab');
assert.equal(route({search:'?check=saved&ref=other'}),'Check your order');
