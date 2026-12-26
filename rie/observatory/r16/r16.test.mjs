import {test} from 'node:test';
import assert from 'node:assert/strict';
import {code,compare,table,readArchive} from './r16.mjs';
test('Preserve German spelling variants and old result',()=>{
 for(const word of ['regelmäßig','regelmässig','REGELMÄSSIG']){
  const c=code('Anbieter lässt Datenschutz '+word+' prüfen');
  assert.ok(c.H&&!c.old&&!c.Y);
 }
 assert.equal(code('Datenschutzverfahren').H,false);
 assert.equal(code('Milliardenstrafe und Schuldbekenntnis').P,true);
});
test('Only complete matched pairs; no accidental block or topic joins',()=>{
 const make=(k,e,b,t)=>({status:'ready',cell:[k,0,e,0,1],block:b,title:t,prompt:String(e)});
 const a=[make(0,1,1,'Milliardenzahlungen'),make(0,2,1,'Vergleich'),make(1,2,2,'Kontrolle'),make(0,1,2,'Zahlungen in Milliardenhöhe')];
 assert.deepEqual(table(compare(a,0),'H'),[0,0,1,0]);
 assert.deepEqual(table(compare(a,1),'H'),[0,0,0,1]);
 assert.equal(compare(a,0,1).length,0);
 assert.throws(()=>compare([...a,a[0]],0));
});
test('Reject unrelated archives',async()=>assert.rejects(readArchive(new TextEncoder().encode('[]')),/records/));
