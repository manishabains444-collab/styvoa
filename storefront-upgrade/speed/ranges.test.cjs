const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
let active=0, peak=0, calls=0;
const param=k=>v=>({[k]:v});
const load=vm.runInNewContext(fs.readFileSync(__dirname+'/ranges.js','utf8')+';loadRanges',{
  documentId:()=>1,orderBy:param('order'),limit:param('max'),startAt:param('from'),
  startAfter:d=>({after:d.id}),endBefore:param('end'),query:(items,...opts)=>Object.assign({items},...opts),
  async getDocsFromServer({items,from,end,after,max}) {
    assert.equal(max,20);
    peak=Math.max(peak,++active);calls++;
    await new Promise(r=>setImmediate(r));active--;
    const docs=items.filter(id=>(!from||id>=from)&&(!end||id<end)&&(!after||id>after)).slice(0,max).map(id=>({id}));
    return {docs,size:docs.length};
  }
});
(async()=>{
  const ids=Array.from({length:100},(_,i)=>'p'+String(i).padStart(3,'0'));
  for(const data of [ids,[],['a',...ids.slice(5),'z'],[...ids,...ids.map(id=>id+'extra')].sort()]){
    const rows=await load(data,ids,()=>{});
    assert.deepEqual(Array.from(rows,x=>x.id),data);
    if(data===ids)assert.equal(calls,6);
  }
  assert.equal(peak,3);
  console.log('Range coverage, ordering and concurrency passed');
})().catch(e=>{console.error(e);process.exitCode=1});
