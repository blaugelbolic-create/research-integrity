"""Audit already produced rankings without adjusting ranking parameters."""
import json,sys,collections
from pathlib import Path
from eval import metrics,paired,tokens,Embed,rank
from adapter import rows as hotpot
source,out,model=sys.argv[1:]
r=json.loads(Path(out).read_text()); rows=r["rows"]; data={id:(q,c,g,kind) for id,q,c,g,kind,n in hotpot(source) if n==10}
assert len(data)==len(rows)==199 and set(data)=={x["id"] for x in rows}
assert collections.Counter(x["kind"] for x in rows)=={"bridge":100,"comparison":99}
for x in rows:
    q,c,g,kind=data[x["id"]]
    assert set(x["gold"])==g and x["kind"]==kind and x["n"]==len(c)
    for name,l in x["ranks"].items(): assert len(l)==len(c) and set(l)==set(c)
for k in (3,5,8,12):
    assert metrics(rows,k)==r["metrics"][str(k)]
    print("BUDGET",k)
    for group in ("all","bridge","comparison"):
        xs=[x for x in rows if group=="all" or group==x["kind"]]
        mm=metrics(xs,k)
        print(group,[(m,mm[m]) for m in ("lexical","old_bridge","dense","hybrid","rrf")])
        for method in ("old_bridge","lexical","dense","hybrid"):
            print(method,"to RRF",paired(xs,method,"rrf",k))
low={i:collections.Counter() for i in ("all","zero_word_overlap")}
for x in rows:
    q,c,g,kind=data[x["id"]];qw=set(tokens(q))
    for leaf in g:
        groups=["all"]+([] if qw&set(tokens(c[leaf])) else ["zero_word_overlap"])
        for group in groups:
            low[group]["gold"]+=1
            for m in ("lexical","old_bridge","dense","hybrid","rrf"):
                low[group][m]+=leaf in x["ranks"][m][:8]
print("leaf recovery",low)
# Actual replay/reorder/opaque re-ID in a frozen 10+10 balanced subsample.
e=Embed(model);checked=0; replay=0
for kind in ("bridge","comparison"):
    for row in [x for x in rows if x["kind"]==kind][:10]:
        q,c,g,_=data[row["id"]]; a=rank(q,c,e)
        b=rank(q,dict(reversed(list(c.items()))),e)
        assert a==b
        vals=list(reversed(list(c)))
        mapping={k:"opaque_"+str(i) for i,k in enumerate(vals)}
        ren=rank(q,{mapping[k]:v for k,v in c.items()},e)
        inv={v:k for k,v in mapping.items()}
        for name in a:
            assert [c[x] for x in a[name]]==[c[inv[x]] for x in ren[name]]
        # Quantization batch dependence: explicit compare text sequences with archived run.
        replay+=all([c[x] for x in a[m]]==[c[x] for x in row["ranks"][m]] for m in a)
        checked+=1
print("order and opaque-ID controls passed",checked,"full ranking replay matched",replay)
