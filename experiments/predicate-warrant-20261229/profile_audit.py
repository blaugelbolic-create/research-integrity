from run import *
from warrant import *
from revision_profile import profile
import spacy
D=build('vitamin-test.jsonl','plan.json')
A=json.load(open('fp32/result.json'))['rows']
n=spacy.load('en_core_web_sm',disable=['ner'])
T=list(set(r[k] for r in D for k in ('source','claim')));F={t:event_frames(d) for t,d in zip(T,n.pipe(T,batch_size=64))}
G=collections.defaultdict(list)
for r,a in zip(D,A):
 if r['packet']=='natural':G[r['family']].append((r,a))
out=[]
for i,p in G.items():
 (x,u),(y,v)=p
 q=profile(x['claim'],x['source'],y['source'],u['probs'],v['probs'],F[x['source']],F[y['source']],F[x['claim']])
 rev=profile(x['claim'],y['source'],x['source'],v['probs'],u['probs'],F[y['source']],F[x['source']],F[x['claim']])
 if q:
  assert q['truth_verdict'] is None and q['root_predicate_change']==rev['root_predicate_change']
  for e in q['edit_offsets']:
   for tag,s in [('a',x['source']),('b',y['source'])]:
    lo,hi=e[tag];assert 0<=lo<=hi<=len(s)
  out.append({'family':i,**q})
 else:assert rev is None
 # identical source and whitespace changes must not flag 
 assert profile(x['claim'],x['source'],x['source'],u['probs'],u['probs'],F[x['source']],F[x['source']],F[x['claim']]) is None
 assert profile(x['claim'],x['source'],'  '.join(x['source'].split()),u['probs'],u['probs'],F[x['source']],F[x['source']],F[x['claim']]) is None
# A paraphrase may have different surface verb but identical meaning; marker never declares falsehood.
p=[.99,.005,.005];c='The company bought the building.';a=c;b='The company purchased the building.'
q=profile(c,a,b,p,p,event_frames(n(a)),event_frames(n(b)),event_frames(n(c)))
assert q and q['truth_verdict'] is None
print('126 pair reversals; 252 identical/whitespace controls; paraphrase abstention pass')
print('review candidates',len(out),'with changed claim root predicate',sum(bool(x['root_predicate_change']) for x in out))
Path('revision_profiles.json').write_text(json.dumps(out,indent=2))
