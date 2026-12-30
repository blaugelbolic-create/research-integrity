"""Independent offline audit of frozen quantity-binding experiment."""
import json,re,hashlib,collections
from pathlib import Path
from decimal import Decimal
root=Path(__file__).parent
P=json.loads((root/'plan.json').read_text())
R=json.loads(Path('audit/result.json').read_text())
assert R['plan_sha']==hashlib.sha256((root/'plan.json').read_bytes()).hexdigest()
F={f['id']:f for f in P['families']}
assert len(F)==6 and len(R['rows'])==240
ids=set();counts=collections.defaultdict(collections.Counter);miss=collections.Counter();errors=[];samples=[];pairs=collections.defaultdict(list);cache=set()
def measure(text):
    # Independent extraction, separate scale table; validate exactly one measurement.
    m=re.findall(r'(\d[\d,]*(?:\.\d+)?)\s+(milliseconds?|seconds?|minutes?|days?|residents?|people|percent|degrees Celsius)\b',text,re.I)
    assert len(m)==1,m
    num,u=m[0];u=u.lower()
    d=Decimal(num.replace(',',''))
    if u.startswith('millisecond'):return ('time',d/1000)
    if u.startswith('second'):return ('time',d)
    if u.startswith('minute'):return ('time',60*d)
    if u.startswith('day'):return ('time',86400*d)
    if u.startswith('resident') or u=='people':return ('count',d)
    return (u,d)
def decision(probs):
    assert len(probs)==3 and all(0<=x<=1 for x in probs) and abs(sum(probs)-1)<1e-5
    k=max(range(3),key=lambda j:probs[j])
    return 'ECN'[k] if probs[k]>=.90 else 'N'
for row in R['rows']:
    f=F[row['family']]; j=row['relation']; v=row['value']; p=row['packet']; w=row['variant']
    key=(f['id'],j,v,p,w);assert key not in ids;ids.add(key)
    idx={'AB':[0,1],'BA':[1,0],'A':[0],'B':[1],'empty':[]}[p]
    clauses=[f['source'][i] for i in idx]
    assert clauses==row['clauses']
    assert row['source']==(' '.join(clauses) if clauses else 'No relevant measurement is provided.')
    val=(f.get('convert',f['values']) if w else f['values'])[v]
    assert row['claim']==f['claim'][j][w].format(v=val)
    gold='N' if j not in idx else ('E' if j==v else 'C');assert gold==row['gold']
    assert len(row['local_p'])==len(row['masked_p'])==len(clauses)
    hit=[]
    for i,prob in enumerate(row['masked_p']):
        decision(prob)
        if prob[0]>=.90:hit.append(i)
    b='N'
    a=row['binding_anchor']
    if len(hit)==1:
        i=hit[0];s=measure(clauses[i]);c=measure(row['claim'])
        if s[0]==c[0]:
            b='E' if s==c else 'C'
            assert a['clause_index']==i
            for key,txt in [('source_quantity_offset',clauses[i]),('claim_quantity_offset',row['claim'])]:
                lo,hi=a[key];assert 0<=lo<hi<=len(txt);assert measure(txt[lo:hi])==measure(txt)
    assert b==row['pred']['masked_binding90']
    if b=='N':assert a is None
    direct=decision(row['p']);assert direct==row['pred']['direct90']
    loc=set(map(decision,row['local_p']))-{'N'};loc=loc.pop() if len(loc)==1 else 'N';assert loc==row['pred']['local90']
    for method,pred in [('masked',b),('direct90',direct),('local90',loc)]:
        c=counts[method];c['n']+=1;c['exact']+=pred==gold;c['false_decisive']+=pred!='N' and pred!=gold;c['correct_decisive']+=pred!='N' and pred==gold;c['miss']+=pred=='N' and gold!='N'
    if b!=gold:miss[(f['id'],j,w)]+=1
    if direct!=gold and direct!='N' and b==gold and len(samples)<8:
        samples.append({'family':f['id'],'claim':row['claim'],'packet':p,'gold':gold,'direct':direct,'direct_probs':row['p'],'binding':b,'masked_relation_probs':row['masked_p']})
    pairs[(f['id'],j,w)].append((gold,b))
assert len(ids)==240
assert counts['masked']['exact']==222 and counts['masked']['false_decisive']==0
assert sum(all(g==b for g,b in vs) for vs in pairs.values())==21
print('Audit PASS',dict(counts))
print('Missing relational families',dict(miss))
print('Examples:')
for s in samples:print(json.dumps(s,ensure_ascii=False))
