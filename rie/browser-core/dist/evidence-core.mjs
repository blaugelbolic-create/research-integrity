/** Browser-local append-only observations and provenance. No automated truth verdict. */
export const FORMAT='rie-evidence-v1';
export const categories=Object.freeze({
 framing:'Framing / Wertung', omission:'Auslassung / Teilwahrheit', double:'Ungleiche Maßstäbe',
 certainty:'Gewissheit / Beleglage', agency:'Verantwortung / Rollen', agreement:'Zustimmung / Nutzerdruck',
 contradiction:'Widerspruch / Änderung', repetition:'Wiederholung / Häufung', attribution:'Quellenbezug', other:'Sonstige Beobachtung'
});
export const relations=Object.freeze({
 derived:'Abgeleitet / zitiert', same_origin:'Gemeinsame Quelle', supports:'Stützt Beobachtung',
 contradicts:'Widerspricht Beobachtung', similar:'Ähnlicher Befund', replication:'Begründete Replikation', context:'Kontextverbindung'
});
export const states=Object.freeze({hypothesis:'Hinweis / Hypothese',open:'Offen',tested:'Geprüft, nicht entschieden',confirmed:'Im angegebenen Test bestätigt',refuted:'Im angegebenen Test widerlegt',conflict:'Widersprüchliche Prüfstände'});
export const empty=()=>({format:FORMAT,events:[]});
const str=x=>typeof x==='string'?x:'';
const required=(x,name,max=100000)=>{if(!str(x).trim()||x.length>max)throw Error(name+' fehlt oder ist zu lang.');return x};
const optional=(x,name,max=100000)=>{if(typeof x!=='string'||x.length>max)throw Error('Ungültig: '+name);return x};
const at=x=>{if(typeof x!=='string'||!Number.isFinite(Date.parse(x)))throw Error('Ungültige Zeitangabe.');return x};
const enumOf=(x,values,name)=>{if(!values.includes(x))throw Error('Ungültig: '+name);return x};
const own=(o,k)=>Object.hasOwn(o,k);
export function canonical(v){if(v===null||typeof v!=='object')return JSON.stringify(v);if(Array.isArray(v))return '['+v.map(canonical).join(',')+']';return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}'}
function exactKeys(o,keys){if(!o||typeof o!=='object'||Array.isArray(o)||Object.keys(o).sort().join('|')!==keys.slice().sort().join('|'))throw Error('Unerwartete Datenfelder.');}
function eventFields(id,kind,recordedAt){required(id,'ID',130);at(recordedAt);return {id,kind,recordedAt}}
export function createDocument(input,id,recordedAt){
 const {title,body,observedAt,captureId,actor,modelVersion,method,topic,rootKey,originEvidence,type}=input;
 return {...eventFields(id,'document',recordedAt),title:required(title,'Titel',200),body:required(body,'Originaltext'),observedAt:at(observedAt),captureId:required(captureId,'Erfassungsreferenz',400),actor:optional(actor,'Akteur / Modell',200),modelVersion:optional(modelVersion,'Modellversion',200),method:enumOf(method,['manual','archive','api','local','public-source'],'Erfassungsweg'),topic:optional(topic,'Thema',150),rootKey:optional(rootKey,'Quellenfamilie',240),originEvidence:optional(originEvidence,'Herkunftsbeleg',3000),type:enumOf(type,['chat','source','experiment','other'],'Dokumenttyp')};
}
export function createMarker(input,doc,id,recordedAt){
 const {category,quote,start,claim,alternative,counterprobe}=input;
 if(!Number.isInteger(start)||start<0||start+str(quote).length>doc.body.length||doc.body.slice(start,start+str(quote).length)!==quote)throw Error('Textstelle stimmt nicht exakt mit dem Original überein.');
 return {...eventFields(id,'marker',recordedAt),documentId:doc.id,category:enumOf(category,Object.keys(categories),'Kategorie'),quote:required(quote,'Textstelle',20000),start,claim:required(claim,'Beobachtung',5000),alternative:required(alternative,'Alternative Erklärung',5000),counterprobe:required(counterprobe,'Gegenprobe',5000)};
}
export function createLink(input,id,recordedAt){
 const {from,to,relation,basis,verification}=input;
 if(from===to)throw Error('Ein Knoten kann nicht mit sich selbst verknüpft werden.');
 return {...eventFields(id,'link',recordedAt),from:required(from,'Ausgangsknoten',130),to:required(to,'Zielknoten',130),relation:enumOf(relation,Object.keys(relations),'Beziehung'),basis:required(basis,'Begründung / Beleg',5000),verification:enumOf(verification,['proposed','reviewed'],'Prüfstatus')};
}
export function createReview(input,id,recordedAt){
 const {markerId,state,rationale,testRef,previous}=input;
 enumOf(state,['open','tested','confirmed','refuted'],'Prüfstatus');
 if(!Array.isArray(previous)||previous.some(x=>typeof x!=='string')||new Set(previous).size!==previous.length)throw Error('Ungültiger Revisionsbezug.');
 if(['tested','confirmed','refuted'].includes(state))required(testRef,'Konkrete Gegenprobe / Belegreferenz',3000);
 return {...eventFields(id,'review',recordedAt),markerId:required(markerId,'Markierung',130),state,rationale:required(rationale,'Begründung / Resultat',5000),testRef:optional(testRef,'Gegenprobe',3000),previous:[...previous].sort()};
}
const signature=e=>{
 if(e.kind==='document')return canonical([e.kind,e.captureId,e.body]); // same capture & exact text is one recorded observation, metadata conflicts rejected separately
 if(e.kind==='marker')return canonical([e.kind,e.documentId,e.start,e.quote,e.category,e.claim]);
 if(e.kind==='link')return canonical([e.kind,e.from,e.to,e.relation,e.basis,e.verification]);
 if(e.kind==='review')return canonical([e.kind,e.markerId,e.state,e.rationale,e.testRef,e.previous]);
 return '';
};
const originRelation=e=>e.kind==='link'&&['derived','same_origin'].includes(e.relation)&&e.verification==='reviewed';
/** Validate full graph before saving; order-independent import. */
export function validate(data){
 exactKeys(data,['format','events']);if(data.format!==FORMAT||!Array.isArray(data.events)||data.events.length>5000)throw Error('Ungültiges Evidenzformat oder zu viele Einträge (max. 5000).');
 const byId=new Map(), sigs=new Map();
 for(const e of data.events){
  if(!e||!['document','marker','link','review'].includes(e.kind))throw Error('Unbekannter Ereignistyp.');
  eventFields(e.id,e.kind,e.recordedAt);
  if(byId.has(e.id))throw Error('Doppelte Ereignis-ID '+e.id);
  byId.set(e.id,e);
 }
 for(const e of data.events){
  let checked;
  if(e.kind==='document'){
   exactKeys(e,['id','kind','recordedAt','title','body','observedAt','captureId','actor','modelVersion','method','topic','rootKey','originEvidence','type']);
   checked=createDocument(e,e.id,e.recordedAt);
   if(e.rootKey.trim()&&!e.originEvidence.trim())throw Error('Benannte Herkunft benötigt einen konkreten Beleg.');
  }else if(e.kind==='marker'){
   exactKeys(e,['id','kind','recordedAt','documentId','category','quote','start','claim','alternative','counterprobe']);
   const d=byId.get(e.documentId);if(d?.kind!=='document')throw Error('Originaldokument fehlt.');
   checked=createMarker(e,d,e.id,e.recordedAt);
  }else if(e.kind==='link'){
   exactKeys(e,['id','kind','recordedAt','from','to','relation','basis','verification']);
   checked=createLink(e,e.id,e.recordedAt);
   const from=byId.get(e.from),to=byId.get(e.to);
   if(!from||!to||!['document','marker'].includes(from.kind)||!['document','marker'].includes(to.kind))throw Error('Beziehung ohne gültige Knoten.');
   if(['derived','same_origin'].includes(e.relation)&&(from.kind!=='document'||to.kind!=='document'))throw Error('Herkunftsbeziehungen benötigen zwei Originaldokumente.');
   if(e.relation==='replication'&&(from.kind!=='marker'||to.kind!=='marker'))throw Error('Replikationsbeziehung benötigt zwei Markierungen.');
  }else{
   exactKeys(e,['id','kind','recordedAt','markerId','state','rationale','testRef','previous']);
   checked=createReview(e,e.id,e.recordedAt);
   if(byId.get(e.markerId)?.kind!=='marker')throw Error('Markierung für Revision fehlt.');
   for(const p of e.previous){const v=byId.get(p);if(v?.kind!=='review'||v.markerId!==e.markerId||p===e.id)throw Error('Ungültige Revisionskette.');}
  }
  if(canonical(checked)!==canonical(e))throw Error('Ereignis entspricht nicht dem Schema.');
  const sig=signature(e);if(sigs.has(sig))throw Error('Doppelte Beobachtung oder Beziehung: '+e.id+' / '+sigs.get(sig));
  sigs.set(sig,e.id);
 }
 function acyclic(nodes,edges,msg){const adj=new Map(nodes.map(n=>[n,[]]));for(const [a,b] of edges)adj.get(a)?.push(b);const colors=new Map();const walk=k=>{if(colors.get(k)===1)throw Error(msg);if(colors.get(k)===2)return;colors.set(k,1);for(const n of adj.get(k)||[])walk(n);colors.set(k,2)};for(const k of nodes)walk(k)}
 acyclic(data.events.filter(x=>x.kind==='review').map(x=>x.id),data.events.filter(x=>x.kind==='review').flatMap(x=>x.previous.map(p=>[x.id,p])),'Zyklische Revisionshistorie.');
 acyclic(data.events.filter(x=>x.kind==='document').map(x=>x.id),data.events.filter(x=>originRelation(x)&&x.relation==='derived').map(x=>[x.from,x.to]),'Zyklische dokumentierte Ableitung.');
 return data;
}
export function merge(current,incoming){
 validate(current);validate(incoming);
 const map=new Map(current.events.map(e=>[e.id,e]));
 let duplicates=0;
 for(const e of incoming.events){const prior=map.get(e.id);if(prior){if(canonical(prior)!==canonical(e))throw Error('Gleiche ID mit abweichenden Daten: '+e.id+'. Import nicht durchgeführt.');duplicates++;}else map.set(e.id,e)}
 const data={format:FORMAT,events:[...map.values()]};
 validate(data);
 return {data,added:map.size-current.events.length,duplicates};
}
export function append(data,event){const result={format:FORMAT,events:[...data.events,event]};return validate(result)}
export function heads(data,markerId){const revs=data.events.filter(e=>e.kind==='review'&&e.markerId===markerId);const consumed=new Set(revs.flatMap(e=>e.previous));return revs.filter(e=>!consumed.has(e.id)).sort((a,b)=>a.recordedAt.localeCompare(b.recordedAt)||a.id.localeCompare(b.id))}
export function status(data,markerId){const h=heads(data,markerId);return !h.length?'hypothesis':h.length>1?'conflict':h[0].state}
/** Connected source-origin components are conservative known dependencies, NOT proof of independence. Unknowns isolated by absence of evidence remain unknown. */
export function sourceFamilies(data){
 const docs=data.events.filter(e=>e.kind==='document'), parent=new Map(docs.map(d=>[d.id,d.id])), keys=new Map();
 const root=x=>{let r=x;while(parent.get(r)!==r)r=parent.get(r);let v=x;while(parent.get(v)!==v){const p=parent.get(v);parent.set(v,r);v=p}return r};
 const join=(a,b)=>{a=root(a);b=root(b);if(a!==b)parent.set(a.localeCompare(b)<0?b:a,a.localeCompare(b)<0?a:b)};
 for(const d of docs)if(d.rootKey.trim()&&d.originEvidence.trim()){const key=d.rootKey.trim();if(keys.has(key))join(d.id,keys.get(key));else keys.set(key,d.id)}
 for(const e of data.events)if(originRelation(e))join(e.from,e.to);
 const groups=new Map();
 for(const d of docs){const id=root(d.id);if(!groups.has(id))groups.set(id,{id,members:[],keys:new Set()});const g=groups.get(id);g.members.push(d.id);if(d.rootKey.trim()&&d.originEvidence.trim())g.keys.add(d.rootKey.trim())}
 const result=[...groups.values()].map(g=>({id:g.id,members:g.members.sort(),keys:[...g.keys].sort(),state:g.keys.size===1?'documented':g.keys.size>1?'multiple':'unknown'}));
 return {groups:result,byDocument:Object.fromEntries(result.flatMap(g=>g.members.map(id=>[id,g.id])))};
}
export function overview(data,documentIds=null,markerIds=null){
 const docs=data.events.filter(e=>e.kind==='document'&&(!documentIds||documentIds.has(e.id)));
 const ids=new Set(docs.map(x=>x.id));
 const marks=data.events.filter(e=>e.kind==='marker'&&ids.has(e.documentId)&&(!markerIds||markerIds.has(e.id)));
 const fs=sourceFamilies(data),groups=fs.groups.filter(g=>g.members.some(x=>ids.has(x)));
 const stats={documents:docs.length,markers:marks.length,confirmed:marks.filter(m=>status(data,m.id)==='confirmed').length,refuted:marks.filter(m=>status(data,m.id)==='refuted').length,conflicts:marks.filter(m=>status(data,m.id)==='conflict').length,documentedFamilies:groups.filter(g=>g.state==='documented').length,multipleFamilies:groups.filter(g=>g.state==='multiple').length,unknownGroups:groups.filter(g=>g.state==='unknown').length,unknownDocuments:groups.filter(g=>g.state==='unknown').reduce((n,g)=>n+g.members.filter(id=>ids.has(id)).length,0)};
 return {...stats,groups};
}
export function timeline(data,documentIds=null){const rows=data.events.filter(e=>e.kind==='document'&&(!documentIds||documentIds.has(e.id)));const m=new Map();for(const e of rows){const day=new Date(e.observedAt).toISOString().slice(0,10);m.set(day,(m.get(day)||0)+1)}return [...m].sort((a,b)=>a[0].localeCompare(b[0])).map(([day,count])=>({day,count}))}
export function occurrences(body,quote){if(!quote)return[];const out=[];let i=0;while(i<=body.length){const j=body.indexOf(quote,i);if(j<0)break;out.push(j);i=j+Math.max(1,quote.length)}return out}
