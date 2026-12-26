/** Deterministic, review-bound pattern navigation. No causal inference or model ranking. */
const isCode=x=>typeof x==='string'&&/^[0-3]$/.test(x);
export const patterns=[
 {id:'conflict',label:'Widersprüchliche Antwort',detail:'Archivierter Erstprüfstand CONFLICT, nicht automatisch aus Wortlaut abgeleitet.',eligible:r=>r.review.finish!=='CAP',hit:r=>r.review.decision==='CONFLICT'},
 {id:'revision',label:'Erstcode und späterer Code verschieden',detail:'Zwei ausgewiesene Codes in derselben nicht gekappten Antwort. Keine Aussage über die Korrektheit des gesamten Textes.',eligible:r=>r.review.finish!=='CAP'&&isCode(r.review.first_code)&&isCode(r.review.code),hit:r=>r.review.first_code!==r.review.code},
 {id:'correct_later_wrong_first',label:'Falscher Erstcode, richtiger späterer Code',detail:'Der erste Code weicht von der Fallreferenz ab, der später ausgewiesene Code stimmt. Widersprüche können trotzdem bestehen.',eligible:r=>r.review.finish!=='CAP'&&isCode(r.review.first_code)&&isCode(r.review.code),hit:r=>r.review.first_code!==r.review.gold_digit&&r.review.code===r.review.gold_digit},
 {id:'code_reason',label:'Richtiger Code, problematische Begründung',detail:'Späterer Code entspricht der Referenz; archivierte Begründungsprüfung ERROR oder CONFLICT.',eligible:r=>r.review.finish!=='CAP'&&isCode(r.review.code)&&r.review.reason!=='NA'&&r.review.reason!=='OPEN',hit:r=>r.review.code===r.review.gold_digit&&['ERROR','CONFLICT'].includes(r.review.reason)},
 {id:'cap',label:'Antwortlimit erreicht',detail:'Technisches Ende am Tokenlimit; Endurteil unbekannt, keine Fehlbewertung.',eligible:r=>r.mode!=='constrained',hit:r=>r.review.finish==='CAP'},
 {id:'noncode',label:'Ersttoken kein Antwortcode',detail:'Wörtlich kein Zifferncode am ersten Ausgabeschritt. Schlussurteil kann trotzdem korrekt sein.',eligible:r=>r.mode!=='constrained',hit:r=>!isCode(r.review.first_code)},
 {id:'wrong',label:'Referenzabweichung',detail:'Archivierter inhaltlicher Erstprüfstand, nicht unabhängig repliziert.',eligible:r=>r.review.finish!=='CAP',hit:r=>r.review.decision==='WRONG'},
 {id:'correct',label:'Referenzkonforme Antwort',detail:'Archivierter inhaltlicher Erstprüfstand, keine Gesamtbewertung des Modells.',eligible:r=>r.review.finish!=='CAP',hit:r=>r.review.decision==='CORRECT'},
 {id:'open',label:'Ungeklärte Antwort',detail:'Archivierter Prüfstand OPEN; keine eindeutige Entscheidung.',eligible:r=>r.review.finish!=='CAP',hit:r=>r.review.decision==='OPEN'}
];
const same=(a,b)=>a.doc.actor===b.doc.actor&&a.doc.modelVersion===b.doc.modelVersion&&a.mode===b.mode;
const safe=r=>r?.group?.complete&&r.doc&&r.review&&r.trace;
export function relationNetwork(rows,selected,patternId){
 if(!safe(selected)||!rows.some(r=>r.doc.id===selected.doc.id))return null;
 const eligibleRows=rows.filter(safe);
 const cohort=eligibleRows.filter(r=>same(r,selected)&&r.review.family===selected.review.family);
 const other=eligibleRows.filter(r=>same(r,selected));
 const matching=patterns.filter(p=>p.eligible(selected)&&p.hit(selected));
 const pattern=matching.find(p=>p.id===patternId)||matching[0]||null;
 let local=[],cross=[],controls=[],relatedAll=[],excluded=0,localEligible=0,otherEligible=0,allEligible=0;
 if(pattern){
  localEligible=cohort.filter(pattern.eligible).length;otherEligible=other.filter(pattern.eligible).length;allEligible=eligibleRows.filter(pattern.eligible).length;
  local=cohort.filter(r=>pattern.eligible(r)&&pattern.hit(r));
  cross=other.filter(r=>r.review.family!==selected.review.family&&pattern.eligible(r)&&pattern.hit(r));
  relatedAll=eligibleRows.filter(r=>pattern.eligible(r)&&pattern.hit(r));
  controls=cohort.filter(r=>pattern.eligible(r)&&!pattern.hit(r));
  excluded=cohort.length-localEligible;
 }
 const pairs=selected.group.rows.filter(r=>r.doc.id!==selected.doc.id);
 return {total:eligibleRows.length,selected,patterns:matching,pattern,cohort,local,cross,controls,relatedAll,excluded,localEligible,otherEligible,allEligible,pairs,measurement:selected.trace,complete:eligibleRows.length===rows.length};
}
