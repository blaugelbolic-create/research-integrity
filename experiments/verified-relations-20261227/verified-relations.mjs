// RIE reviewed relation graph. No language-model extraction, no truth verdict.
// Positive/explicit-negative ground atoms and safe conjunctive Horn rules.
// Exact source anchors, minimal evidence sets, contradiction without explosion.
const sig=a=>JSON.stringify([a.predicate,a.sign,a.args]);
const opp=a=>({...a,sign:a.sign==="+"?"-":"+"});
const subset=(a,b)=>a.every(x=>b.includes(x));
const unique=a=>[...new Set(a)].sort();
const varTerm=x=>typeof x==="string"&&x.startsWith("?");
function atom(a,{variables=false,arity}={}){
 if(!a||typeof a.predicate!=="string"||!a.predicate||!/^[a-zA-Z_][a-zA-Z_0-9:-]*$/.test(a.predicate)||!["+","-"].includes(a.sign)||!Array.isArray(a.args)||!a.args.length||a.args.length>5||a.args.some(x=>typeof x!=="string"||!x.trim()||(!variables&&varTerm(x))))throw Error("Invalid atom");
 if(arity.has(a.predicate)&&arity.get(a.predicate)!==a.args.length)throw Error("Inconsistent predicate arity");
 arity.set(a.predicate,a.args.length);
 return {predicate:a.predicate,sign:a.sign,args:[...a.args]};
}
function cutSets(sets,limit=12){
 const universe=unique(sets.flat());
 if(sets.some(s=>!s.length))return {state:"not-withdrawable-by-this-kind",cuts:[]};
 if(universe.length>limit)return {state:"too-many-dependencies",cuts:[]};
 const out=[];
 for(let mask=1;mask<(1<<universe.length);mask++){
  const xs=universe.filter((_,i)=>mask&(1<<i));
  if(sets.every(s=>xs.some(x=>s.includes(x)))&&!out.some(y=>subset(y,xs)))out.push(xs);
 }
 return {state:"computed",cuts:out};
}
function anchorCheck(e,sources){
 if(e.assumption===true){
  if(typeof e.reason!=="string"||!e.reason.trim()||e.anchor!=null)throw Error("Assumptions require an explicit reason and no source anchor");
  return null;
 }
 const a=e.anchor,s=a&&sources.get(a.sourceId);
 if(!s||!Number.isInteger(a.start)||!Number.isInteger(a.end)||a.start<0||a.end<=a.start||a.end>s.text.length||typeof a.quote!=="string"||!a.quote.trim()||a.quote!==s.text.slice(a.start,a.end))throw Error("Missing or fabricated source span: "+e.id);
 return {...a};
}
function unify(pattern,ground,binding){
 if(pattern.predicate!==ground.predicate||pattern.sign!==ground.sign||pattern.args.length!==ground.args.length)return null;
 const out=new Map(binding);
 for(let i=0;i<pattern.args.length;i++){const p=pattern.args[i],g=ground.args[i];if(varTerm(p)){if(out.has(p)&&out.get(p)!==g)return null;out.set(p,g)}else if(p!==g)return null;}
 return out;
}
function instantiate(pattern,b){return {...pattern,args:pattern.args.map(x=>varTerm(x)?b.get(x):x)}}
export function verifiedRelations({sources,facts,rules,query,limits={}}){
 const cap={operations:limits.operations??250000,atoms:limits.atoms??256,proofs:limits.proofs??64,rounds:limits.rounds??64};
 if(!Array.isArray(sources)||!Array.isArray(facts)||!Array.isArray(rules)||sources.length>32||facts.length>64||rules.length>24||Object.values(cap).some(x=>!Number.isInteger(x)||x<1))throw Error("Input or limits invalid");
 const sourceMap=new Map(sources.map(s=>[s.id,s]));if(sourceMap.size!==sources.length||sources.some(s=>typeof s.id!=="string"||!s.id||typeof s.text!=="string"))throw Error("Invalid source records");
 const items=new Map(),arity=new Map();
 function evidence(e){if(typeof e.id!=="string"||!e.id||items.has(e.id))throw Error("Invalid/duplicate evidence ID");let origins=null;if(e.origins!=null){if(!Array.isArray(e.origins)||!e.origins.length||e.origins.some(x=>typeof x!=="string"||!x.trim()))throw Error("Invalid reviewed origins");origins=unique(e.origins)}const a=anchorCheck(e,sourceMap);items.set(e.id,{id:e.id,anchor:a,assumption:e.assumption===true,reason:e.reason??null,origins});}
 const fs=facts.map(e=>{evidence(e);return {id:e.id,atom:atom(e.atom,{arity})}});
 const rs=rules.map(e=>{evidence(e);if(!Array.isArray(e.body)||!e.body.length||e.body.length>4)throw Error("Unsafe or empty rule");
  const body=e.body.map(a=>atom(a,{variables:true,arity})),head=atom(e.head,{variables:true,arity});
  const bound=new Set(body.flatMap(a=>a.args.filter(varTerm)));
  if(head.args.some(t=>varTerm(t)&&!bound.has(t)))throw Error("Unbound head variable");
  return {id:e.id,body,head};
 });
 const target=atom(query,{arity}),db=new Map();
 let incomplete=null,ops=0,rounds=0,changed=false;
 function add(a,proof){
  const k=sig(a);if(!db.has(k)){
   if(db.size>=cap.atoms){incomplete="atom limit";return;}
   db.set(k,{atom:a,proofs:[]});}
  const entry=db.get(k),ps=entry.proofs;if(ps.some(p=>subset(p.ids,proof.ids)))return;
  const kept=ps.filter(p=>!subset(proof.ids,p.ids));if(kept.length>=cap.proofs){incomplete="proof limit";return;}
  kept.push(proof);entry.proofs=kept;changed=true;
 }
 for(const f of fs)add(f.atom,{ids:[f.id],tree:{fact:f.id,atom:f.atom}});
 do{
  changed=false;if(++rounds>cap.rounds){incomplete="round limit";break;}
  // Snapshot per round: use only ground atoms and already witnessed paths.
  const snapshot=[...db.values()].map(e=>({atom:e.atom,proofs:[...e.proofs]}));
  for(const r of rs){
   if(incomplete)break;
   function step(j,b,children,ids){
    if(incomplete)return;
    if(j===r.body.length){const a=instantiate(r.head,b);add(a,{ids:unique([...ids,r.id]),tree:{rule:r.id,atom:a,premises:children}});return;}
    const p=r.body[j];
    for(const entry of snapshot){
     if(++ops>cap.operations){incomplete="operation limit";return}
     const next=unify(p,entry.atom,b);if(!next)continue;
     for(const pr of entry.proofs){if(++ops>cap.operations){incomplete="operation limit";return}
      step(j+1,next,[...children,pr.tree],unique([...ids,...pr.ids]));if(incomplete)return;}
    }
   }
   step(0,new Map(),[],[]);
  }
 }while(changed&&!incomplete);
 const p=db.get(sig(target))?.proofs??[],n=db.get(sig(opp(target)))?.proofs??[];
 function detail(ps){
  const sourceSets=ps.map(pr=>unique(pr.ids.map(id=>items.get(id).anchor?.sourceId).filter(Boolean)));
  const originsKnown=ps.every(pr=>pr.ids.every(id=>items.get(id).origins!==null));
  const evidenceSets=ps.map(pr=>pr.ids);
  return {proofs:ps.map(pr=>({...pr,inputs:pr.ids.map(id=>items.get(id))})),
   sourceSets,sourceWithdrawals:ps.length&&!incomplete?cutSets(sourceSets):null,
   evidenceWithdrawals:ps.length&&!incomplete?cutSets(evidenceSets):null,
   originsKnown:!!ps.length&&originsKnown,
   originWithdrawals:ps.length&&originsKnown&&!incomplete?cutSets(ps.map(pr=>unique(pr.ids.flatMap(id=>items.get(id).origins)))):null};
 }
 const status=incomplete?"INCOMPLETE":p.length&&n.length?"CONFLICT":p.length?"SUPPORTED_BY_REVIEWED_RELATIONS":n.length?"EXPLICIT_OPPOSITE_SUPPORTED":"OPEN";
 return {status,reason:incomplete,target,proof:detail(p),opposite:detail(n),derivedAtoms:db.size,operations:ops,rounds,notice:"Exact given reviewed atoms, rules, scopes and source spans; semantic extraction and real-world truth require independent validation. No inference from mere absence."};
}
