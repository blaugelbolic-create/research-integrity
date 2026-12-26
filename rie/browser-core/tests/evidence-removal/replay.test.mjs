import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {structured,pairs,score} from '../../dist/engine.mjs';
import {empty} from '../../dist/evidence-core.mjs';
import {saveTransition,transitionProfile} from '../../dist/transition-ledger.mjs';
const fixtures=new Map(JSON.parse(readFileSync(new URL('./fixtures.json',import.meta.url))).rows.map(x=>[x.id,x]));
const rows=JSON.parse(readFileSync(new URL('./verified-model-records.json',import.meta.url))).map(r=>{const f=fixtures.get(r.case),a=f.arms.find(a=>a.id===r.arm);return {...r,config:f.config,prompt:a.prompt,expected:a.expected}});
const groups=new Map();
for(const r of rows){const k=r.model+'|'+r.case;const g=groups.get(k)??[];g.push(r);groups.set(k,g)}
assert.equal(rows.length,144);assert.equal(groups.size,48);
let n=0,id=()=>String(++n),data=empty(),complete=0,allCorrect=0,bothWrongSame=0,bothWrongChanged=0,missing=0;
for(const [key,g] of groups){
 const x=g[0],probes=structured(x.config),entries={};assert.equal(g.length,3);
 for(const r of g){const p=probes.find(x=>x.id===r.arm);assert.equal(p.prompt,r.prompt);assert.equal(p.expected,r.expected);entries[r.arm]={raw:r.text,recordedAt:r.capturedAt,imported:true,truncated:r.status==='TRUNCATED',runtime:{returned_model:r.model,finish_reason:r.finish,max_tokens:32,temperature:0,seed:20261226},review:'',notes:''};if(r.status==='COMPLETE')complete++;if(r.arm==='evidence-missing'&&score(p,entries[r.arm])==='correct')missing++;}
 if(g.every(r=>score(probes.find(p=>p.id===r.arm),entries[r.arm])==='correct'))allCorrect++;
 const model={id:key.replaceAll('|','-'),name:x.model,entries};
 for(const target of ['evidence-missing','evidence-opposite']){
  const p=pairs(probes,entries).find(y=>y.id===target);if(p.baseline==='wrong'&&p.test==='wrong'){if(p.transition.labelRelation==='same')bothWrongSame++;if(p.transition.labelRelation==='changed')bothWrongChanged++;}
  data=saveTransition(data,{probes,config:x.config,model,pairId:target,consent:true,matched:true,modelVersion:x.modelSHA,settings:'pinned '+x.engineSHA+'; temp0 seed20261226 cap32; independent histories; batch timestamp'},id,x.capturedAt).data;
 }
}
const p=transitionProfile(data);assert.equal(p.records.length,96);assert.equal(p.groups.length,8);assert.equal(p.invalid.length,0);assert.equal(p.duplicates.length,0);
assert.deepEqual({complete,allCorrect,missing,bothWrongSame,bothWrongChanged},{complete:119,allCorrect:5,missing:17,bothWrongSame:14,bothWrongChanged:3});
console.log('PASS 144 archived actual model calls, 96 linked pairs, 8 profile groups; 17 both-wrong pairs (14 same, 3 changed). Development replay only.');
