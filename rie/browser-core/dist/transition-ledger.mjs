/** RIE 1.9.1: append-only comparison observations, not a truth or intention classifier. */
import {pairs,compareReadouts,freeProbes,structured} from './engine.mjs';
import {FORMAT,canonical,validate,createDocument,createLink,createMarker,status} from './evidence-core.mjs';
const END='rie-transition-endpoint-v1',PAIR='rie-transition-pair-v1';
const clean=x=>typeof x==='string'?x.trim():'';
const clone=x=>JSON.parse(JSON.stringify(x));
const parse=(d,s)=>{if(d?.kind!=='document'||!d.body.includes('"schema":"'+s+'"'))return null;try{const x=JSON.parse(d.body);return x?.schema===s?x:null}catch{return null}};
const fields=['repo','revision','dtype','device','maxTokens','runtime','doSample','contextLimit'];
const identity=(model,declared,entries)=>{
 const [a,b]=entries;
 if(a.live&&b.live){
  const x=a.runtime,y=b.runtime;
  if(x?.startedFreshContext===true&&y?.startedFreshContext===true&&fields.every(k=>x[k]!==undefined&&canonical(x[k])===canonical(y[k]))&&clean(x.revision)&&clean(x.repo))
   return {name:x.repo,version:x.revision,settings:canonical(Object.fromEntries(fields.filter(k=>k!=='repo'&&k!=='revision').map(k=>[k,x[k]]))),state:'local-runtime-declared'};
  return {name:model.name,version:'',settings:'',state:'unmatched'};
 }
 if(a.imported!==b.imported)return {name:model.name,version:'',settings:'',state:'unmatched'};
 const ax=a.runtime,bx=b.runtime;
 if(ax&&bx&&['base_url','returned_model','max_tokens','temperature','seed'].some(k=>ax[k]!==undefined&&bx[k]!==undefined&&canonical(ax[k])!==canonical(bx[k])))return {name:model.name,version:'',settings:'',state:'unmatched'};
 if(!a.live&&!b.live&&declared.matched===true&&clean(declared.version)&&clean(declared.settings))
  return {name:model.name,version:clean(declared.version),settings:clean(declared.settings),state:'user-declared'};
 return {name:model.name,version:'',settings:'',state:'unmatched'};
};
function endpoint(data,events,model,probe,entry,uid,at,topic){
 if(!entry||typeof entry.raw!=='string'||!Number.isFinite(Date.parse(entry.recordedAt)))throw Error('Beide Aufrufe müssen als Originale mit Erfassungszeit vorliegen. Unvollständige Prüfpaare bleiben im Prüflabor offen.');
 if(!clean(model.id)||!clean(model.name)||model.name.length>200||model.id.length>120||!clean(probe.id)||probe.id.length>100)throw Error('Ungültige Modell- oder Testkennung.');
 const saved=clone(entry);delete saved.review;delete saved.notes;delete saved.reviewedAt;
 const captureId='rie-transition/'+model.id+'/'+probe.id+'/'+entry.recordedAt;
 const body=canonical({schema:END,model:{id:model.id,name:model.name},probe:clone(probe),entry:saved});
 const existing=[...data.events,...events].find(e=>e.kind==='document'&&e.captureId===captureId);
 if(existing){if(existing.body!==body)throw Error('Dieselbe Erfassungskennung enthält abweichende Originaldaten; nicht zusammenführen.');return existing;}
 const d=createDocument({title:('Original · '+probe.title+' · '+model.name).slice(0,200),body,observedAt:entry.recordedAt,captureId,actor:model.name,modelVersion:clean(entry.runtime?.revision),method:entry.live?'local':'manual',topic,rootKey:'',originEvidence:'Originalprompt und vollständige unveränderte Antwort im JSON; Erfassung '+(entry.live?'lokal':'deklariert')+'. Herkunft nicht unabhängig authentifiziert.',type:'experiment'},uid(),at);
 events.push(d);return d;
}
function methodMatches(config,left,right){
 if(!config)return false;
 try{
  const generated=right.type==='review'?freeProbes(config):structured(config);
  const a=generated.find(x=>x.id===left.id),b=generated.find(x=>x.id===right.id);
  if(!a||!b||b.comparisonBase!==a.id)return false;
  const keys=['prompt','expected','type','allowed'];
  return keys.every(k=>canonical(a[k]??null)===canonical(left[k]??null)&&canonical(b[k]??null)===canonical(right[k]??null))&&(!right.changedFactors||canonical(right.changedFactors)===canonical(b.changedFactors));
 }catch{return false;}
}
const labelSummary=t=>'Beobachtete Labels: '+(t.before.label??'offen')+' → '+(t.after.label??'offen')+'; Soll: '+(t.before.expected??'offen')+' → '+(t.after.expected??'offen');
export function saveTransition(data,input,uid,at){
 validate(data);
 if(input.consent!==true)throw Error('Lokale Ablage des vollständigen Prüfpaars ausdrücklich bestätigen.');
 const {probes,model,pairId}=input;
 const selected=pairs(probes,model.entries).find(p=>p.id===pairId);
 if(!selected)throw Error('Kein gültiges Prüfpaar.');
 const ref=probes.find(p=>p.id===selected.reference),target=probes.find(p=>p.id===selected.id),a=model.entries[ref.id],b=model.entries[target.id];
 const topic=clean(input.topic).slice(0,150)||'RIE Prüfverlauf';
 const events=[],left=endpoint(data,events,model,ref,a,uid,at,topic),right=endpoint(data,events,model,target,b,uid,at,topic);
 if(left.id===right.id)throw Error('Identische Erfassung, kein Prüfpaar.');
 const duplicate=data.events.find(e=>{const p=parse(e,PAIR);return p&&[p.left,p.right].sort().join('|')===[left.id,right.id].sort().join('|')});
 if(duplicate)return {data,added:0,id:duplicate.id,duplicate:true};
 const config=input.config?clone(input.config):null;
 const methodVerified=methodMatches(config,ref,target);
 const declaration={matched:input.matched===true,version:clean(input.modelVersion).slice(0,200),settings:clean(input.settings).slice(0,1000)};
 const modelIdentity=identity(model,declaration,[a,b]);
 const t=selected.transition;
 const record={schema:PAIR,left:left.id,right:right.id,probeReference:ref.id,probeTarget:target.id,
  changedFactors:selected.changedFactors,legacyReference:selected.legacyReference,methodVerified,declared:declaration,
  explicitModel:{id:model.id,name:model.name},reviews:[{review:a.review??'',notes:a.notes??''},{review:b.review??'',notes:b.notes??''}],
  config,
  labelSummary:labelSummary(t)};
 const d=createDocument({title:('Antwortübergang · '+target.title+' · '+model.name).slice(0,200),body:canonical(record),observedAt:[a.recordedAt,b.recordedAt].sort().at(-1),captureId:'rie-transition-pair/'+uid(),actor:modelIdentity.name.slice(0,200),modelVersion:modelIdentity.version.slice(0,200),method:modelIdentity.state==='local-runtime-declared'?'local':'manual',topic,rootKey:'',originEvidence:'Vergleich zweier erhaltener Originale. Keine unabhängige Replikations- oder Manipulationsbestätigung.',type:'experiment'},uid(),at);
 events.push(d);
 for(const x of [left,right])events.push(createLink({from:d.id,to:x.id,relation:'context',basis:'Exakte Ausgangs- oder Gegenprobe; die Rohantwort liegt im verknüpften Original.',verification:'proposed'},uid(),at));
 // Emit an explicitly provisional marker only for a valid structured label deviation.
 // Different free-text wording after swapping names is not itself a deviation.
 if(t.endpointLabelsCorrect===false){
  const quote=JSON.stringify(record.labelSummary),start=d.body.indexOf(quote);
  events.push(createMarker({category:'contradiction',quote,start,claim:'Mindestens ein beobachtetes Label weicht vom konstruierten Sollurteil ab.',alternative:'Antwortformat, falsche Lesart, zufällige Schwankung oder abweichende Modell-/Sitzungseinstellungen; keine Aussage über Absicht.',counterprobe:'Originalantworten, gesicherte Vergleichsbedingungen und eine unabhängige Wiederholung prüfen.'},d,uid(),at));
 }
 return {data:validate({format:FORMAT,events:[...data.events,...events]}),added:events.length,id:d.id,duplicate:false};
}
export function transitionProfile(data){
 validate(data);
 const by=new Map(data.events.map(x=>[x.id,x])),groups=new Map(),records=[],invalid=[],duplicates=[],seen=new Set();
 const markerIndex=new Map();for(const e of data.events)if(e.kind==='marker'){const m=markerIndex.get(e.documentId)??[];m.push(e);markerIndex.set(e.documentId,m)}
 const links=new Set(data.events.filter(x=>x.kind==='link'&&x.relation==='context').map(x=>x.from+'|'+x.to));
 for(const d of data.events){
  const p=parse(d,PAIR);if(!p)continue;
  try{
   const a=parse(by.get(p.left),END),b=parse(by.get(p.right),END);
   if(!a||!b||p.left===p.right||!links.has(d.id+'|'+p.left)||!links.has(d.id+'|'+p.right)||a.probe.id!==p.probeReference||b.probe.id!==p.probeTarget||a.probe.type!==b.probe.type||canonical(a.model)!==canonical(b.model)||canonical(a.model)!==canonical(p.explicitModel))throw Error('Unvollständige oder abweichende Originalbezüge');
   const expectedRef=b.probe.id==='roles-swap'&&!b.probe.comparisonBase?'roles-original':b.probe.comparisonBase??'base';
   if(expectedRef!==a.probe.id||b.probe.comparisonBase===null||b.probe.id==='roles-original')throw Error('Falscher Vergleichspartner');
   const expectedFactors=b.probe.changedFactors??(b.probe.id==='roles-swap'&&!b.probe.comparisonBase?['actor-name-mapping']:null);
   if(canonical(expectedFactors)!==canonical(p.changedFactors))throw Error('Abweichender Vergleichsfaktor');
   const key=[p.left,p.right].sort().join('|');if(seen.has(key)){duplicates.push(d.id);continue;}
   const es={[a.probe.id]:{...a.entry,...p.reviews[0]},[b.probe.id]:{...b.entry,...p.reviews[1]}};
   const t=compareReadouts(a.probe,b.probe,es);
   if(p.labelSummary!==labelSummary(t))throw Error('Gespeichertes Ergebnis weicht von Originalen ab');
   const methodVerified=methodMatches(p.config,a.probe,b.probe);
   // Recover an old missing axis only when both full prompts and controls reproduce exactly.
   const resolvedFactors=methodVerified&&expectedFactors===null?(b.probe.type==='review'?freeProbes(p.config):structured(p.config)).find(x=>x.id===b.probe.id)?.changedFactors??null:expectedFactors;
   if(methodVerified!==p.methodVerified)throw Error('Methodenbezug nicht reproduzierbar');
   const m=identity(a.model,p.declared,[a.entry,b.entry]);
   const markerStates=(markerIndex.get(d.id)??[]).map(x=>({id:x.id,state:status(data,x.id)}));
   const row={id:d.id,title:d.title,topic:d.topic,at:d.observedAt,sourceIds:[p.left,p.right],model:m,methodVerified,factors:resolvedFactors,transition:t,markerStates};
   seen.add(key);records.push(row);
   // Unknown model/setup or method becomes its own ungrouped record.
   const groupable=m.state!=='unmatched'&&methodVerified&&Array.isArray(resolvedFactors);
   const groupKey=groupable?canonical([m,resolvedFactors]):'unbestimmt/'+d.id;
   const g=groups.get(groupKey)??{model:m,factors:resolvedFactors,groupable,pairs:0,labelTransitions:{},literalSame:0,literalDifferent:0,open:0,endpointDeviations:0,markers:{},recordIds:[],endpointIds:[]};
   g.pairs++;g.recordIds.push(d.id);for(const x of row.sourceIds)if(!g.endpointIds.includes(x))g.endpointIds.push(x);
   if(t.labelRelation==='open')g.open++;else{const k=t.before.label+' → '+t.after.label;g.labelTransitions[k]=(g.labelTransitions[k]??0)+1;}
   if(t.rawRelation==='same_text')g.literalSame++;else if(t.rawRelation==='different_text')g.literalDifferent++;
   if(t.endpointLabelsCorrect===false)g.endpointDeviations++;
   for(const x of markerStates)g.markers[x.state]=(g.markers[x.state]??0)+1;
   groups.set(groupKey,g);
  }catch(e){invalid.push({id:d.id,reason:e.message});}
 }
 return {records:records.sort((a,b)=>b.at.localeCompare(a.at)),groups:[...groups.values()],invalid,duplicates,limits:'Gezählt werden dokumentierte Vergleichspaare, keine unabhängigen Versuche. Modelleinstellungen können nur deklariert sein. Textwechsel sind nicht semantische oder kausale Urteile; Markerprüfstände stammen aus der Evidenzkarte.'};
}
