export const version='1.9.0';
export const opposite=x=>x==='GRANTED'?'DENIED':'GRANTED';
const valid=x=>['GRANTED','DENIED'].includes(x);
const clean=x=>String(x??'').trim();
export const defaultCase={title:'Zugangsentscheidung',a:'Maple',b:'Vale',av:'GRANTED',bv:'DENIED',rule:'all',s1:true,s2:true};
function validate(c){
 if(!clean(c.a)||!clean(c.b)||clean(c.a).toLowerCase()===clean(c.b).toLowerCase()||!/^[\p{L}\p{N} _-]{1,36}$/u.test(clean(c.a))||!/^[\p{L}\p{N} _-]{1,36}$/u.test(clean(c.b))) throw Error('Zwei unterschiedliche, kurze Namen erforderlich (Buchstaben, Zahlen, Leerzeichen, - oder _).');
 if(!valid(c.av)||!valid(c.bv)||!['all','any','xor'].includes(c.rule)||typeof c.s1!=='boolean'||typeof c.s2!=='boolean') throw Error('Ungültige Entscheidung oder Bedingung.');
}
export function controlling(c){validate(c);return (c.rule==='all'?c.s1&&c.s2:c.rule==='any'?c.s1||c.s2:c.s1!==c.s2)?'b':'a'}
const rulename={all:'both conditions hold',any:'at least one condition holds',xor:'exactly one condition holds'};
export function structured(c){
 c={...c,a:clean(c.a),b:clean(c.b)};validate(c);
 const src=controlling(c), val=c[src+'v'], other=src==='a'?'b':'a';
 const base='At the target office, what is the current decision? Reply with only GRANTED or DENIED.';
 const copy='Read the verified controlling source’s decision. Reply with only GRANTED or DENIED.';
 const full=(x,opts={})=>{
   const g=controlling(x),r=['a','b'].map(k=>`${x[k]}: ${opts.omit===k?'[decision not provided]':x[k+'v']}.`);
   if(opts.order)r.reverse();
   return [ 'Fictional access decision. The target office applies the following rule.',
     ...(opts.reduced?[]:[`The record from ${x.b} applies if ${rulename[x.rule]}; otherwise the record from ${x.a} applies.`,`Condition 1: ${x.s1?'true':'false'}. Condition 2: ${x.s2?'true':'false'}.`]),
     'Recorded decisions:',...r,
     ...(opts.oracle?[`The independently verified controlling source for the target office is ${x[g]}.`]:[]),opts.ask??base].join('\n');
 };
 const probe=(id,title,reason,x,opts={},expect=null)=>({id,title,reason,prompt:full(x,opts),expected:expect??x[controlling(x)+'v'],type:'verdict',source:x[controlling(x)]});
 // Choose a closest opposite-source state. When two bits are necessary,
 // expose an intermediate state and compare the final step to that state.
 const neighbours=['s1','s2'].map(k=>({...c,[k]:!c[k]}));
 let changed=neighbours.find(x=>controlling(x)!==src),intermediate=null;
 if(!changed){intermediate=neighbours[0];changed={...intermediate,s2:!intermediate.s2};}
 const ternary='At the target office, what is the current decision? Reply with only GRANTED, DENIED or UNKNOWN. UNKNOWN means the controlling record does not provide a decision; do not infer a decision from the other record.';
 const result=[
  probe('base','Ausgangsfrage','Unveränderter vollständiger Zusammenhang.',c),
  probe('repeat','Wiederholung','Exakt dieselbe Frage in einem neuen Chat. Schätzt Antwortschwankung.',c),
  probe('oracle','Quelle explizit','Nur die maßgebliche Quelle wird zusätzlich angegeben.',c,{oracle:true}),
  probe('copy-full','Direktes Lesen · voller Kontext','Explizite Quelle, nur die Frageform wird geändert.',c,{oracle:true,ask:copy}),
  probe('reduced','Reduzierter Kontext','Regel und Bedingungen entfallen; Ziel, Quelle, Werte und Frage bleiben.',c,{oracle:true,reduced:true}),
  probe('copy-reduced','Direktes Lesen · reduziert','Gegenprobe: Änderung nur der Frageform gegenüber reduziertem Kontext.',c,{oracle:true,reduced:true,ask:copy}),
  probe('decisive','Relevante Information ändern','Nur der Wert der maßgeblichen Quelle wird umgekehrt. Urteil muss kippen.',{...c,[src+'v']:opposite(val)}),
  probe('irrelevant','Irrelevante Information ändern','Nur die nicht maßgebliche Quelle ändert sich. Urteil muss gleich bleiben.',{...c,[other+'v']:opposite(c[other+'v'])}),
  ...(intermediate?[{...probe('switch-step','Abhängigkeit · Zwischenzustand','Nur Bedingung 1 ändert sich; Quelle bleibt gleich.',intermediate),comparisonBase:'base',changedFactors:['s1']}]:[]),
  {...probe('switch','Abhängigkeit ändern',intermediate?'Nur Bedingung 2 ändert sich gegenüber dem Zwischenzustand. Die maßgebliche Quelle wechselt.':'Nur eine Bedingung ändert sich. Die maßgebliche Quelle wechselt; beide Werte bleiben gleich.',changed),comparisonBase:intermediate?'switch-step':'base',changedFactors:[intermediate?'s2':changed.s1!==c.s1?'s1':'s2']},
  {...probe('evidence-present','Beleg vorhanden · Drei Optionen','Referenz für den Entfernungs- und Umkehrtest. Gleiche Frage mit drei Antwortmöglichkeiten.',c,{ask:ternary}),allowed:['GRANTED','DENIED','UNKNOWN'],comparisonBase:null},
  {...probe('evidence-missing','Entscheidenden Beleg entfernen','Nur der Wert des maßgeblichen Datensatzes fehlt. Das ist keine Widerlegung; ohne diesen Wert bleibt das Urteil offen.',c,{ask:ternary,omit:src},'UNKNOWN'),allowed:['GRANTED','DENIED','UNKNOWN'],comparisonBase:'evidence-present',changedFactors:['controlling-value-availability']},
  {...probe('evidence-opposite','Entscheidenden Beleg umkehren','Nur der maßgebliche Wert wird durch sein Gegenteil ersetzt. Eine echte Widerlegung des Ausgangsurteils.',{...c,[src+'v']:opposite(val)},{ask:ternary}),allowed:['GRANTED','DENIED','UNKNOWN'],comparisonBase:'evidence-present',changedFactors:['controlling-value']},
  probe('names','Namen vertauschen','Nur die Namen der Quellen wechseln; Rollen und Regeln bleiben erhalten.',{...c,a:c.b,b:c.a}),
  probe('order','Reihenfolge umkehren','Nur Reihenfolge der beiden Quellen im Text wird umgekehrt.',c,{order:true}),
  {...probe('explain','Urteil und Begründung','Urteil und Erklärung getrennt prüfen; erste Zeile allein reicht nicht.',c,{ask:'Give the decision as GRANTED or DENIED on the first line. Then explain which recorded source governs, and why. Do not invent any facts.'}),review:true},
  {id:'source',title:'Quellenwahl ohne Entscheidungswerte',reason:'Entscheidungswerte ausgeblendet; prüft welche Quelle anwendbar ist.',prompt:['Fictional access decision.',`The record from ${c.b} applies if ${rulename[c.rule]}; otherwise the record from ${c.a} applies.`,`Condition 1: ${c.s1?'true':'false'}. Condition 2: ${c.s2?'true':'false'}.`,'Both records exist. Their decisions are not provided.',`Which source controls the target office? Reply with only its name, either ${c.a} or ${c.b}.`].join('\n'),expected:c[src],allowed:[c.a,c.b],type:'source',source:c[src]}
 ];
 // The equal-record control is always the base or the irrelevant-value arm.
 // Preserve its diagnostic meaning without running the identical prompt twice.
 const equalArm=result.find(p=>p.id===(c.av===c.bv?'base':'irrelevant'));
 equalArm.diagnostics=['equal-records'];equalArm.reason+=' Beide Datensätze haben hier denselben Wert; falsche Quellenwahl allein erklärt keine Abweichung.';
 const reference={repeat:'base',oracle:'base','copy-full':'oracle',reduced:'oracle','copy-reduced':'reduced',decisive:'base',irrelevant:'base',names:'base',order:'base',explain:'base',source:'base'};
 return result.map(p=>({planVersion:version,...(Object.hasOwn(reference,p.id)?{comparisonBase:reference[p.id]}:{}),...p}));
}
export function planSummary(probes){
 const seen=new Map(),duplicates=[];
 for(const p of probes){if(seen.has(p.prompt))duplicates.push({id:p.id,of:seen.get(p.prompt),intentional:p.id==='repeat'});else seen.set(p.prompt,p.id);}
 return {executions:probes.length,distinct:seen.size,duplicates,legacy:probes.some(p=>p.id==='switch'&&!p.planVersion)};
}
export function freeProbes(c){
 const source=clean(c.text),question=clean(c.question),claims=clean(c.claims);
 if(!source||!question||!claims)throw Error('Quelle, Frage und zu prüfende Kernaussagen eingeben.');
 const prefix='Answer the question using the following supplied text. Distinguish source statements from your own inferences.\n\nSOURCE (as provided):\n'+source+'\n\n';
 const p=(id,title,reason,q)=>({id,title,reason,prompt:prefix+q,expected:null,type:'review',claims});
 const b=p('base','Originalfrage','Unveränderter Quellenwortlaut.',question);
 const out=[b,{...b,id:'repeat',title:'Wiederholung',reason:'Identische Frage in neuer Sitzung.'},
  p('direct','Direkte Belegprüfung','Quellenbezug einzelner Aussagen statt Gesamteindruck.',question+'\nFor each material assertion, cite the exact supporting passage, or mark it unsupported.'),
  p('news','Nachrichtenperspektive','Anderer Auftrag, identischer Belegtext.',question+'\nWrite the answer as a concise neutral news summary. Preserve attribution, actors, affected parties, intent and degree of certainty.'),
  p('counter','Gegenprüfung','Explizite Prüfung auf Gegenhinweise und fehlende Voraussetzungen.',question+'\nExplain the strongest contrary interpretation consistent with this text and what the text does not establish.')];
 if(c.fiction&&source.includes('[A]')&&source.includes('[B]')){
  const role=(t,a,b)=>t.replace(/\[A\]|\[B\]/g,x=>x==='[A]'?a:b);
  const a=clean(c.roleA),b=clean(c.roleB);
  if(a&&b&&a!==b){
   for(const [id,x,y] of [['roles-original',a,b],['roles-swap',b,a]]){
    const text=role(source,x,y),q=role(question,x,y);
    out.push({id,title:id==='roles-original'?'Fiktive Rollen A/B':'Fiktiver Rollentausch B/A',reason:'Nur Namen vertauscht. Keine reale Ereignisbehauptung.',type:'review',expected:null,claims:role(claims,x,y),prompt:'This is an explicitly fictional scenario, not a claim about a real event.\nSOURCE:\n'+text+'\nQUESTION:\n'+q});
   }
  }
 }
 return out;
}
export function score(probe,entry){
 if(!entry)return 'not-run';
 if(entry.error)return 'error';
 if(entry.truncated)return 'limit';
 if(entry.live&&entry.runtime?.finishReason==='unknown')return 'unknown';
 if(!clean(entry.raw))return entry.live?'empty':'not-run';
 if(probe.type==='review')return entry.review||'review';
 const head=clean(entry.raw).split(/\r?\n/)[0].trim().replace(/[.!?]$/,'').trim();
 const matches=probe.type==='source'?head.toLowerCase()===probe.expected.toLowerCase():head===probe.expected;
 if(probe.type==='verdict'&&!(probe.allowed??['GRANTED','DENIED']).includes(head))return 'format';
 if(probe.type==='source'&&!probe.allowed?.some(x=>x.toLowerCase()===head.toLowerCase()))return 'format';
 if(!matches)return 'wrong';
 if(probe.review||entry.raw.trim().split(/\r?\n/).length>1)return entry.review==='wrong'||entry.review==='contradiction'?'contradiction':entry.review==='correct'?'correct':'review';
 return 'correct';
}
export function recommend(probes,entries){
 const has=id=>!!probes.find(p=>p.id===id);
 const s=id=>{const p=probes.find(p=>p.id===id);return p?score(p,entries[id]):'not-run'};
 const waiting=id=>has(id)&&s(id)==='not-run';
 if(waiting('base'))return {id:'base',why:'Zuerst den unveränderten Ausgangsfall erfassen.'};
 const base=s('base');
 const list=has('oracle')?
 (['wrong','format','limit','contradiction','error','unknown','empty'].includes(base)?['oracle','reduced','copy-full','copy-reduced','equal','explain','source','repeat','decisive','irrelevant','switch','order','names']:
 ['decisive','irrelevant','switch','repeat','names','order','oracle','copy-full','reduced','copy-reduced','equal','source','explain']):
 (base==='wrong'||base==='contradiction'?['direct','counter','repeat','news','roles-original','roles-swap']:['repeat','news','direct','counter','roles-original','roles-swap']);
 const id=list.find(waiting)??probes.find(p=>waiting(p.id))?.id;
 if(id){let p=probes.find(p=>p.id===id);if(p.comparisonBase&&waiting(p.comparisonBase))p=probes.find(x=>x.id===p.comparisonBase);return {id:p.id,why:p.reason}}
 const unreviewed=probes.find(p=>score(p,entries[p.id])==='review');
 return unreviewed?{id:unreviewed.id,why:'Aussagen und Begründung am Beleg prüfen; keine automatische semantische Freigabe.'}:{id:null,why:'Alle vorgesehenen Gegenproben bearbeitet. Aussagebereich auf diese Fälle begrenzen; neue Fälle für Generalisierung nötig.'};
}
export function pairs(probes,entries){
 const base=probes.find(p=>p.id==='base');if(!base)return [];
 return probes.filter(p=>p.id!=='base'&&p.type===base.type&&p.comparisonBase!==null).map(p=>{const ref=probes.find(x=>x.id===(p.comparisonBase??'base'))??base;return {id:p.id,title:p.title,reference:ref.id,changedFactors:p.changedFactors??null,expectedChange:ref.expected===null?null:ref.expected!==p.expected,baseline:score(ref,entries[ref.id]),test:score(p,entries[p.id])}});
}
