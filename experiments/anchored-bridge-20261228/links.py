"""Exact visible entity-title anchors and residual-query retrieval.
No question type, answer, gold support set, or original sentence positions
are supplied to the ranker. Candidate IDs are opaque.
"""
from collections import Counter
import re,math,hashlib
from unicodedata import normalize

STOP=set("a an the of to is are was were be been being for in on at as by and or that this these those it its with from which what where when how can will would could should do does did have has had all some any who whom whose".split())
def token_spans(s):
    return [(normalize("NFKC",m.group()).casefold(),m.start(),m.end()) for m in re.finditer(r"[^\W_]+",s,re.UNICODE)]
def terms(s): return {x for x,_,_ in token_spans(s) if x not in STOP}
def alias(title):
    t=re.sub(r"\s*\([^()]*\)\s*$","",title).strip()
    w=[x for x,_,_ in token_spans(t)]
    if not w or all(x in STOP for x in w): return ()
    if len(w)==1 and (len(w[0])<5 or w[0].isdigit()): return ()
    return tuple(w)
def matches(body,words):
    if not words:return []
    ts=token_spans(body); toks=[x for x,_,_ in ts];n=len(words)
    return [(ts[i][1],ts[i+n-1][2]) for i in range(len(ts)-n+1) if tuple(toks[i:i+n])==words]

def rank(q,c,base,weight=.25,residual=True,placebo=False,diversity=False,budget=8):
    """c: {opaque ID: (title, raw sentence)}; base: full source ranking."""
    assert len(base)==len(c)==len(set(base)) and set(base)==set(c)
    order={k:i for i,k in enumerate(base)}
    titles=sorted({t for t,_ in c.values()})
    aliases={t:alias(t) for t in titles}
    # Ambiguous title aliases must not create asserted entity links.
    counts=Counter(a for a in aliases.values() if a)
    aliases={t:a for t,a in aliases.items() if a and counts[a]==1}
    seeds=base[:min(budget//2,len(base))]
    already=set(c[k][0] for k in seeds)
    question_titles={t for t,a in aliases.items() if matches(q,a)}
    qterms=terms(q)
    document_terms={k:terms(s) for k,(t,s) in c.items()}
    df=Counter(w for words in document_terms.values() for w in words)
    idf={w:1+math.log((len(c)+1)/(df[w]+1)) for w in qterms}
    edges=[]
    for i,k in enumerate(seeds):
        title,body=c[k]
        other=[t for t in titles if t!=title and t not in question_titles]
        for t in other:
            spans=matches(body,aliases.get(t,()))
            if not spans:continue
            # 1 title may be mentioned multiple times, one candidate edge with exact witness.
            start,end=spans[0]
            assert tuple(x for x,_,_ in token_spans(body[start:end]))==aliases[t]
            target=t
            if placebo:
                # A nonidentity permutation of target documents for the same seed.
                if len(other)<2:continue
                target=other[(other.index(t)+1)%len(other)]
            residual_words=qterms-terms(body+" "+title)
            edges.append((k,target,start,end,residual_words,i,t))
    # Rank scale: direct rank 1 -> 1, rank 8 -> 0.53, rank 40 -> 0.17.
    direct={k:8/(8+i) for i,k in enumerate(base)}
    selected=list(seeds); traces=[]
    while len(selected)<min(budget,len(c)):
        used=Counter(c[x][0] for x in selected)
        scored=[]
        for k in base:
            if k in selected:continue
            title,body=c[k]
            bonus=0.;best=None
            for src,target,a,b,rw,i,real_title in edges:
                if target!=title:continue
                denominator=sum(idf[w] for w in rw)
                cover=sum(idf[w] for w in rw&document_terms[k])/denominator if denominator else 0
                # On residual arm prefer words not explained by the seed. Always
                # preserve direct semantic relevance and decay repeated target slots.
                val=(.5+.5*cover if residual else 1.)/(1+.25*i)/(1+used[title])
                if val>bonus:bonus=val;best=(src,target,a,b,real_title,cover)
            if diversity:
                newdoc=1/(1+used[title])
                bonus=newdoc
                best=None
            scored.append((direct[k]+weight*bonus,-order[k],k,best))
        _,_,k,best=max(scored,key=lambda x:(x[0],x[1]))
        selected.append(k)
        if best is not None and len(selected)<=budget:
            src,t,a,b,real_t,cover=best
            traces.append({"source":src,"target":k,"target_title":t,"witness_start":a,"witness_end":b,"literal_title":real_t,"residual_coverage":cover})
    return selected+[k for k in base if k not in selected],traces,len(edges)

def controls():
    q="Which university employed the author of the book Red Planet?"
    c={"x":("Red Planet","The novel was written by Alice Nguyen."),"a":("Alice Nguyen","Nguyen worked at the University of Northbridge."),"b":("Alice Nguyen","Her hobby was swimming."),"z":("Other Person","Someone taught at a university."),"j":("Junk","Unrelated biography."),"r":("Another","A library."),"g":("Another","Unrelated."),"h":("Last","Also another.")
    }
    # Lock one seed (budget=2), choose a target even if direct rank low.
    out,tr,n=rank(q,c,["x","z","j","a","b","r","g","h"],weight=1,budget=2)
    assert n==1 and tr[0]["source"]=="x" and tr[0]["target"]=="a"
    assert c["x"][1][tr[0]["witness_start"]:tr[0]["witness_end"]]=="Alice Nguyen"
    # Exact title match is not a semantic assertion, ambiguous alias and unrelated text do not link.
    d=dict(c);d["b"]=("Alice Nguyen (painter)","Her hobby was swimming.")
    # original target alias now ambiguous between same stripped title
    assert rank(q,d,list(c),weight=1,budget=2)[2]==0
    e=dict(c);e["x"]=("Red Planet","The novel was written by Alice Nguyenerson.")
    assert rank(q,e,list(c),weight=1,budget=2)[2]==0
    x=rank(q,c,list(c),budget=2)
    assert x==rank(q,dict(reversed(list(c.items()))),list(c),budget=2)
    ab=rank(q,c,list(c),weight=1,budget=2,placebo=True)
    assert ab[2]==1 and all(t["target_title"]!=t["literal_title"] for t in ab[1])
    print("five exact-anchor controls passed")
if __name__=="__main__": controls()
