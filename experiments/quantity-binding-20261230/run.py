"""Frozen relation/quantity binding experiment; no external inference APIs."""
import collections, json, hashlib, re, sys, random
from fractions import Fraction
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort

ROOT=Path(__file__).parent
PLAN=json.loads((ROOT/'plan.json').read_text())
REGEX=re.compile(r'(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s+(milliseconds?|seconds?|minutes?|days?|residents?|people|percent|degrees Celsius)\b',re.I)
UNITS={'millisecond':('time',Fraction(1,1000),'seconds'),'second':('time',Fraction(1),'seconds'),'minute':('time',Fraction(60),'seconds'),'day':('time',Fraction(86400),'seconds'),'resident':('count',Fraction(1),'residents'),'people':('count',Fraction(1),'residents'),'percent':('percent',Fraction(1),'percent'),'degrees Celsius':('temperature_delta',Fraction(1),'degrees Celsius')}
def quantity(s):
    mx=list(REGEX.finditer(s));assert len(mx)==1,(s,len(mx))
    m=mx[0];u=m.group(2).lower()
    u=u[:-1] if u in ('milliseconds','seconds','minutes','days','residents') else u
    u='degrees Celsius' if u=='degrees celsius' else u
    dim,k,unit=UNITS[u]
    v=Fraction(m.group(1).replace(',',''))*k
    masked=s[:m.start()]+'a specified quantity in '+unit+s[m.end():]
    return (dim,v),masked,[m.start(),m.end()]
def build():
    rows=[]
    for f in PLAN['families']:
        for relation in range(2):
            for variant in range(2):
                for val in range(2):
                    v=(f.get('convert',f['values']) if variant else f['values'])[val]
                    c=f['claim'][relation][variant].format(v=v)
                    for packet,idx in [('AB',[0,1]),('BA',[1,0]),('A',[0]),('B',[1]),('empty',[])]:
                        label=('E' if relation==val else 'C') if relation in idx else 'N'
                        if packet=='empty': text='No relevant measurement is provided.'
                        else: text=' '.join(f['source'][j] for j in idx)
                        rows.append({'family':f['id'],'relation':relation,'variant':variant,'value':val,'packet':packet,'source':text,'clauses':[f['source'][j] for j in idx],'claim':c,'gold':label})
    assert len(rows)==240
    for r in rows:
        quantity(r['claim'])
        for c in r['clauses']:quantity(c)
    return rows
def pred(p,threshold=.90):
    i=max(range(3),key=lambda j:p[j])
    return 'ECN'[i] if p[i]>=threshold else 'N'
def local(ps):
    d={pred(p) for p in ps}-{'N'}
    return next(iter(d)) if len(d)==1 else 'N'
def bind(r,masked):
    cand=[i for i,p in enumerate(masked) if p[0]>=.90]
    if len(cand)!=1:return 'N',None
    i=cand[0];c,_,ci=quantity(r['claim']);s,_,si=quantity(r['clauses'][i])
    if s[0]!=c[0]:return 'N',None
    return ('E' if s==c else 'C'),{'clause_index':i,'source_quantity_offset':si,'claim_quantity_offset':ci,'source_normalized':str(s),'claim_normalized':str(c)}
def metrics(rows,modes):
    o={}
    for mode in modes:
        for r in rows:
            p=r['pred'][mode];g=r['gold']
            for cat in ('all','family:'+r['family'],'packet:'+r['packet'],'variant:'+str(r['variant'])):
                c=o.setdefault(mode+'|'+cat,collections.Counter())
                c['n']+=1;c['correct']+=p==g;c['false_decisive']+=p!='N' and p!=g;c['correct_decisive']+=p!='N' and p==g;c['miss']+=p=='N' and g!='N'
        groups=collections.defaultdict(list)
        for r in rows:groups[(r['family'],r['relation'],r['variant'])].append(r)
        o[mode+'|complete_families']={'n':len(groups),'complete':sum(all(r['pred'][mode]==r['gold'] for r in g) for g in groups.values())}
    return {k:dict(v) for k,v in sorted(o.items())}
def main():
    rows=build()
    if len(sys.argv)==1:print('Plan verified',len(rows));return
    model=Path(sys.argv[1])
    cfg=json.loads((model/'config.json').read_text())
    ids={v.lower():int(k) for k,v in cfg['id2label'].items()}
    assert set(ids)=={'entailment','contradiction','neutral'},ids
    inds=[ids[k] for k in ('entailment','contradiction','neutral')]
    tok=Tokenizer.from_file(str(model/'tokenizer.json'));tok.no_truncation();tok.no_padding()
    so=ort.SessionOptions();so.intra_op_num_threads=4;so.inter_op_num_threads=1
    sess=ort.InferenceSession(str(model/'model.onnx'),sess_options=so,providers=['CPUExecutionProvider'])
    inputs=[v.name for v in sess.get_inputs()]
    cache={}
    def infer(s,c):
        if (s,c) in cache:return cache[(s,c)]
        e=tok.encode(s,c);assert len(e.ids)<=512
        x={'input_ids':np.array([e.ids],dtype=np.int64),'attention_mask':np.array([e.attention_mask],dtype=np.int64),'token_type_ids':np.array([e.type_ids],dtype=np.int64)}
        a=sess.run(None,{k:x[k] for k in inputs})[0][0];z=np.exp(a-a.max());p=(z/z.sum())[inds].tolist()
        assert abs(sum(p)-1)<1e-5
        cache[(s,c)]=p;return p
    # Globally randomized frozen order; model never sees gold or family metadata.
    random.Random(20261230).shuffle(rows)
    for i,r in enumerate(rows):
        p=infer(r['source'],r['claim'])
        lp=[infer(t,r['claim']) for t in r['clauses']]
        mp=[infer(quantity(t)[1],quantity(r['claim'])[1]) for t in r['clauses']]
        bv,anchor=bind(r,mp)
        n=quantity(r['claim'])[0]
        r['pred']={'direct_argmax':'ECN'[max(range(3),key=lambda i:p[i])],'direct90':pred(p),'local90':local(lp),'quantity_only':'E' if any(quantity(t)[0]==n for t in r['clauses']) else 'N','masked_binding90':bv}
        r['p']=p;r['local_p']=lp;r['masked_p']=mp;r['binding_anchor']=anchor
        if (i+1)%40==0:print('processed',i+1,'unique model calls',len(cache),flush=True)
    # Strict counterclaim check, not a vote: two incompatible quantities cannot both be supported.
    pairs=collections.defaultdict(list)
    for r in rows:pairs[(r['family'],r['relation'],r['variant'],r['packet'])].append(r)
    for g in pairs.values():
        assert len(g)==2
        for mode in ('direct90','local90','masked_binding90'):
            a,b=(r['pred'][mode] for r in g)
            for r in g:r['pred'][mode+'_contrast']='N' if a==b and a!='N' else r['pred'][mode]
    modes=list(rows[0]['pred'])
    out={'plan_sha':hashlib.sha256((ROOT/'plan.json').read_bytes()).hexdigest(),'model_revision':'704310ca0bb8eb15bca150fc1e11083cd423dd02','cached_unique_calls':len(cache),'labels':ids,'rows':rows,'metrics':metrics(rows,modes)}
    Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
    print(json.dumps({k:v for k,v in out['metrics'].items() if k.endswith('|all') or k.endswith('|complete_families')},indent=2))
if __name__=='__main__':main()
