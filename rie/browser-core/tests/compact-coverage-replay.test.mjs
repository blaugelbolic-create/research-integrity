import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spanCoverage} from '../dist/span-coverage.mjs';
const cases=JSON.parse(readFileSync(new URL('./replay/compact-candidate-coverage.json',import.meta.url)));
let full=0,partial=0,invalid=0,omitted=0;
for(const c of cases){
 // Archived offsets are Python Unicode code points; convert explicitly to UTF-16.
 const points=Array.from(c.claim),offset=i=>points.slice(0,i).join('').length;
 const spans=c.spans.map(s=>({start:offset(s.start),end:offset(s.end),quote:s.text}));
 const result=spanCoverage(c.claim,spans);
 assert.equal(result.semanticStatus,'OPEN');assert.equal(result.rejected.length,0);
 if(c.ledgerStatus!=='EXACT_SPANS_ONLY_COVERAGE_UNVERIFIED'){invalid++;assert.equal(result.status,'OPEN');}
 else if(result.status==='TEXT_COVERED_ONLY')full++;
 else partial++;
 if(c.knownOmittedQualifier){assert.equal(result.status,'OPEN');assert(result.gaps.some(g=>g.quote.includes(c.knownOmittedQualifier)));omitted++;}
}
assert.deepEqual({full,partial,invalid,omitted},{full:67,partial:28,invalid:33,omitted:6});
console.log(JSON.stringify({full,partial,invalid,omitted,replayed:cases.length,semanticApprovals:0}));
