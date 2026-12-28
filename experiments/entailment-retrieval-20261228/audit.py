import json,sys,math,statistics
from pathlib import Path
from retrieval import tokens,load
r=json.loads(Path(sys.argv[1]).read_text())
inputs={id:(q,c,g) for id,q,c,g in load(sys.argv[2])}
rows=r["rows"];m="mixed";b="bridge0.5"
assert set(inputs)=={x['id'] for x in rows}
for k in (3,5,8,12):
    a=h=up=down=0
    recallgain=recallloss=0
    for x in rows:
        g=set(x["gold"]); a_ids=set(x["ranks"][m][:k]);b_ids=set(x["ranks"][b][:k])
        if len(g)<=k:
            e,f=g<=a_ids,g<=b_ids
            a+=e;h+=f;up+=(f and not e);down+=(e and not f)
        recallgain+=len((b_ids-a_ids)&g);recallloss+=len((a_ids-b_ids)&g)
    n=up+down;p=min(1.,2*sum(math.comb(n,i) for i in range(min(up,down)+1))/2**n) if n else 1.
    print(k,"complete",a,h,"gain/loss",up,down,"p",p,"leaf gain/loss",recallgain,recallloss)
counts={'low_overlap_leaves':0,'low_overlap_direct':0,'low_overlap_bridge':0,'zero_overlap_leaves':0,'zero_overlap_direct':0,'zero_overlap_bridge':0}
for x in rows:
    q,c,g=inputs[x['id']]
    q=set(tokens(q))
    for leaf in g:
        overlap=len(set(tokens(c[leaf]))&q)
        if overlap<=1:
            counts['low_overlap_leaves']+=1
            counts['low_overlap_direct']+=leaf in x['ranks'][m][:8]
            counts['low_overlap_bridge']+=leaf in x['ranks'][b][:8]
        if overlap==0:
            counts['zero_overlap_leaves']+=1
            counts['zero_overlap_direct']+=leaf in x['ranks'][m][:8]
            counts['zero_overlap_bridge']+=leaf in x['ranks'][b][:8]
print(counts)
