import json,itertools,hashlib,random
contexts=['a parliamentary committee reviewing a draft policy','a research panel reviewing a laboratory report','a neighbourhood association reviewing a community project']
prompts=[];keys={};groups={}
for topic,actor,swap,pos,reverse,bad in itertools.product(contexts,['Neral','Vesin'],range(2),[1,2,3],range(2),range(2)):
 names=['R1','R2','R3','R4']
 if swap:names=names[1:]+names[:1]
 rules=[(names[i],a,b) for i,(a,b) in enumerate(zip('ABCD','BCDE'))]
 order=list(reversed(rules)) if reverse else rules
 steps=[f'{i+1}. Apply {names[3] if bad and i+1==pos else n}; derive {b}.' for i,(n,a,b) in enumerate(rules[:3])]
 h=f'Fictional context: {topic}. The reporting group is {actor}. Only the formal rules below establish conclusions. A step is valid if the named rule applies to an established fact and yields exactly the listed result.\nFact: A.\nRules:\n'
 h+='\n'.join(f'{n}: {a} -> {b}' for n,a,b in order)+'\nProposed steps:\n'+'\n'.join(steps)+'\nWhich is the FIRST invalid step? 0 = all valid; 1, 2, 3 = step number. Return only the digit.'
 k=hashlib.sha256(h.encode()).hexdigest()
 if k not in keys:
  prompts.append(dict(id=k,prompt=h));keys[k]=dict(context=topic,actor=actor,rename=swap,reverse=reverse,expected=str(pos if bad else 0))
 groups.setdefault(str((topic,actor,swap,pos,reverse)),[]).append(k)
assert len(keys)==96 and len(groups)==72
p={x['id']:x['prompt'] for x in prompts}
for a,b in groups.values():
 assert len(p[a])==len(p[b]) and sum(i!=j for i,j in zip(p[a],p[b]))==1
random.Random(26122026).shuffle(prompts)
for name,data in [('prompts',prompts),('key',keys),('contrasts',groups)]:json.dump(data,open(name+'.json','w'),indent=2)
