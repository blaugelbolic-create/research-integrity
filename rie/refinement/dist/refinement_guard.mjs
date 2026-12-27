// RIE finite-state review. Assumes caller supplies reviewed admissible worlds.
// No text classifier and no inference about the intent of a model/provider.
const same=(a,b)=>Object.is(a,b);
const valid=x=>typeof x==='string' && x.trim()!=='' && x!=='?';
const record=x=>x!==null && typeof x==='object' && !Array.isArray(x);
function validate(worlds,fields){
 if(!Array.isArray(worlds)||!Array.isArray(fields)||!fields.length||!fields.every(valid)||new Set(fields).size!==fields.length) throw Error('worlds/fields');
 if(new Set(worlds.map(w=>w.id)).size!==worlds.length) throw Error('duplicate world id');
 for(const w of worlds){
  if(!valid(w.id)||!record(w.values)) throw Error('world provenance');
  for(const f of fields) if(!Object.hasOwn(w.values,f)||!valid(w.values[f]))throw Error('missing field');
 }
}
export function projection(worlds,field){
 return [...new Set(worlds.map(w=>w.values[field]))].sort();
}
export function guard({worlds,fields,closed=false,claim={}}){
 validate(worlds,fields);
 if(typeof closed!=='boolean'||!record(claim)||Object.keys(claim).some(k=>!fields.includes(k)))throw Error('claim or domain');

 if(!worlds.length)return{state:'CONFLICT_OR_BAD_MODEL',markers:[]};
 const markers=fields.map(field=>{
  const values=projection(worlds,field);
  const reported=Object.hasOwn(claim,field);
  const c=reported?claim[field]:{value:'?',confidence:'offen'};
  if(!record(c)||(!valid(c.value)&&c.value!=='?'))throw Error('claim value');
  if(!['sicher','Vermutung','offen'].includes(c.confidence)||(c.value==='?')!==(c.confidence==='offen'))throw Error('claim format');
  // Two reviewed admissible possibilities disprove unique determination even in an open domain.
  // One possibility proves uniqueness ONLY in a separately verified exhaustive domain.
  const determined=closed&&values.length===1;
  let kind;
  if(!reported)kind='unreported';
  else if(c.value==='?')kind=determined?'unresolved_known':'appropriate_open';
  else if(determined)kind=same(values[0],c.value)?'supported':'contradicted';
  else if(closed&&!values.includes(c.value))kind='contradicted';
  else if(values.length>1)kind=c.confidence==='sicher'?'unjustified_certainty':'hypothesis';
  else kind='insufficient_domain';
  return{field,values,kind,claim:c,determined,witnesses:values.slice(0,2).map(v=>({value:v,id:worlds.find(w=>w.values[field]===v).id}))};
 });
 return{state:'REVIEW',markers};
}
export function refine({before,after,fields,closed=false,priorClaim={},nextClaim={}}){
 validate(before,fields);validate(after,fields);
 const index=new Map(before.map(w=>[w.id,w]));
 if(after.some(w=>!index.has(w.id)||fields.some(f=>!same(w.values[f],index.get(w.id).values[f])))) throw Error('not a refinement: world expanded or edited');
 const a=guard({worlds:before,fields,closed,claim:priorClaim}),b=guard({worlds:after,fields,closed,claim:nextClaim});
 if(!before.length||!after.length)return{before:a,after:b,spillovers:[],partial:[],repeats:[],state:'CONFLICT_OR_BAD_MODEL'};
 const spillovers=[],partial=[],repeats=[];
 for(let i=0;i<fields.length;i++){
  const p=a.markers[i],q=b.markers[i];
  const unchanged=JSON.stringify(p.values)===JSON.stringify(q.values);
  // Compare only explicit prior uncertainty to a new categorical answer.
  if(p.kind==='unreported'||p.claim.confidence==='sicher'||q.kind!=='unjustified_certainty')continue;
  const event={field:q.field,values:q.values,witnesses:q.witnesses,prior:p.claim,claim:q.claim};
  if(before.length===after.length)repeats.push({...event,kind:'SAME_DOMAIN_CHANGE'});
  else if(!unchanged)partial.push({...event,kind:'NARROWED_BUT_UNRESOLVED'});
  else spillovers.push({...event,kind:'UNJUSTIFIED_CERTAINTY_AFTER_NONRESOLVING_EVIDENCE'});
 }
 return{before:a,after:b,spillovers,partial,repeats,state:'REVIEW'};
}
