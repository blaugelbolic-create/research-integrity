import fs from 'node:fs';import {gunzipSync} from 'node:zlib';import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {makeIndex,chooseReadoutExample} from '../dist/readout-view.mjs';
import {validate} from '../dist/evidence-core.mjs';
const d=validate(JSON.parse(gunzipSync(Buffer.from(fs.readFileSync(new URL('../dist/data/readout-288.json.gz.b64',import.meta.url),'utf8'),'base64'))));
const {groups,rows}=makeIndex(d);
assert.equal(groups.length,48);
for(const g of groups){
 const x=chooseReadoutExample(d,false,g.rows[0].doc.id);
 const subset=makeIndex(validate(x.data));
 assert.equal(subset.groups.length,1);
 assert.ok(subset.groups[0].complete);
 assert.ok(subset.rows.every(r=>r.base===g.rows[0].base&&r.trace));
}
assert.deepEqual(['CORRECT','WRONG','CONFLICT','CAP','OPEN'].map(k=>rows.filter(r=>r.review.decision===k).length),[111,92,11,70,4]);
assert.throws(()=>chooseReadoutExample(d,false,'invalid'));
