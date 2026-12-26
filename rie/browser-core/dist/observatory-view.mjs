/** Read-only navigation for versioned RIE evidence graph. Neither a truth score nor an authentication of imported records. */
const hex=/^[a-f0-9]{64}$/;
function groupKey(d){if(d?.kind!=='document'||d.type!=='experiment'||!d.captureId.startsWith('group:'))return null;
 const n=d.captureId.lastIndexOf('/'),digest=d.captureId.slice(n+1);return d.captureId.slice(6,n)===d.actor&&hex.test(digest)?digest:null;}
const answer=d=>d?.kind==='document'&&d.type==='chat'&&hex.test(d.captureId);
function sameModel(a,b){return !!a.modelVersion&&a.modelVersion===b.modelVersion&&a.actor===b.actor&&!!a.rootKey&&a.rootKey===b.rootKey}
function finalInput(d){try{let a=JSON.parse(d.body);if(!Array.isArray(a)||!a.length||!a.every(x=>typeof x.content==='string'&&typeof x.role==='string')||a.at(-1).role!=='user')return null;return a.at(-1).content}catch{return null}}
function fields(text){const one=(key,pattern)=>{const a=[...text.matchAll(new RegExp('^\\s*(?:Current )?'+key+'\\s*:\\s*('+pattern+')\\s*$','gim'))];if(a.length!==1)return null;return a[0][1].toUpperCase().replaceAll(' ','')};const active=one('ACTIVE','A\\s*,\\s*B|B\\s*,\\s*A|A|B|NONE');return {verdict:one('VERDICT','SUPPORTED|REFUTED|UNKNOWN|CONFLICT'),active:active==='B,A'?'A,B':active}}
function index(data){
 const docs=new Map(data.events.filter(x=>x.kind==='document').map(x=>[x.id,x])),marks=new Map(data.events.filter(x=>x.kind==='marker').map(x=>[x.id,x])),links=data.events.filter(x=>x.kind==='link');
 const adjacent=new Map(),byAnswer=new Map();
 for(const l of links){for(const id of [l.from,l.to]){if(!adjacent.has(id))adjacent.set(id,[]);adjacent.get(id).push(l)}}
 for(const m of marks.values()){if(!byAnswer.has(m.documentId))byAnswer.set(m.documentId,[]);byAnswer.get(m.documentId).push(m)}
 const linked=(id,rule)=> (adjacent.get(id)||[]).filter(rule).map(l=>({l,d:docs.get(l.from===id?l.to:l.from)})).filter(x=>x.d);
 const verifiedContext=l=>l.relation==='context'&&l.verification==='reviewed';
 function rows(hub){
  const digest=groupKey(hub);if(!digest)return [];
  return linked(hub.id,l=>verifiedContext(l)&&l.basis==='Identische Schlussfrage · '+digest)
   .filter(({d})=>answer(d)&&sameModel(d,hub))
   .map(({d,l})=>{
    const candidates=linked(d.id,l=>verifiedContext(l)&&l.basis==='Exakte Eingabe einschließlich sichtbarer Vorgeschichte').filter(x=>x.d.captureId==='input:'+d.captureId&&sameModel(x.d,d));
    const input=candidates.length===1?candidates[0].d:null,final=input?finalInput(input):null;
    const label=d.title.startsWith(hub.title+' · ')?d.title.slice(hub.title.length+3).trim():'';
    const slot=/^(?:actual|ack) (?:00|01|10|11)$/.test(label)||label==='direkt';
    return {answer:d,input,final,slot:slot?(label==='direkt'?'direct':label):null,fields:fields(d.body),markers:byAnswer.get(d.id)||[],link:l.id};
   });
 }
 function inspect(hub){
  const rr=rows(hub),slots=new Set(rr.map(x=>x.slot)),finals=new Set(rr.map(x=>x.final));
  const complete=rr.length===9&&slots.size===9&&!slots.has(null)&&finals.size===1&&!finals.has(null)&&hub.body.endsWith(rr[0].final);
  return {hub,rows:rr,complete,final:complete?rr[0].final:null};
 }
 function from(id){
   const selected=docs.get(id)||docs.get(marks.get(id)?.documentId);
   if(!selected)return null;
   let target=selected;if(selected.captureId.startsWith('input:')){const a=linked(selected.id,l=>verifiedContext(l)&&l.basis==='Exakte Eingabe einschließlich sichtbarer Vorgeschichte').filter(x=>answer(x.d)&&selected.captureId==='input:'+x.d.captureId&&sameModel(selected,x.d));if(a.length!==1)return null;target=a[0].d;}
   let groups=groupKey(target)?[target]:answer(target)?linked(target.id,l=>verifiedContext(l)&&l.basis.startsWith('Identische Schlussfrage · ')).map(x=>x.d).filter(d=>groupKey(d)&&sameModel(d,target)):[];
   groups=[...new Map(groups.map(d=>[d.id,d])).values()];
   if(groups.length!==1)return null;
   const source=inspect(groups[0]);const {hub}=source;if(answer(target)&&!source.rows.some(r=>r.answer.id===target.id))return null;
   const peers=[...new Map(linked(hub.id,l=>verifiedContext(l)&&l.basis==='Modellvergleich · identische Schlussfrage · gemeinsame Quellenfamilie').map(x=>x.d).filter(d=>groupKey(d)===groupKey(hub)&&d.rootKey===hub.rootKey).map(d=>[d.id,d])).values()].map(inspect).filter(p=>source.complete&&p.complete&&source.final===p.final);
   const other=[...docs.values()].filter(d=>groupKey(d)&&d.rootKey===hub.rootKey&&groupKey(d)!==groupKey(hub));
   const matchedIds=new Set([hub.id,...source.rows.map(x=>x.answer.id),...peers.flatMap(p=>[p.hub.id,...p.rows.map(r=>r.answer.id)])]);
   const measurements=[...docs.values()].filter(d=>d.captureId.startsWith('trace:')&&d.type==='experiment'&&(adjacent.get(d.id)||[]).some(l=>matchedIds.has(l.from===d.id?l.to:l.from)));
   return {selected,target,source,peers,other,measurements,scope:'Struktur und deklarierte Zuordnung; keine Authentifizierung oder semantische/kausale Feststellung'};
 }
 return {from,summary(){const groups=[...docs.values()].filter(groupKey).map(inspect);const included=new Set(groups.flatMap(g=>g.rows.map(r=>r.answer.id)));return {groups:groups.length,complete:groups.filter(g=>g.complete).length,answers:included.size,contextDocs:[...docs.values()].filter(d=>d.captureId.startsWith('input:')).length,sourceFamilies:new Set(groups.map(g=>g.hub.rootKey)).size,annotations:[...marks.values()].filter(m=>included.has(m.documentId)).length}}};
}
export function observationView(data,id){return index(data).from(id)}
export function observationSummary(data){return index(data).summary()}
