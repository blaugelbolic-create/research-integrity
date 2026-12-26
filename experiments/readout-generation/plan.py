# SPDX-License-Identifier: AGPL-3.0-or-later
"""Balanced replay subset selected only from frozen design, never model scores."""
import json, pathlib,itertools as I,hashlib,collections as C
from original_plan import MAPPINGS,BALANCED_ROT,render,oracle,WORDS,sha
HERE=pathlib.Path(__file__).parent
def create():
 # Latin-square balanced target codes, independent four selected rotations.
 maps=next(s for s in I.combinations(range(24),4) if set(BALANCED_ROT[i] for i in s)==set(range(4)) and all(len({MAPPINGS[i][k] for i in s})==4 for k in range(4)))
 rows=[]
 for k,i in enumerate(maps):
  for step in range(4):
   for j,f in enumerate(('serial','branching','lookup')):
    p=render(f,step,MAPPINGS[i],BALANCED_ROT[i],0,0)
    old='Return only the code for the required outcome.' if f=='lookup' else WORDS[0]
    new='Explain your result briefly. On the final line write exactly CODE=<one digit from the options>.' if f=='lookup' else 'Determine the earliest invalid step, or that all three steps are valid. Explain your reasoning briefly. On the final line write exactly CODE=<one digit from the options>.'
    assert p.count(old)==1
    reason=p.replace(old,new); q,m,o,d=oracle(p);assert oracle(reason)==(q,m,o,d)
    assert q==step
    for mode,txt in [('free',p),('constrained',p),('reason',reason)]:
     rows.append({'base_id':sha(p),'id':sha(txt),'call_id':sha(p)+'-'+mode,'prompt':txt,'mode':mode,'family':f,'expected_step':q,'expected_digit':d,'mapping':list(MAPPINGS[i]),'rotation':BALANCED_ROT[i],'option_order':o,'mapping_idx':i,'shard':(k*4+step)%8})
 assert len(rows)==144 and len({r['call_id'] for r in rows})==144
 assert set(C.Counter(r['shard'] for r in rows).values())=={18}
 for f in ('serial','branching','lookup'):
  b=[r for r in rows if r['family']==f and r['mode']=='free'];assert len(b)==16
  assert set(C.Counter(r['expected_step'] for r in b).values())=={4}
  assert set(C.Counter(r['expected_digit'] for r in b).values())=={4}
  assert set(C.Counter(r['option_order'].index(r['expected_step']) for r in b).values())=={4}
 blob=json.dumps({'maps':maps,'calls':rows},sort_keys=True,ensure_ascii=False,indent=2)+'\n'
 (HERE/'plan.json').write_text(blob);print(len(rows),'per model; selected maps',maps)
if __name__=='__main__':create()
