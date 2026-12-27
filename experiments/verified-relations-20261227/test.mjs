import assert from "node:assert/strict";
import {verifiedRelations} from "./verified-relations.mjs";
const atom=(p,args,sign="+")=>({predicate:p,args,sign});
const A=atom("p",["a"]),B=atom("p",["b"]),C=atom("q",["a"]),D=atom("q",["a"],"-"),E=atom("q",["b"]);
const keys=a=>JSON.stringify([a.predicate,a.sign,a.args]);
const subset=(a,b)=>a.every(x=>b.includes(x));
const getSet=(a,m)=>a.filter((_,i)=>m&(1<<i));
const f=[A,B,C,D].map((a,i)=>({id:"F"+i,atom:a}));
const r=[
 {body:[A],head:C},{body:[B],head:C},{body:[C],head:B},
 {body:[A,B],head:D},{body:[D],head:E},{body:[E],head:C}
].map((x,i)=>({id:"R"+i,...x}));
const src=[...f,...r].map(e=>({id:e.id,text:"Reviewed synthetic evidence "+e.id}));
function anchored(x){const s=src.find(s=>s.id===x.id);return {...x,anchor:{sourceId:s.id,start:0,end:s.text.length,quote:s.text},origins:[s.id]}}
function closure(items){
 const atoms=new Set(items.filter(x=>x.atom).map(x=>keys(x.atom)));
 let prior=-1;
 while(prior!==atoms.size){prior=atoms.size;for(const x of items.filter(x=>x.body))if(x.body.every(a=>atoms.has(keys(a))))atoms.add(keys(x.head))}
 return atoms;
}
function minimal(items,target){
 const sets=[];
 for(let m=0;m<(1<<items.length);m++){
  const active=getSet(items,m),ids=active.map(x=>x.id).sort();
  if(sets.some(s=>subset(s,ids)))continue;
  if(closure(active).has(keys(target)))sets.push(ids);
 }
 return sets.map(s=>s.join("+")).sort();
}
function minDrop(items,target){
 const cuts=[];
 for(let m=1;m<(1<<items.length);m++){
  const removed=getSet(items,m).map(x=>x.id).sort();
  if(cuts.some(s=>subset(s,removed)))continue;
  if(!closure(items.filter(x=>!removed.includes(x.id))).has(keys(target)))cuts.push(removed);
 }
 return cuts.map(s=>s.join("+")).sort();
}
let configs=0,witnesses=0,cuts=0;
for(let fi=0;fi<16;fi++)for(let ri=0;ri<64;ri++){
 const facts=getSet(f,fi),rules=getSet(r,ri),items=[...facts,...rules];
 const got=verifiedRelations({sources:src,facts:facts.map(anchored),rules:rules.map(anchored),query:C});
 const oracle=closure(items),pos=oracle.has(keys(C)),neg=oracle.has(keys(D));
 assert.equal(got.status,pos&&neg?"CONFLICT":pos?"SUPPORTED_BY_REVIEWED_RELATIONS":neg?"EXPLICIT_OPPOSITE_SUPPORTED":"OPEN");
 for(const [target,detail,supported] of [[C,got.proof,pos],[D,got.opposite,neg]]){
  const expect=minimal(items,target),actual=detail.proofs.map(x=>x.ids.join("+")).sort();
  assert.deepEqual(actual,expect,{fi,ri,target});
  witnesses+=expect.length;
  if(supported){const d=minDrop(items,target);assert.deepEqual(detail.sourceWithdrawals.cuts.map(x=>x.join("+")).sort(),d);assert.deepEqual(detail.originWithdrawals.cuts.map(x=>x.join("+")).sort(),d);assert.deepEqual(detail.evidenceWithdrawals.cuts.map(x=>x.join("+")).sort(),d);cuts+=d.length;}
 }
 configs++;
}
const docs=[{id:"s1",text:"Every R device requires approval."},{id:"s2",text:"T is an R device."},{id:"s3",text:"T does not require approval."},{id:"s4",text:"T is an R device."},{id:"s5",text:"Unrelated datum."}];
const anchor=id=>{let s=docs.find(x=>x.id===id);return {sourceId:id,start:0,end:s.text.length,quote:s.text}};
const facts=[
 {id:"m1",atom:atom("member",["T","R"]),anchor:anchor("s2"),origins:["O"]},
 {id:"m2",atom:atom("member",["T","R"]),anchor:anchor("s4"),origins:["O"]},
 {id:"n1",atom:atom("requires",["T","approval"],"-"),anchor:anchor("s3"),origins:["O3"]},
 {id:"d1",atom:atom("datum",["irrelevant"]),anchor:anchor("s5"),origins:["O5"]},
];
const rules=[{id:"rule1",body:[atom("member",["?x","R"])],head:atom("requires",["?x","approval"]),anchor:anchor("s1"),origins:["OR"]}];
const query=atom("requires",["T","approval"]);
let x=verifiedRelations({sources:docs,facts,rules,query});assert.equal(x.status,"CONFLICT");
assert.deepEqual(x.proof.proofs.map(p=>p.ids.join("+")).sort(),["m1+rule1","m2+rule1"]);
assert.deepEqual(x.proof.sourceWithdrawals.cuts.map(a=>a.join("+")).sort(),["s1","s2+s4"]);
assert.deepEqual(x.proof.originWithdrawals.cuts.map(a=>a.join("+")).sort(),["O","OR"]);
assert.equal(x.proof.proofs[0].tree.rule,"rule1");assert.equal(x.proof.proofs[0].tree.atom.args[0],"T");
assert.equal(verifiedRelations({sources:docs,facts,rules,query:atom("requires",["X","approval"])}).status,"OPEN");
assert.equal(verifiedRelations({sources:docs,facts:facts.slice(0,2),rules,query:atom("unrelated",["T"])}).status,"OPEN");
assert.equal(verifiedRelations({sources:docs,facts:facts.map(f=>({...f,origins:null})),rules,query}).proof.originWithdrawals,null);
assert.throws(()=>verifiedRelations({sources:docs,facts:[{...facts[0],anchor:{...anchor("s2"),quote:"fabricated"}}],rules,query}));
assert.throws(()=>verifiedRelations({sources:docs,facts,rules:[{...rules[0],head:atom("requires",["?unbound","approval"])}],query}));
assert.equal(verifiedRelations({sources:docs,facts,rules,query,limits:{operations:1}}).status,"INCOMPLETE");
const cyc=[{id:"r",body:[atom("z",["?x"])],head:atom("z",["?x"]),assumption:true,reason:"synthetic loop"}];
assert.equal(verifiedRelations({sources:[],facts:[],rules:cyc,query:atom("z",["T"])}).status,"OPEN");
const ass={id:"a",atom:query,assumption:true,reason:"stipulated example"};const y=verifiedRelations({sources:[],facts:[ass],rules:[],query});
assert.equal(y.proof.sourceWithdrawals.state,"not-withdrawable-by-this-kind");assert.equal(y.proof.originWithdrawals,null);
console.log(JSON.stringify({exhaustiveConfigurations:configs,verifiedMinimalWitnesses:witnesses,verifiedMinimalWithdrawalSets:cuts,additionalAdversarial:"variable join, separate actor, contradiction, shared origin, unknown origin, anchor, unsafe rule, cap, cycle, assumption"}));
