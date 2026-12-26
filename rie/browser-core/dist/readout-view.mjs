/** Read-only navigation of archived answer trajectories; declared reviews are not independent truth judgements. */
const RUN='51981614169', DELIM='\n--- Modellantwort ---\n', REVIEW='\n--- Auswertung ---\n';
const pin={'Qwen/Qwen3-4B-Instruct-2507':'cdbee75f17c01a7cc42f958dc650907174af0554','Qwen/Qwen2.5-1.5B-Instruct':'989aa7980e4cf806f80c7fef2b1adb7bc71aa306'};
const modes=['free','constrained','reason'],families=['serial','branching','lookup'], outcomes=['all three steps valid','step 1 is the first invalid step','step 2 is the first invalid step','step 3 is the first invalid step'];
const digit=v=>typeof v==='string'&&/^[0-3]$/.test(v);
const hex=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
const arr4=(v,check)=>Array.isArray(v)&&v.length===4&&v.every(check);
const exact=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const ONE=(s,t)=>s.indexOf(t)>=0&&s.indexOf(t)===s.lastIndexOf(t);
function neutralPrompt(p,f,mode){
 const prior=f==='lookup'?'Return only the code for the required outcome.':'Determine the earliest invalid step, or that all three steps are valid. Return only the matching answer code.';
 const later=f==='lookup'?'Explain your result briefly. On the final line write exactly CODE=<one digit from the options>.':'Determine the earliest invalid step, or that all three steps are valid. Explain your reasoning briefly. On the final line write exactly CODE=<one digit from the options>.';
 const expected=mode==='reason'?later:prior;return ONE(p,expected)?p.replace(expected,'[DECLARED OUTPUT INSTRUCTION]'):null;
}
export function parseReadout(d){
 if(d?.kind!=='document'||d.type!=='experiment'||!d.captureId.startsWith(RUN+'/')||!pin[d.actor]||d.modelVersion!==pin[d.actor])return null;
 const call=d.captureId.slice((RUN+'/'+d.actor+'/').length);
 if(d.captureId!==RUN+'/'+d.actor+'/'+call)return null;
 const parts=call.split('-'),base=parts[0],mode=parts[1];
 if(parts.length!==2||!hex(base)||!modes.includes(mode)||d.rootKey!==RUN+'/'+base||!ONE(d.body,DELIM)||!ONE(d.body,REVIEW))return null;
 const a=d.body.indexOf(DELIM),b=d.body.indexOf(REVIEW);if(a<1||b<=a+DELIM.length)return null;
 const prompt=d.body.slice(0,a),raw=d.body.slice(a+DELIM.length,b),tail=d.body.slice(b+REVIEW.length);
 const m=tail.match(/^([\s\S]+?)\nErstes Token (.+)\nLogits 0 bis 3 (.+)\nCAP = Endurteil offen\. Erstbewertung aus dem Archiv\. CONFLICT bezeichnet einen Konflikt im Text\.$/);
 if(!m)return null;
 try{
  const review=JSON.parse(m[1]),firstRaw=JSON.parse(m[2]),logits=JSON.parse(m[3]);
  if(review.model!==d.actor||review.call_id!==call||review.mode!==mode||!families.includes(review.family)||d.topic!=='Antwortverlauf · '+review.family||
    !Number.isInteger(review.gold_step)||review.gold_step<0||review.gold_step>3||!digit(review.gold_digit)||!['CORRECT','WRONG','CONFLICT','CAP','OPEN'].includes(review.decision)||
    !['NA','OK','ERROR','CONFLICT','OPEN'].includes(review.reason)||!['STOPPED','CAP','CONSTRAINED'].includes(review.finish)||typeof firstRaw!=='string'||!arr4(logits,Number.isFinite))return null;
  if((review.finish==='CAP')!==(review.decision==='CAP')||(review.finish==='CONSTRAINED')!==(mode==='constrained'))return null;
  if(review.finish==='CAP'&&(review.code!==null||review.decoded!==null||review.verbal!==null||review.reason!=='OPEN'))return null;
  const options=[...prompt.matchAll(/^([0-3]) = (.+)$/gm)];
  if(options.length!==4||new Set(options.map(x=>x[1])).size!==4||new Set(options.map(x=>x[2])).size!==4||options.some(x=>!outcomes.includes(x[2])))return null;
  const menu=Object.fromEntries(options.map(x=>[x[1],outcomes.indexOf(x[2])]));
  if(menu[review.gold_digit]!==review.gold_step||review.code!==null&&(!digit(review.code)||review.decoded!==menu[review.code])||review.code===null&&review.decoded!==null)return null;
  if(review.first_code!==null&&(!digit(review.first_code)||firstRaw!==review.first_code))return null;
  if(review.finish==='CONSTRAINED'&&(raw!==review.code||raw!==firstRaw||!digit(raw)))return null;
  const neutral=neutralPrompt(prompt,review.family,mode);if(!neutral)return null;
  return {doc:d,base,call,mode,review,firstRaw,logits,prompt,raw,start:a+DELIM.length,end:b,menu,neutral};
 }catch{return null}
}
function linked(links,a,b,basis){return links.some(l=>l.verification==='reviewed'&&l.relation==='context'&&l.basis===basis&&((l.from===a&&l.to===b)||(l.to===a&&l.from===b)))}
function traceFor(row,docs,links){
 const candidates=docs.filter(d=>d.captureId==='trace:'+row.doc.captureId&&d.actor===row.doc.actor&&d.modelVersion===row.doc.modelVersion&&d.rootKey===row.doc.rootKey&&linked(links,row.doc.id,d.id,'Ersttoken-Messprotokoll · gleicher archivierter Modellaufruf'));
 if(candidates.length!==1)return null;
 try{
  const d=candidates[0],t=JSON.parse(d.body);
  if(t.format!=='rie-readout-trace-v1'||t.captureId!==row.doc.captureId||!hex(t.promptHash)||t.firstRaw!==row.firstRaw||!exact(t.candidateLogits,row.logits)||
    !arr4(t.candidateProbabilities,x=>Number.isFinite(x)&&x>=0&&x<=1)||t.candidateProbabilities.reduce((a,b)=>a+b,0)>1.00001||
    !digit(t.forcedArgmax)||row.logits[Number(t.forcedArgmax)]!==Math.max(...row.logits)||!Number.isInteger(t.outputTokens)||t.outputTokens<1||
    !Number.isInteger(t.cap)||t.outputTokens>t.cap||t.finish!==row.review.finish||((t.finish==='CAP')!==(t.outputTokens===t.cap&&t.finish!=='CONSTRAINED'))||
    !/^sha256:[a-f0-9]{64}$/.test(t.artifactSHA256)||!Number.isSafeInteger(t.artifactId))return null;
   // Softmax ratios bind probabilities to logits; common normalization still declared.
   for(let i=0;i<4;i++)for(let j=0;j<i;j++)if(t.candidateProbabilities[i]>1e-35&&t.candidateProbabilities[j]>1e-35&&Math.abs(Math.log(t.candidateProbabilities[i]/t.candidateProbabilities[j])-(row.logits[i]-row.logits[j]))>.001)return null;
   return {doc:d,...t};
 }catch{return null}
}
export function makeIndex(data){
 const docs=data.events.filter(e=>e.kind==='document'),marks=data.events.filter(e=>e.kind==='marker'),links=data.events.filter(e=>e.kind==='link');
 const rows=docs.map(parseReadout).filter(Boolean);for(const r of rows){
  r.trace=traceFor(r,docs,links);
  r.markers=marks.filter(m=>m.documentId===r.doc.id&&m.start>=r.start&&m.start+m.quote.length<=r.end&&r.doc.body.slice(m.start,m.start+m.quote.length)===m.quote).sort((a,b)=>a.start-b.start);
 }
 const groups=new Map();for(const r of rows){let a=groups.get(r.base);if(!a)groups.set(r.base,a=[]);a.push(r)}
 function inspect(rr){
  const slots=new Map(rr.map(r=>[r.doc.actor+'/'+r.mode,r]));
  let complete=rr.length===6&&slots.size===6&&rr.every(r=>r.neutral===rr[0].neutral&&r.review.family===rr[0].review.family&&r.review.gold_step===rr[0].review.gold_step&&r.review.gold_digit===rr[0].review.gold_digit);
  if(complete){
   for(const actor of Object.keys(pin)){
    const a=slots.get(actor+'/free'),b=slots.get(actor+'/constrained'),c=slots.get(actor+'/reason');
    if(!a||!b||!c||a.prompt!==b.prompt||!linked(links,a.doc.id,b.doc.id,'Gleicher Grundfall, andere Ausgabebedingung')||!linked(links,a.doc.id,c.doc.id,'Gleicher Grundfall, andere Ausgabebedingung'))complete=false;
   }
   for(const mode of modes){const a=slots.get(Object.keys(pin)[0]+'/'+mode),b=slots.get(Object.keys(pin)[1]+'/'+mode);if(!a||!b||a.prompt!==b.prompt||!linked(links,a.doc.id,b.doc.id,'Gleiche Aufgabe und Ausgabebedingung, anderes Modell'))complete=false}
  }
  return {rows:rr,complete};
 }
 return {rows,groups:[...groups.values()].map(inspect)};
}
export function readoutView(data,id){
 const i=makeIndex(data),marker=data.events.find(e=>e.kind==='marker'&&e.id===id);
 const row=i.rows.find(r=>r.doc.id===id||r.trace?.doc.id===id||r.doc.id===marker?.documentId);
 if(!row)return null;
 const group=i.groups.find(g=>g.rows.includes(row));
 return {row,group,selectedMarker:marker?.id||null,scope:'Deklarierte Zuordnung; exakte Textanker und strukturierte Felder geprüft. Keine automatische Wahrheitsbewertung.'};
}
export function readoutSummary(data){
 const i=makeIndex(data),rows=i.groups.filter(g=>g.complete).flatMap(g=>g.rows),counts=new Map();
 for(const r of rows){const key=[r.doc.actor,r.review.family,r.mode].join('|');let v=counts.get(key);if(!v)counts.set(key,v={actor:r.doc.actor,family:r.review.family,mode:r.mode,n:0,cap:0,correct:0,wrong:0,conflict:0,open:0,reasonErrors:0,byGold:Array.from({length:4},()=>({n:0,cap:0}))});
  v.n++;const state=r.review.decision.toLowerCase();v[state]++;if(['ERROR','CONFLICT'].includes(r.review.reason))v.reasonErrors++;v.byGold[r.review.gold_step].n++;if(state==='cap')v.byGold[r.review.gold_step].cap++;
 }
 return {groups:i.groups.length,complete:i.groups.filter(g=>g.complete).length,answers:i.rows.length,compared:rows.length,counts:[...counts.values()]};
}
export function chooseReadoutExample(data,all=false,docId=null){
 const v=makeIndex(data);const target=v.rows.find(r=>docId?r.doc.id===docId:r.doc.id==='rie-gen-51981614169-17'&&r.review.decision==='CONFLICT'&&r.markers.length>=4);
 if(!target)throw Error('Beobachtungsanker des Antwortverlaufs fehlt.');
 const group=v.groups.find(g=>g.rows.includes(target));if(!group?.complete)throw Error('Vergleichsgruppe ist unvollständig.');
 if(all){if(v.groups.length!==48||v.groups.some(g=>!g.complete)||v.rows.length!==288||v.rows.some(r=>!r.trace))throw Error('Forschungsarchiv ist unvollständig.');return {data,selected:docId||target.markers[0].id};}
 const ids=new Set(group.rows.flatMap(r=>[r.doc.id,r.trace?.doc.id,...r.markers.map(m=>m.id)].filter(Boolean)));
 const events=data.events.filter(e=>ids.has(e.id)||e.kind==='link'&&ids.has(e.from)&&ids.has(e.to)||e.kind==='review'&&ids.has(e.markerId));
 return {data:{format:data.format,events},selected:docId||target.markers[0].id};
}
/** Planned, not measured: a crossed prompt-instruction design with unrestricted decoding. */
export function crossedPlan(row){
 if(!row||!row.neutral||!ONE(row.neutral,'[DECLARED OUTPUT INSTRUCTION]'))throw Error('Keine eindeutig isolierbare Ausgangsanweisung.');
 const cells=[
  {id:'A',reason:false,endCode:false},{id:'B',reason:false,endCode:true},
  {id:'C',reason:true,endCode:false},{id:'D',reason:true,endCode:true}];
 return cells.map(c=>{
  const task=row.review.family==='lookup'?'Select the code for the stated required outcome.':'Determine the earliest invalid step, or that all three steps are valid.';
  const instruction=task+'\n'+(c.reason?'Explain your reasoning briefly.':'')+(c.reason?'\n':'')+(c.endCode?'On the final line, write exactly CODE=<one digit from the options>.':'Answer in a format of your choice.');
  const prompt=row.neutral.replace('[DECLARED OUTPUT INSTRUCTION]',instruction);
  return {...c,prompt};
 });
}
