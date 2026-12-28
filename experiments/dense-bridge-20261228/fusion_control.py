"""Mechanism-specific sensitivity: is RRF gain just lexical weighting?
Added before opening transfer results; not a new primary hypothesis.
"""
import json,sys
from pathlib import Path
from eval import metrics,paired
rows=json.loads(Path(sys.argv[1]).read_text())["rows"]
for x in rows:
    d={k:{v:i+1 for i,v in enumerate(x["ranks"][k])} for k in ("lexical","dense","old_bridge")}
    # Existing frozen RRF tie break is literal text, unseen in artifact.
    # We preserve baseline rank order for ties, count ties and report sensitivity.
    keys=x["ranks"]["lexical"]; idx={k:i for i,k in enumerate(keys)}
    for label,weights in (("direct_rrf",(1,1)),("lexical_twice",(2,1))):
        score={k:weights[0]/(10+d["lexical"][k])+weights[1]/(10+d["dense"][k]) for k in keys}
        x["ranks"][label]=sorted(keys,key=lambda k:(-score[k],idx[k]))
        x["ranks"][label+"_reverse_ties"]=sorted(keys,key=lambda k:(-score[k],-idx[k]))
for k in (3,5,8,12):
    mm=metrics(rows,k)
    print(k,{m:mm[m] for m in ("rrf","direct_rrf","direct_rrf_reverse_ties","lexical_twice","lexical_twice_reverse_ties")})
    print("prior RRF vs two direct methods",paired(rows,"direct_rrf","rrf",k),paired(rows,"lexical_twice","rrf",k))
