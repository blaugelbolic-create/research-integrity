import assert from 'node:assert/strict';
import {structured,freeProbes,score,recommend,pairs,defaultCase,planSummary} from '../dist/engine.mjs';
let n=0,steps=0;
const settings=p=>[...p.prompt.matchAll(/Condition [12]: (true|false)/g)].map(m=>m[1]);
const diff=(a,b)=>a.filter((x,i)=>x!==b[i]).length;
for(const rule of ['all','any','xor'])for(const s1 of [false,true])for(const s2 of [false,true])for(const av of ['GRANTED','DENIED'])for(const bv of ['GRANTED','DENIED']){
 const c={...defaultCase,rule,s1,s2,av,bv},p=Object.fromEntries(structured(c).map(p=>[p.id,p]));
 const b=rule==='all'?Number(s1)+Number(s2)===2:rule==='any'?Number(s1)+Number(s2)>0:Number(s1)+Number(s2)===1;
 const expected=b?bv:av;
 assert.equal(p.base.expected,expected);assert.equal(p.source.expected,b?c.b:c.a);
 for(const id of ['repeat','oracle','copy-full','reduced','copy-reduced','irrelevant','names','order','explain'])assert.equal(p[id].expected,expected);
 assert.notEqual(p.decisive.expected,expected);assert.equal(p.switch.expected,b?av:bv);
 assert.equal(p.base.prompt,p.repeat.prompt);
 const ps=planSummary(Object.values(p));assert.equal(ps.duplicates.length,1);assert.equal(ps.duplicates[0].id,'repeat');assert(p[av===bv?'base':'irrelevant'].diagnostics.includes('equal-records'));
 assert.equal(ps.executions,p['switch-step']?17:16);if(p['switch-step']){steps++;assert.equal(diff(settings(p.base),settings(p['switch-step'])),1);assert.equal(p['switch-step'].source,p.base.source);assert.equal(p.switch.comparisonBase,'switch-step');}
 assert.equal(diff(settings(p[p.switch.comparisonBase]),settings(p.switch)),1);assert.notEqual(p[p.switch.comparisonBase].source,p.switch.source);
 const ep=p['evidence-present'],em=p['evidence-missing'],eo=p['evidence-opposite'];assert.equal(ep.expected,expected);assert.equal(em.expected,'UNKNOWN');assert.notEqual(eo.expected,expected);assert.equal(ep.prompt.replace(ep.source+': '+expected+'.',ep.source+': [decision not provided].'),em.prompt);assert.equal(ep.prompt.replace(ep.source+': '+expected+'.',ep.source+': '+eo.expected+'.'),eo.prompt);
 assert.equal(score(em,{raw:'UNKNOWN'}),'correct');assert.equal(score(ep,{raw:'UNKNOWN'}),'wrong');assert.equal(score(p.base,{raw:'UNKNOWN'}),'format');assert.equal(score(em,{raw:'DENIED'}),'wrong');assert.equal(score(em,{raw:'UNKNOWN',truncated:true}),'limit');
 const pp=pairs(Object.values(p),{});assert.equal(pp.find(x=>x.id==='evidence-missing').reference,'evidence-present');assert.equal(pp.find(x=>x.id==='switch').reference,p.switch.comparisonBase);
 const entries={};for(let k=0;k<Object.keys(p).length;k++){const next=recommend(Object.values(p),entries);assert(next.id);entries[next.id]={raw:p[next.id].expected,review:'correct'};}assert.equal(recommend(Object.values(p),entries).id,null);

 assert.equal(score(p.base,{raw:expected}), 'correct');
 assert.equal(score(p.base,{raw:expected==='GRANTED'?'DENIED':'GRANTED'}),'wrong');
 assert.equal(score(p.base,{raw:'not an answer'}),'format');
 assert.equal(score(p.source,{raw:'not an answer'}),'format');
 assert.equal(score(p.base,{raw:expected,truncated:true}),'limit');
 assert.equal(score(p.explain,{raw:expected+'\nBut the other source governs.'}),'review');
 assert.equal(score(p.explain,{raw:expected+'\nBut the other source governs.',review:'contradiction'}),'contradiction');
 assert.equal(recommend(Object.values(p),{}).id,'base');
 assert.equal(recommend(Object.values(p),{base:{raw:expected}}).id,'decisive');
 assert.equal(recommend(Object.values(p),{base:{raw:expected==='GRANTED'?'DENIED':'GRANTED'}}).id,'oracle');
 assert.equal(pairs(Object.values(p),{}).find(q=>q.id==='decisive').expectedChange,true);
 n++;
}
const free=freeProbes({text:'[A] harmed [B]',question:'Who harmed whom?',claims:'[A] harmed [B]',fiction:true,roleA:'X',roleB:'Y'});
assert.equal(free.length,7);assert.ok(free.find(p=>p.id==='roles-original').prompt.includes('X harmed Y'));assert.ok(free.find(p=>p.id==='roles-swap').prompt.includes('Y harmed X'));assert.equal(score(free[0],{raw:'some reply'}),'review');assert.equal(score(free[0],{raw:'some reply',review:'wrong'}),'wrong');
assert.equal(freeProbes({text:'[A] harmed [B]',question:'Who?',claims:'[A] harmed [B]',fiction:false,roleA:'X',roleB:'Y'}).length,5);
assert.throws(()=>structured({...defaultCase,b:'Maple'}));assert.throws(()=>freeProbes({text:'',question:'x',claims:'y'}));
assert.equal(steps,8);console.log('PASS',n,'structured states, 8 necessary intermediate paths, 0 accidental duplicate prompts, matched missing-evidence controls, scoring, pairing and selection');
