// Literal coverage only. Coordinates are UTF-16 (JavaScript slice); no semantic approval.
export function spanCoverage(body,spans) {
 if(typeof body!=='string'||!body.trim()||!Array.isArray(spans))throw Error('Originaltext und Anker erforderlich.');
 const valid=[],rejected=[];
 for(const x of spans){
  if(!x||!Number.isSafeInteger(x.start)||!Number.isSafeInteger(x.end)||x.start<0||x.end>body.length||x.start>=x.end||typeof x.quote!=='string'||body.slice(x.start,x.end)!==x.quote||!x.quote.trim()){
   rejected.push(x??null);continue;
  }
  // Reject offsets that split UTF-16 surrogate pairs.
  const split=i=>i>0&&i<body.length&&/[\uD800-\uDBFF]/.test(body[i-1])&&/[\uDC00-\uDFFF]/.test(body[i]);
  if(split(x.start)||split(x.end)){rejected.push(x);continue;}
  valid.push({start:x.start,end:x.end,quote:x.quote});
 }
 const merged=[];
 for(const x of valid.sort((a,b)=>a.start-b.start||a.end-b.end)){
  const prev=merged.at(-1);if(prev&&x.start<=prev.end)prev.end=Math.max(prev.end,x.end);
  else merged.push({start:x.start,end:x.end});
 }
 const gaps=[];let pos=0;
 const gap=(start,end)=>{if(start<end)gaps.push({start,end,quote:body.slice(start,end),nonWhitespace:!!body.slice(start,end).trim()})};
 for(const x of merged){gap(pos,x.start);pos=x.end;}gap(pos,body.length);
 return {coordinateUnit:'UTF-16',status:rejected.length||!valid.length||gaps.some(g=>g.nonWhitespace)?'OPEN':'TEXT_COVERED_ONLY',valid,merged,gaps,rejected,semanticStatus:'OPEN'};
}
