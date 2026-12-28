import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {extractTheory,extractQuery} from './extract.mjs';
import {verifiedRelations} from '../verified-relations-20261227/verified-relations.mjs';
const arg=process.argv[2];if(!['dev','holdout'].includes(arg))throw Error('split required');
const data=JSON.parse(fs.readFileSync('/tmp/rie-pw-'+arg+'.json','utf8'));
const hash=s=>createHash('sha256').update(s).digest('hex');
const isvar=s=>['someone','something','anyone','anything'].includes(s.toLowerCase())||s.startsWith('?');
function goldAtom(a,rule=false){
 const conv=s=>isvar(s)?'?x':s.toLowerCase();
 return {predicate:'triple',args:[conv(a.subject),a.relation,conv(a.object)],sign:rule&&a.polarity==='~'?'-':a.polarity};
}
const key=a=>JSON.stringify([a.predicate,a.args,a.sign]);
function sentKey(r){return r.kind==='fact'?'F'+key(r.atom):'R'+JSON.stringify([r.body.map(key).sort(),key(r.head)])}
function multi(xs){const m=new Map();for(const x of xs)m.set(x,(m.get(x)||0)+1);return m}
const totals={theories:0,completeTheories:0,exactTheories:0,sourceGold:0,sourceParsed:0,sourceExact:0,sourceWrong:0,sourceMissed:0,queryGold:0,queryParsed:0,queryExact:0,correct:0,wrong:0,incomplete:0,conflict:0,decisive:0,decisiveCorrect:0,decisiveWrong:0};
const stats={},records=[],sentenceErrors=[],queryErrors=[];
const tally=(group,k)=>{stats[group]??={};stats[group][k]=(stats[group][k]??0)+1};
for(const t of data.selected){
 // Extract ONLY from full raw theory text, not gold segmentation.
 const pred=extractTheory(t.theory_text);
 for(const sp of pred.spans){const a=sp.anchor;if(t.theory_text.slice(a.start,a.end)!==a.quote)throw Error('anchor mismatch')}
 const covered=pred.spans.map(s=>s.anchor);
 let position=0;for(const a of covered){
  if(t.theory_text.slice(position,a.start).trim())throw Error('unrepresented text');
  position=a.end;
 }
 if(t.theory_text.slice(position).trim())throw Error('unrepresented text tail');
 // Score after extraction, against the independently supplied structured representation.
 const gold=[...t.facts.map(f=>({quote:f.text,kind:'fact',atom:goldAtom(f)})),...t.rules.map(r=>({quote:r.text,kind:'rule',body:r.premises.map(a=>goldAtom(a,true)),head:goldAtom(r.conclusion)}))];
 const expected=multi(gold.map(g=>g.quote+'\0'+sentKey(g)));
 let exact=0;const actual=pred.spans.filter(s=>s.kind!=='unparsed');
 for(const p of actual){
  const k=p.anchor.quote+'\0'+sentKey(p);if((expected.get(k)||0)>0){expected.set(k,expected.get(k)-1);exact++;}
  else sentenceErrors.push({theory:t.id,hash:hash(p.anchor.quote),category:'wrong_relation',...(arg==='dev'?{quote:p.anchor.quote,parsed:sentKey(p),gold:gold.filter(g=>g.quote===p.anchor.quote).map(sentKey)}:{})});
 }
 for(const e of pred.unparsed)sentenceErrors.push({theory:t.id,hash:hash(t.theory_text.slice(e.start,e.end)),category:'unparsed',reason:e.reason,...(arg==='dev'?{quote:t.theory_text.slice(e.start,e.end)}:{})});
 totals.theories++;totals.sourceGold+=gold.length;totals.sourceParsed+=actual.length;totals.sourceExact+=exact;totals.sourceWrong+=actual.length-exact;totals.sourceMissed+=gold.length-exact;
 const complete=!pred.unparsed.length;
 if(complete)totals.completeTheories++;
 if(complete&&exact===gold.length&&actual.length===gold.length)totals.exactTheories++;
 for(const q of t.questions){
  totals.queryGold++;let query,reason=null,state='INCOMPLETE',queryExact=false,verdict;
  try{query=extractQuery(q.text);totals.queryParsed++;
   queryExact=key(query)===key(goldAtom(q.query));
   if(queryExact)totals.queryExact++;else queryErrors.push({id:t.id,q:q.id,hash:hash(q.text),reason:'wrong_query',...(arg==='dev'?{quote:q.text,parsed:key(query),gold:key(goldAtom(q.query))}:{})});
  }catch(e){reason=e.message;queryErrors.push({id:t.id,q:q.id,hash:hash(q.text),reason,...(arg==='dev'?{quote:q.text}:{})})}
  if(query&&complete){
   try{
    const r=verifiedRelations({sources:[pred.source],facts:pred.facts,rules:pred.rules,query,limits:{operations:2000000,atoms:512,proofs:128,rounds:64}});
    state=r.status;reason=r.reason;
   }catch(e){reason=e.message}
  }else if(!complete)reason='unparsed source';
  verdict=state==='SUPPORTED_BY_REVIEWED_RELATIONS'?'True':state==='EXPLICIT_OPPOSITE_SUPPORTED'?'False':state==='OPEN'?'Unknown':state;
  const classification=verdict===q.answer?'correct':verdict==='INCOMPLETE'?'incomplete':verdict==='CONFLICT'?'conflict':'wrong';
  totals[classification]++;if(['True','False'].includes(verdict)){totals.decisive++;totals[classification==='correct'?'decisiveCorrect':'decisiveWrong']++;}
  for(const g of ['all','depth:'+t.depth,'family:'+t.family,'answer:'+q.answer])tally(g,classification);
  records.push({theory:t.id,row:t.row,q:q.id,depth:t.depth,family:t.family,gold:q.answer,actual:verdict,classification,reason,theoryComplete:complete,sourceExact:exact,sourceGold:gold.length,queryExact,theoryHash:hash(t.theory_text),queryHash:hash(q.text)});
 }
}
const report={split:arg,datasetHash:data.sha256,totals,stats,records,sentenceErrors,queryErrors,notice:'Controlled English candidate grammar. No natural-language validity outside domain; no gold passed to execution. Incomplete distinct from unknown.'};
fs.writeFileSync('/tmp/rie-pw-'+arg+'-results.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({totals,stats,sentenceErrors:sentenceErrors.slice(0,12),queryErrors:queryErrors.slice(0,8)},null,2));
