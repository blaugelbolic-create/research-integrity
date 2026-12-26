import fs from 'node:fs';import {gunzipSync} from 'node:zlib';import {createHash} from 'node:crypto';import assert from 'node:assert/strict';
import {validate} from '../dist/evidence-core.mjs';import {makeIndex} from '../dist/readout-view.mjs';import {relationNetwork,patterns} from '../dist/relations-map.mjs';import {renderRelationNetwork} from '../dist/relations-map-ui.mjs';
const d=validate(JSON.parse(gunzipSync(Buffer.from(fs.readFileSync(new URL('../dist/data/readout-288.json.gz.b64',import.meta.url),'utf8'),'base64'))));
const {groups,rows}=makeIndex(d);groups.forEach((g,i)=>{g.num=i+1;g.rows.forEach(r=>r.group=g)});
const sel=rows.find(r=>r.doc.id==='rie-gen-51981614169-17'),n=relationNetwork(rows,sel);
assert.equal(n.pattern.id,'conflict');assert.equal(n.relatedAll.length,11);assert.equal(n.pairs.length,5);assert.equal(n.measurement.firstRaw,'0');assert(n.patterns.some(p=>p.id==='correct_later_wrong_first'));assert(n.patterns.some(p=>p.id==='code_reason'));
assert.equal(n.local.length+n.controls.length,n.localEligible);assert.equal(n.cohort.length,16);assert.equal(n.excluded,8);
const c=relationNetwork(rows,sel,'revision');assert(c.local.includes(sel));assert(c.otherEligible<=48);
for(const r of rows){
 const n=relationNetwork(rows,r);assert(n&&n.pairs.length===5&&n.measurement);
 if(r.review.finish==='CAP'){assert(n.patterns.some(p=>p.id==='cap'));assert(!n.patterns.some(p=>['wrong','correct','conflict'].includes(p.id)))}
 if(n.pattern){assert(n.local.includes(r));assert.equal(n.local.length+n.controls.length,n.localEligible);assert(n.relatedAll.every(x=>n.pattern.eligible(x)&&n.pattern.hit(x)))}
}
const cap=rows.find(r=>r.review.family==='branching'&&r.doc.actor.includes('Qwen3')&&r.mode==='free');
const a=relationNetwork(rows,cap,'cap');assert.equal(a.local.length,16);assert.equal(a.localEligible,16);assert.equal(a.relatedAll.length,70);assert.equal(a.allEligible,192);assert.equal(a.controls.length,0);
const b=rows.find(r=>r.doc.id!==sel.doc.id&&r.group===sel.group);const copy={...b,group:{...b.group,complete:false}};assert.equal(relationNetwork(rows,copy),null);
const html=renderRelationNetwork(n);assert(html.includes('11/218')||html.includes('11/'+n.allEligible));assert(html.includes('Gegenbeispiele'));assert(html.includes('0 = step 1 is the first invalid step'));assert(html.includes('Messprotokoll in Evidenzkarte öffnen'));
console.log('PASS 288 navigable answer paths; distinct denominators, cap not wrong, 11 conflicts, 70 capped, verified linked traces; incomplete group rejected');
