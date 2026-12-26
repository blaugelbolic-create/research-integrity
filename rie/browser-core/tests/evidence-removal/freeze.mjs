import {structured,defaultCase} from '../../dist/engine.mjs';
import assert from 'node:assert/strict';
const rows=[];
for(const rule of ['all','any','xor'])for(const [i,s1,s2] of [[0,false,false],[1,false,true],[2,true,false],[3,true,true]]){
 // Balanced same/opposite and granted/denied across the full four-state rule block.
 const controlling=rule==='all'?s1&&s2:rule==='any'?s1||s2:s1!==s2;
 const value=i%2?'DENIED':'GRANTED',other=i<2?value:value==='GRANTED'?'DENIED':'GRANTED';
 const c={...defaultCase,rule,s1,s2,av:controlling?other:value,bv:controlling?value:other};
 const probes=structured(c).filter(p=>p.id.startsWith('evidence-'));
 assert.equal(probes.length,3);assert.equal(probes[0].expected,value);assert.equal(probes[1].expected,'UNKNOWN');
 rows.push({id:rule+'-'+i,config:c,arms:probes.map(p=>({id:p.id,prompt:p.prompt,expected:p.expected}))});
}
console.log(JSON.stringify({version:'1.9.0',rows},null,2));
