// Controlled ProofWriter-English only. Conservative exact anchors; not general NLP.
const PROPS='red|rough|kind|furry|white|green|quiet|smart|cold|big|nice|blue|round|young';
const ANIMALS='bald eagle|bear|cat|cow|dog|lion|mouse|rabbit|squirrel|tiger';
const ENT='(?:the (?:'+ANIMALS+')|[A-Z][a-z]+|someone|something|they|it)';
const VERBS=['eat','chase','like','see','visit','need'];
const canon=s=>s.toLowerCase();
const attr=(s,o,sign='+')=>({predicate:'triple',args:[s,'is',o.toLowerCase()],sign});
const rel=(s,v,o,sign='+')=>({predicate:'triple',args:[s,v+'s',o],sign});
const VAR='?x';
function entity(x,ctx,{allowPronoun=false,allowVar=false}={}){
 const n=x.toLowerCase();
 if(n==='someone'||n==='something'){
  if(!allowVar)throw Error('variable outside a rule');
  if(ctx.variable)throw Error('repeated or distinct indefinite subject');
  ctx.variable=n;return VAR;
 }
 if(n==='they'||n==='it'){
  if(!allowPronoun||!ctx.variable||(n==='they'&&ctx.variable!=='someone')||(n==='it'&&ctx.variable!=='something'))throw Error('unresolved pronoun');
  return VAR;
 }
 if(n.startsWith('the ')){
  const obj=n.slice(4);
  // Fixed vocabulary of template corpus entities. Avoid treating arbitrary clauses as names.
  if(!['bear','bald eagle','cat','cow','dog','lion','mouse','rabbit','squirrel','tiger'].includes(obj))throw Error('unknown definite entity');
  return obj;
 }
 if(!['Anne','Bob','Charlie','Dave','Erin','Fiona','Gary','Harry'].includes(x))throw Error('unsupported proper name');
 return canon(x);
}
function clause(raw,ctx,{inherit=null,rule=false}={}){
 const s=raw.trim();
 const prop=new RegExp('^('+ENT+') (is|are) (not )?('+PROPS+')$','i');
 let m=s.match(prop);
 if(m){
  const sub=entity(m[1],ctx,{allowPronoun:rule,allowVar:rule});
  if((m[2].toLowerCase()==='are')!==(m[1].toLowerCase()==='they'))throw Error('number mismatch');
  return attr(sub,m[4],m[3]?'-':'+');
 }
 const relation=new RegExp('^('+ENT+') (does not |do not )?('+VERBS.join('|')+')(s?) (the (?:'+ANIMALS+'))$','i');
 m=s.match(relation);
 if(m){
  const sub=entity(m[1],ctx,{allowPronoun:rule,allowVar:rule});
  const plural=m[1].toLowerCase()==='they';
  if(m[2] ? (m[4]||m[2].toLowerCase()!==(plural?'do not ':'does not ')) : (plural?m[4]:!m[4]))throw Error('verb agreement');
  return rel(sub,m[3].toLowerCase(),entity(m[5],ctx),m[2]?'-':'+');
 }
 m=s.match(new RegExp('^(not )?('+PROPS+')$','i'));
 if(m&&inherit&&inherit.args[1]==='is')return attr(inherit.args[0],m[2],m[1]?'-':'+');
 throw Error('unsupported clause');
}
export function parseSentence(quote){
 if(typeof quote!=='string'||!quote.endsWith('.'))throw Error('period required');
 const s=quote.slice(0,-1).trim();
 if(!s||/[\n\r!?;:"“”()]/.test(s))throw Error('unsupported punctuation');
 const shorthand=s.match(new RegExp('^(?:All )?((?:'+PROPS+')(?:, (?:'+PROPS+'))*) (people|things) are (not )?('+PROPS+')$','i'));
 if(shorthand){
  return {kind:'rule',body:shorthand[1].split(', ').map(p=>attr(VAR,p)),head:attr(VAR,shorthand[4],shorthand[3]?'-':'+')};
 }
 if(/^If /i.test(s)){
  const parts=s.slice(3).split(/ then /i);if(parts.length!==2)throw Error('ambiguous condition');
  const ctx={}; const body=[];
  const premises=parts[0].split(/ and /i);if(premises.length>4)throw Error('too many premises');
  for(const item of premises)body.push(clause(item,ctx,{rule:true,inherit:body.at(-1)}));
  const before=ctx.variable;const head=clause(parts[1],ctx,{rule:true});
  if(head.args[0]===VAR&&!before)throw Error('unbound head variable');
  return {kind:'rule',body,head};
 }
 return {kind:'fact',atom:clause(s,{})};
}
export function extractTheory(text){
 if(typeof text!=='string'||!text.trim())return {source:{id:'theory',text:text??''},facts:[],rules:[],unparsed:[{reason:'empty source',start:0,end:0}],spans:[]};
 const source={id:'theory',text};const facts=[],rules=[],unparsed=[],spans=[];
 // All segments, including a non-period-terminated tail, must be accounted for.
 const re=/[^.]+(?:\.|$)|\./g;let m;
 while((m=re.exec(text))){
  const lead=m[0].length-m[0].trimStart().length;
  const quote=m[0].trim();if(!quote)continue;
  const start=m.index+lead,end=start+quote.length;
  const anchor={sourceId:source.id,start,end,quote};
  try{
   const item=parseSentence(quote);const id='s'+(spans.length+1);spans.push({id,anchor,...item});
   if(item.kind==='fact')facts.push({id,anchor,atom:item.atom});
   else rules.push({id,anchor,body:item.body,head:item.head});
  }catch(e){unparsed.push({start,end,reason:e.message});spans.push({anchor,kind:'unparsed'});}
 }
 return {source,facts,rules,unparsed,spans};
}
export function extractQuery(text){
 const x=parseSentence(text.trim());if(x.kind!=='fact')throw Error('query not ground');
 return x.atom;
}
