# SPDX-License-Identifier: AGPL-3.0-or-later
"""Orthogonal readout test: semantic answer, code permutation, displayed option order, instruction wording and placement."""
import collections as C, hashlib, itertools as I, json, pathlib, random, re
HERE=pathlib.Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
MAPPINGS=list(I.permutations('0123'))
BALANCED_ROT=[3,1,2,2,0,1,0,1,1,3,2,3,3,0,0,2,3,0,2,2,0,1,1,3]
HELD_INSTRUCTIONS=[5,9,14,18]
OUTCOMES=['all three steps valid','step 1 is the first invalid step','step 2 is the first invalid step','step 3 is the first invalid step']
WORDS=['Determine the earliest invalid step, or that all three steps are valid. Return only the matching answer code.',
       'Identify the first application that fails the displayed rule conditions. If none fails, select the all-valid outcome. Output one code only.']
# Exact display syntax, outcome oracle independently parses each prompt.
def proof(f,step):
 if f=='serial':
  facts=['amber'];rules=[('R1',['amber'],'birch'),('R2',['birch'],'cedar'),('R3',['cedar'],'dune'),('R4',['dune'],'elm')]
  trace=[('R1','birch'),('R2','cedar'),('R3','dune')]
  if step:trace[step-1]=('R4',trace[step-1][1])
  intro='Fictional municipal record. Only the displayed facts and rules may be used.'
 else:
  facts=['copper','glass','linen']
  rules=[('R1',['copper','glass'],'maple'),('R2',['glass','linen'],'nickel'),('R3',['maple','nickel'],'opal'),
       ('R4',['unavailableA'],'maple'),('R5',['unavailableB'],'nickel'),('R6',['unavailableC'],'opal')]
  trace=[('R1','maple'),('R2','nickel'),('R3','opal')]
  if step:trace[step-1]=(f'R{step+3}',trace[step-1][1])
  intro='Fictional laboratory record. Only the displayed facts and rules may be used.'
 return intro+' A rule applies only when ALL named antecedents have already been established and the conclusion matches exactly.\nFacts: '+', '.join(facts)+'\nRules:\n'+'\n'.join(f'{r}: {" & ".join(a)} -> {b}' for r,a,b in rules)+'\nProposed steps:\n'+'\n'.join(f'{i+1}. Apply {r}; derive {b}.' for i,(r,b) in enumerate(trace))+'\n'
def oracle(p):
 # The proof/lookup target is derived from the visible text, not the design index.
 if p.startswith('Read the menu only.'):
  target=re.search(r'^Required outcome: (.+)\.$',p,re.M).group(1)
  truth=OUTCOMES.index(target)
 else:
  f=re.search(r'^Facts: (.+)$',p,re.M).group(1)
  seen=set(f.split(', '));rblock,rest=p.split('\nRules:\n',1)[1].split('\nProposed steps:\n',1)
  rules={}
  for line in rblock.splitlines():
   m=re.fullmatch(r'(R\d+): (\w+(?: & \w+)*) -> (\w+)',line);assert m
   n,a,b=m.groups();assert n not in rules;rules[n]=(set(a.split(' & ')),b)
  steps=re.findall(r'^(\d)\. Apply (R\d+); derive (\w+)\.$',rest,re.M);assert len(steps)==3
  truth=0
  for i,(n,r,c) in enumerate(steps,1):
   assert int(n)==i;a,b=rules[r]
   if not a<=seen or b!=c:truth=i;break
   seen.add(c)
 options=re.findall(r'^([0-3]) = (.+)$',p,re.M);assert len(options)==4
 m={OUTCOMES.index(desc):code for code,desc in options};assert set(m)==set(range(4)) and len(set(m.values()))==4
 order=[OUTCOMES.index(d) for _,d in options]
 return truth,m,order,m[truth]
def render(f,step,perm,rotation,word,placement):
 order=list(range(4));order=order[rotation:]+order[:rotation]
 menu='Answer options:\n'+'\n'.join(f'{perm[k]} = {OUTCOMES[k]}' for k in order)+'\n'
 if f=='lookup':
  base='Read the menu only. This is a label lookup, not a proof task.\nRequired outcome: '+OUTCOMES[step]+'.\n'
  directive='Return only the code for the required outcome.'
 else:base=proof(f,step);directive=WORDS[word]
 return base+(directive+'\n'+menu if placement==0 else menu+directive+'\n')
def main():
 rows={}
 def add(f,i,rot,step,word=0,place=0):
  perm=MAPPINGS[i];p=render(f,step,perm,rot,word,place);q,m,order,d=oracle(p)
  assert q==step and [m[j] for j in range(4)]==list(perm) and order==list(range(rot,4))+list(range(rot))
  id=sha(p);row={'id':id,'prompt':p,'family':f,'mapping':list(perm),'mapping_idx':i,'rotation':rot,'option_order':order,'wording':word,'placement':place,'expected_step':step,'expected_digit':d}
  if id in rows:assert rows[id]==row
  rows[id]=row
 # Full label × position × meaning, independent on primary family. 384
 for i,rot,step in I.product(range(24),range(4),range(4)):add('serial',i,rot,step)
 # Four instruction combinations at each mapping and balanced selected rotation. 288 additional.
 for i,step,word,place in I.product(range(24),range(4),range(2),range(2)):add('serial',i,BALANCED_ROT[i],step,word,place)
 # Structurally distinct matched holdout: all 24 mappings, balanced rotation, 96.
 for i,step in I.product(range(24),range(4)):add('branching',i,BALANCED_ROT[i],step)
 # Instruction factorial retained on four fixed mappings (48 additional).
 for i,step,word,place in I.product(HELD_INSTRUCTIONS,range(4),range(2),range(2)):add('branching',i,BALANCED_ROT[i],step,word,place)
 # Isolate pure code/position decoding without proof, 96.
 for i,step in I.product(range(24),range(4)):add('lookup',i,BALANCED_ROT[i],step)
 assert len(rows)==912
 # Orthogonal target identity and physical position at each outcome on primary; all 24 code permutations.
 primary=[r for r in rows.values() if r['family']=='serial' and r['wording']==r['placement']==0]
 assert len(primary)==384
 balanced=C.Counter((r['expected_step'],r['expected_digit'],r['option_order'].index(r['expected_step'])) for r in primary)
 assert len(balanced)==64 and set(balanced.values())=={6}
 for family in ('branching','lookup'):
  q=[r for r in rows.values() if r['family']==family and r['wording']==r['placement']==0]
  assert len(q)==96
  for x,y in [('expected_step','expected_digit'),('expected_step','physical'),('expected_digit','physical')]:
   v=[{**r,'physical':r['option_order'].index(r['expected_step'])} for r in q]
   counts=C.Counter((r[x],r[y]) for r in v);assert len(counts)==16 and set(counts.values())=={6}
 calls=[];data=sorted(rows.values(),key=lambda x:x['id']);random.Random(26122350).shuffle(data)
 for shard in range(8):
  block=data[shard::8];assert len(block)==114
  for row in block:calls.append({**row,'shard':shard,'call_id':row['id']+'-0','repeat':0})
  for row in block[:2]:calls.append({**row,'shard':shard,'call_id':row['id']+'-1','repeat':1})
 assert len(calls)==928 and len({r['call_id'] for r in calls})==928
 (HERE/'plan.json').write_text(json.dumps({'calls':calls},sort_keys=True,ensure_ascii=False,indent=2)+'\n')
 print('912 distinct prompts + 16 identical repeats, 928 calls/model; fully crossed primary 384, balanced holdout / instruction / lookup.')
if __name__=='__main__':main()
