// Validate the proof graph against held-out external structured labels, not raw-text extraction.
import fs from 'node:fs';
import {verifiedRelations} from '../verified-relations-20261227/verified-relations.mjs';
import {createHash} from 'node:crypto';
const input=JSON.parse(fs.readFileSync('pw-input.json','utf8'));
const records=[],errors=[],stats={};const hash=x=>createHash('sha256').update(x).digest('hex');
const isVar=s=>typeof s==='string'&&(['something','someone','anything','anyone'].includes(s.toLowerCase())||s.startsWith('?'));
function atom(x,vars=false,rulePremise=false){
 // The pinned OWA mirror emits '~' only for 87 negative rule conditions in this sample.
 // Under the documented OWA semantics, assess the hypothesis that it means explicit negation.
 // This is an adapter variant for this particular OWA file, NEVER general NAF support.
 if(rulePremise&&x?.polarity==='~')x={...x,polarity:'-'};
 if(!x||!['+','-'].includes(x.polarity)||[x.subject,x.relation,x.object].some(t=>typeof t!=='string'||!t.trim()))throw Error('unsupported atom representation');
 const conv=t=>{if(isVar(t)){if(!vars)throw Error('variable in a ground atom');return t.startsWith('?')?t:'?'+t.toLowerCase()}return t};
 return {predicate:'triple',args:[conv(x.subject),x.relation,conv(x.object)],sign:x.polarity};
}
const tally=(group,key)=>{stats[group]??={};stats[group][key]=(stats[group][key]||0)+1};
for(const t of input.selected){
 const qs=t.questions;let sources,facts,rules,error;
 try{
  const elements=[...t.facts,...t.rules];sources=elements.map(e=>({id:e.id,text:e.text}));const anchor=e=>({sourceId:e.id,start:0,end:e.text.length,quote:e.text});
  facts=t.facts.map(e=>({id:e.id,atom:atom(e),anchor:anchor(e)}));
  rules=t.rules.map(e=>{
   const all=[...e.premises,e.conclusion],pronouns=new Set(all.flatMap(a=>[a.subject,a.object]).filter(isVar).map(x=>x.toLowerCase()));
   if(pronouns.size>1)throw Error('multiple ambiguous variable names');
   return {id:e.id,body:e.premises.map(x=>atom(x,true,true)),head:atom(e.conclusion,true),anchor:anchor(e)};
  });
 }catch(e){error=e.message;errors.push({theory:t.id,reason:error})}
 for(const q of qs){
  let state='INCOMPLETE',reason=error??null,proofs=0,opposite=0;
  try{if(!error){
   const r=verifiedRelations({sources,facts,rules,query:atom(q.query),limits:{operations:2000000,atoms:512,proofs:128,rounds:64}});
   state=r.status;proofs=r.proof.proofs.length;opposite=r.opposite.proofs.length;reason=r.reason;
  }}catch(e){reason=e.message;}
  const actual=state==='SUPPORTED_BY_REVIEWED_RELATIONS'?'True':state==='EXPLICIT_OPPOSITE_SUPPORTED'?'False':state==='OPEN'?'Unknown':state;
  const classification=['True','False','Unknown'].includes(q.answer)?actual===q.answer?'correct':actual==='INCOMPLETE'?'incomplete':actual==='CONFLICT'?'conflict':'wrong':'unrecognized_gold';
  const base={theory:t.id,row:t.row,depth:t.depth,family:t.family,qid:q.id,qdep:q.qdep,gold:q.answer,actual,classification,reason,proofs,opposite,theory_hash:hash(t.theory_text),query_hash:hash(q.text)};
  records.push(base);for(let g of ['all','depth:'+t.depth,'family:'+t.family,'answer:'+q.answer])tally(g,classification);
 }
}
const report={dataset_revision:input.revision,data_sha256:input.data_sha256,total_theories:input.total_theories,selected_theories:input.selected.length,selected_questions:records.length,stats,errors,records,notice:'OWA-only adapter hypothesis: ~ in rule premise mapped to explicit negative. Previous strict run retained separately. Gold structured inputs, not semantic extraction. Unknown does not mean false.'};
fs.writeFileSync('proofwriter-graph-results.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({selected_theories:report.selected_theories,selected_questions:report.selected_questions,stats,errors:errors.slice(0,8),wrong_examples:records.filter(r=>r.classification==='wrong').slice(0,12)},null,2));
