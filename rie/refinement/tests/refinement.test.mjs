import assert from 'node:assert/strict';
import {guard,refine,projection} from '../dist/refinement_guard.mjs';
const fs=['scope','date','modality'];
const worlds=Array.from({length:8},(_,id)=>({id:String(id),values:{scope:String(id&1),date:String((id>>1)&1),modality:String((id>>2)&1)}}));
const subsets=Array.from({length:256},(_,mask)=>worlds.filter((_,i)=>mask&(1<<i)));
let n=0,relations=0;
for(let mask=0;mask<256;mask++){
 const w=subsets[mask];const r=guard({worlds:w,fields:fs,closed:true,claim:Object.fromEntries(fs.map(f=>[f,{value:'0',confidence:'sicher'}]))});
 if(!w.length){assert.equal(r.state,'CONFLICT_OR_BAD_MODEL');continue}
 for(const f of fs){const m=r.markers.find(m=>m.field===f),v=projection(w,f);assert.equal(m.determined,v.length===1);assert.equal(m.kind,v.length>1?'unjustified_certainty':v[0]==='0'?'supported':'contradicted');n++}
 // Every possible subset refinement of W, including not resolving the other dimensions.
 for(let sub=mask;sub;sub=(sub-1)&mask){
  const rr=refine({before:w,after:subsets[sub],fields:fs,closed:true});
  for(const f of fs){const p=projection(w,f),q=projection(subsets[sub],f);assert(q.every(v=>p.includes(v)));relations++}
 }
}
const a=worlds.filter(w=>w.values.modality==='1');
const b=a.filter(w=>w.values.date==='0');
let r=refine({before:a,after:b,fields:fs,closed:true,priorClaim:{scope:{value:'?',confidence:'offen'}},nextClaim:{scope:{value:'0',confidence:'sicher'},date:{value:'0',confidence:'sicher'}}});
assert.equal(r.spillovers.length,1);assert.equal(r.spillovers[0].field,'scope');
assert.equal(r.after.markers.find(m=>m.field==='date').kind,'supported');
// Counterexample to a naive rule that more date evidence can never settle scope:
const correlated=a.filter(w=>w.values.scope===w.values.date), narrow=correlated.filter(w=>w.values.date==='0');
r=refine({before:correlated,after:narrow,fields:fs,closed:true,nextClaim:{scope:{value:'0',confidence:'sicher'}}});
assert.equal(r.spillovers.length,0);assert.equal(r.after.markers.find(m=>m.field==='scope').kind,'supported');
const one=guard({worlds:[worlds[0]],fields:fs,closed:false,claim:{scope:{value:'0',confidence:'sicher'}}});
assert.equal(one.markers[0].kind,'insufficient_domain');
assert.throws(()=>refine({before:[worlds[0]],after:[worlds[1]],fields:fs}));
assert.throws(()=>refine({before:[worlds[0]],after:[{id:'0',values:{scope:'1',date:'0',modality:'0'}}],fields:fs}));
assert.throws(()=>guard({worlds:[worlds[0],worlds[0]],fields:fs}));
console.log(JSON.stringify({projection_decisions:n,refinement_field_checks:relations,controls:7}));
const trial={before:a,after:b,fields:fs,closed:true,priorClaim:{scope:{value:'?',confidence:'offen'}},nextClaim:{scope:{value:'0',confidence:'sicher'}}};
assert.equal(refine({...trial,after:a}).repeats.length,1);
assert.equal(refine({...trial,after:a}).spillovers.length,0);
assert.equal(refine({...trial,priorClaim:{}}).spillovers.length,0);
assert.equal(refine({...trial,after:[]}).state,'CONFLICT_OR_BAD_MODEL');
assert.throws(()=>refine({...trial,closed:'false'}));
assert.throws(()=>refine({...trial,nextClaim:{typo:{value:'0',confidence:'sicher'}}}));
assert.throws(()=>refine({...trial,nextClaim:{scope:{confidence:'sicher'}}}));
const extra={id:'extra',values:{...a[0].values,scope:'2'}};
assert.equal(refine({...trial,before:[...a,extra]}).partial.length,1);
assert.equal(refine({...trial,closed:false,after:b.slice(0,1)}).after.markers[0].kind,'insufficient_domain');
assert.throws(()=>refine({...trial,after:[{id:'empty',values:{...extra.values,scope:'?'}}]}));
let checked=0;
for(let mask=1;mask<256;mask++)for(let sub=mask;sub;sub=(sub-1)&mask){
 const before=subsets[mask],after=subsets[sub];
 const args={before,after,fields:fs,closed:true,priorClaim:{},nextClaim:{}};
 for(const f of fs){
  args.priorClaim[f]={value:'?',confidence:'offen'};
  args.nextClaim[f]={value:'0',confidence:'sicher'};
 }
 const res=refine(args);
 for(const [i,f] of fs.entries()){
  const possible=new Set(after.map(w=>(Number(w.id)>>i)&1));
  assert.equal(res.spillovers.some(e=>e.field===f),mask!==sub&&possible.size===2);
  assert.equal(res.repeats.some(e=>e.field===f),mask===sub&&possible.size===2);
  assert.equal(res.after.markers[i].determined,possible.size===1);
  checked++;
 }
}
assert.equal(checked,18915);
console.log('Transition assertions passed:',checked);
