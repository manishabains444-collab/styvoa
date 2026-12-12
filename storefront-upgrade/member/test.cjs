const assert = require('node:assert/strict');
const vm = require('node:vm');
const read = name => require('node:fs').readFileSync(__dirname+'/'+name,'utf8');
const destination = vm.runInNewContext(read('login.js').split('const destination =')[0]+';checkoutDestination',{URLSearchParams});
assert.equal(destination('?next=checkout&buy=test&qty=3'),'/checkout.html?buy=test&qty=3');
assert.equal(destination('?next=checkout&qty=50&buy=x'),'/checkout.html');
assert.equal(destination('?next=checkout&buy=//example.org&qty=1'),'/checkout.html');
assert.equal(destination('?next=https://example.org'),'');
assert.equal(destination('?next=design-payment'),'');
(async()=>{
  let target;
  const context = {
    checkoutAuth:{authStateReady:async()=>{},currentUser:null},
    URLSearchParams, app:{replaceChildren(){}}, linkTo(){},
    location:{replace:path=>target=path},buySelection:()=>({id:'test',qty:3})
  };
  const gate=vm.runInNewContext(read('gate.js')+';({requireLogin,memberUid})',context);
  for(const user of [null,{isAnonymous:true,uid:'a'}]){
    context.checkoutAuth.currentUser=user;
    await assert.rejects(gate.memberUid());
    assert.equal(await gate.requireLogin(),false);
    assert.equal(target,'/account.html?next=checkout&buy=test&qty=3');
  }
  context.buySelection=()=>null;
  await gate.requireLogin();
  assert.equal(target,'/account.html?next=checkout');
  context.checkoutAuth.currentUser={uid:'customer',isAnonymous:false};
  assert.equal(await gate.memberUid(),'customer');
  assert.equal(await gate.requireLogin(),true);
  console.log('Login and return path tests passed');
})().catch(e=>{console.error(e);process.exitCode=1});

(async()=>{
  const code=read('login.js');
  assert.ok(!code.includes('Check your last payment below'));
  const context={setTimeout,clearTimeout,window:{addEventListener(){}},db:{},collection:()=>{},where:()=>{},query:()=>{}};
  const {previousReferences,confirmSwitch}=vm.runInNewContext(
    code.slice(code.indexOf('async function previousReferences'),code.indexOf('function displayAccount'))+
    ';({previousReferences,confirmSwitch})',context);
  context.getDocsFromServer=async()=>({docs:[]});
  assert.equal(await confirmSwitch(await previousReferences('a')),true);
  context.getDocsFromServer=async()=>({docs:[{id:'ref',data:()=>({live:true})}]});
  assert.deepEqual(Array.from(await previousReferences('a')),['ref']);
  context.getDocsFromServer=async()=>{throw Error('offline')};
  assert.equal(await previousReferences('a'),null);
  console.log('Existing Google account history checks passed');
})().catch(e=>{console.error(e);process.exitCode=1});

function visit(search,hash,users) {
  const js=read('login.js');
  const element={replaceChildren(){},querySelector(){return {}}};
  let target='';
  const ctx={URLSearchParams,location:{search,hash,replace:path=>target=path},
    window:{addEventListener(){}},check:{},document:{},$:()=>element,notice(){},el(){},generation:0,profileRead:0,
    getToken:()=>({then:()=>({catch(){}})})};
  const display=vm.runInNewContext(js.slice(0,js.indexOf("$('google').onclick"))+';displayAccount',ctx);
  for(const u of users)display(u);
  return target;
}
const member={uid:'customer',isAnonymous:false};
assert.equal(visit('','',[null,member]),'/shop.html');
assert.equal(visit('','#profile',[{isAnonymous:true},member]),'/shop.html');
assert.equal(visit('','',[member]),'');
assert.equal(visit('','',[null]),'');
assert.equal(visit('','#orders',[null,member]),'');
assert.equal(visit('?next=design-payment','',[null,member]),'');
assert.equal(visit('?next=checkout&buy=xyz&qty=2','',[null,member]),'/checkout.html?buy=xyz&qty=2');
console.log('Shop login and intentional account visits passed');
