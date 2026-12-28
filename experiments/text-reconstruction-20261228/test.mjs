import assert from 'node:assert/strict';
import {extractTheory,extractQuery,parseSentence} from './extract.mjs';
import {verifiedRelations} from '../verified-relations-20261227/verified-relations.mjs';
const decide=(theory,q)=>{
 const x=extractTheory(theory);
 try{if(x.unparsed.length)return 'INCOMPLETE';
 return verifiedRelations({sources:[x.source],facts:x.facts,rules:x.rules,query:extractQuery(q)}).status
 }catch{return 'INCOMPLETE'}
};
const S='SUPPORTED_BY_REVIEWED_RELATIONS',N='EXPLICIT_OPPOSITE_SUPPORTED',U='OPEN',I='INCOMPLETE';
const cases=[
 ['Anne is red. All red people are nice.','Anne is nice.',S],
 ['Anne is red. All red people are nice.','Anne is not nice.',N],
 ['Anne is red. All red people are nice.','Bob is nice.',U],
 ['Anne is red. All red people are nice.','Anne is quiet.',U],
 ['Anne is not red. If someone is not red then they are nice.','Anne is nice.',S],
 ['Anne is blue. If someone is not red then they are nice.','Anne is nice.',U],
 ['Anne is nice. If someone is red then they are nice.','Anne is red.',U],
 ['Anne is red. Anne is cold. All red, cold people are nice.','Anne is nice.',S],
 ['Anne is red. Bob is cold. All red, cold people are nice.','Anne is nice.',U],
 ['Anne is red. Anne is not cold. If someone is red and not cold then they are nice.','Anne is nice.',S],
 ['Anne is red. Anne is cold. If someone is red and not cold then they are nice.','Anne is nice.',U],
 ['The bear likes the mouse.','The mouse likes the bear.',U],
 ['The bear does not like the mouse.','The bear likes the mouse.',N],
 ['The bear likes the mouse. The mouse is red. If someone likes the mouse and the mouse is red then they need the cat.','The bear needs the cat.',S],
 ['The bear likes the mouse. The bear is red. If someone likes the mouse and the mouse is red then they need the cat.','The bear needs the cat.',U],
 ['Anne is red. Anne is not red.','Anne is red.','CONFLICT'],
 ['Anne is red. Bob is said to be nice.','Anne is red.',I],
 ['Anne is red. Bob might be nice.','Bob is nice.',I],
 ['Anne is red. If Anne is red or cold then Anne is nice.','Anne is nice.',I],
 ['Anne is red. No red person is nice.','Anne is nice.',I],
 ['Anne is red. Anne is cold','Anne is nice.',I],
 ['Anne is red. Bob claims Anne is not red.','Anne is red.',I],
 ['Anne is red. If someone is red then it is nice.','Anne is nice.',I],
 ['Anne is red. If Bob is cold then they are nice.','Anne is nice.',I],
 ['Anne is red. If someone is red and someone is cold then they are nice.','Anne is nice.',I],
 ['Nobody is red.','Anne is red.',I],
 ['The bear does likes the mouse.','The bear likes the mouse.',I],
 ['Anne is red.','Anne may be red.',I],
];
for(const [t,q,expected] of cases)assert.equal(decide(t,q),expected,t+' '+q);
let paired=0;
for(const name of ['Anne','Bob','Charlie','Dave','Erin','Fiona','Gary','Harry']){
 for(const p of ['red','blue','cold','young']){
  const t=[name+' is '+p+'.',name+' is furry.','If someone is '+p+' and furry then they are nice.'];
  for(const order of [[0,1,2],[2,1,0],[1,2,0],[0,2,1],[1,0,2],[2,0,1]]){
   const text=order.map(i=>t[i]).join(' ');
   assert.equal(decide(text,name+' is nice.'),S);
   assert.equal(decide(text.replace(' and furry',' and not furry'),name+' is nice.'),U);
   paired+=2;
  }
 }
}
console.log(JSON.stringify({directCases:cases.length,permutationAndNegationChecks:paired}));
