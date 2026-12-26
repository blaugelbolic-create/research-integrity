import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {validate,merge} from '../dist/evidence-core.mjs';
import {observationSummary,observationView} from '../dist/observatory-view.mjs';
const d=validate(JSON.parse(readFileSync(new URL('../dist/data/observatory-example.json',import.meta.url))));
assert.deepEqual(observationSummary(d),{groups:4,complete:4,answers:36,contextDocs:36,sourceFamilies:1,annotations:36});
assert.equal(merge(d,d).added,0);
const before=JSON.stringify(d);
for(const m of d.events.filter(e=>e.kind==='marker')){const v=observationView(d,m.id);assert(v.source.complete);assert.equal(v.peers.length,3);assert.equal(v.measurements.length,0);const r=v.source.rows.find(r=>r.answer.id===m.documentId);assert(r);assert.equal(observationView(d,r.answer.id).source.hub.id,v.source.hub.id);assert.equal(observationView(d,r.input.id).source.hub.id,v.source.hub.id);assert.equal(observationView(d,r.input.id).target.id,r.answer.id);}
assert.equal(JSON.stringify(d),before);
const m=d.events.find(e=>e.kind==='marker'),v=observationView(d,m.id),r=v.source.rows.find(r=>r.answer.id!==m.documentId);
const changed=structuredClone(d),p=changed.events.find(e=>e.id===r.input.id);let inp=JSON.parse(p.body);inp.at(-1).content+=' EXTRA';p.body=JSON.stringify(inp);assert(!observationView(changed,m.id).source.complete);assert.equal(observationView(changed,m.id).peers.length,0);
const missing=structuredClone(d);missing.events=missing.events.filter(e=>!(e.kind==='link'&&e.from===r.answer.id&&e.to===r.input.id));assert(!observationView(missing,m.id).source.complete);
const version=structuredClone(d);version.events.find(e=>e.id===r.answer.id).modelVersion='different';assert(!observationView(version,m.id).source.complete);
console.log('PASS 36 original/marker/input navigations, 4 matched groups, append-only duplicate handling; wrong prompt/missing link/version controls');
