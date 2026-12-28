"""Source-only ranking; no gold information enters the ranker."""
import collections, hashlib, json, math, re, sys
from pathlib import Path
from statistics import mean
STOP=set("a an the of to is are was were be been being for in on at as by and or that this these those it its with from which what where when how can will would could should do does did have has had all some any".split())
def tokens(s):
    out=[]
    for w in re.findall(r"[a-z0-9]+",s.lower()):
        if w in STOP: continue
        if len(w)>5 and w.endswith("ing"): w=w[:-3]
        elif len(w)>4 and w.endswith("ies"): w=w[:-3]+"y"
        elif len(w)>4 and w.endswith("ed"): w=w[:-2]
        elif len(w)>3 and w.endswith("s"): w=w[:-1]
        out.append(w)
    return out
def chars(ws):
    return [w[i:i+3] for w in ws for i in range(len(w)-2)]
def vecs(lists):
    n=len(lists)-1
    df=collections.Counter(w for x in lists[1:] for w in set(x))
    out=[]
    for x in lists:
        v={w:(1+math.log(c))*(1+math.log((n+1)/(df[w]+1))) for w,c in collections.Counter(x).items()}
        norm=math.sqrt(sum(x*x for x in v.values()))
        out.append({w:x/norm for w,x in v.items()} if norm else {})
    return out
def dot(a,b):
    if len(a)>len(b): a,b=b,a
    return sum(x*b.get(w,0) for w,x in a.items())
def rank(query,candidates):
    # Sort by literal content then opaque ID for exact ties. No index/position covariate.
    ids=sorted(candidates,key=lambda k:(candidates[k],k))
    ws=[tokens(query)]+[tokens(candidates[k]) for k in ids]
    vw,vc=vecs(ws),vecs([chars(x) for x in ws])
    n=len(ids)
    direct=[dot(vw[0],x) for x in vw[1:]]
    sub=[dot(vc[0],x) for x in vc[1:]]
    # BM25 independent lexical baseline.
    dl=mean(map(len,ws[1:])) or 1
    df=collections.Counter(w for x in ws[1:] for w in set(x)); q=set(ws[0])
    bm=[]
    for x in ws[1:]:
        c=collections.Counter(x)
        bm.append(sum(math.log(1+(n-df[w]+.5)/(df[w]+.5))*c[w]*2.2/(c[w]+1.2*(.25+.75*len(x)/dl)) for w in q if c[w]))
    mix=[.65*a+.35*b for a,b in zip(direct,sub)]
    # Bridge: a source can be retrieved through a query-relevant source even
    # without sharing a term with the original hypothesis.
    adj=[[0. if i==j else .8*dot(vw[i+1],vw[j+1])+.2*dot(vc[i+1],vc[j+1]) for j in range(n)] for i in range(n)]
    seeds=sorted(range(n),key=lambda i:(-mix[i],candidates[ids[i]],ids[i]))[:5]
    bridge=[max((mix[j]*adj[j][i] for j in seeds),default=0.) for i in range(n)]
    # One/three step personalized diffusion on the document graph.
    sums=[sum(x) or 1 for x in adj]
    p0=[x/(sum(mix) or 1) for x in mix]; p=p0[:]
    for _ in range(3):
        p=[.5*p0[i]+.5*sum(p[j]*adj[j][i]/sums[j] for j in range(n)) for i in range(n)]
    scale=max(mix,default=0)/(max(p,default=0) or 1)
    scores={"word":direct,"char":sub,"bm25":bm,"mixed":mix,"diffusion":p}
    for w in (.25,.5,1.,2.,4.):
        scores[f"bridge{w:g}"]=[a+w*b for a,b in zip(mix,bridge)]
        scores[f"diffusion{w:g}"]=[a+w*b*scale for a,b in zip(mix,p)]
    orders={k:sorted(ids,key=lambda x:(-v[ids.index(x)],candidates[x],x)) for k,v in scores.items()}
    orders["hash"]=sorted(ids,key=lambda k:hashlib.sha256((query+"\0"+candidates[k]+"\0"+k).encode()).hexdigest())
    return orders
def load(path):
    ids=set()
    for line in Path(path).read_text().splitlines():
        r=json.loads(line); assert r["id"] not in ids; ids.add(r["id"])
        c=r["meta"]["triples"]
        # Cross-check visible context, don't use provenance ids or order.
        parsed={k:v.strip() for k,v in re.findall(r"(sent\d+):\s*(.*?)(?=\s+sent\d+:|$)",r["context"],re.S)}
        assert c==parsed,(r["id"],"candidate text mismatch")
        gold=set(re.findall(r"\bsent\d+\b",r["proof"]))
        assert gold and gold==set(c)-set(r["meta"]["distractors"])
        yield r["id"],r["hypothesis"],c,gold
def run(path,which):
    rows=[]
    for id,q,c,g in load(path):
        result=rank(q,c)
        # Input order cannot influence results (all given candidates retained).
        assert result==rank(q,dict(reversed(list(c.items()))))
        # ID renaming check after undo, excluding exact textual duplicates and hash baseline.
        if len(set(c.values()))==len(c):
            mapping={k:"id"+str(i) for i,k in enumerate(reversed(list(c)))}
            inv={v:k for k,v in mapping.items()}
            renamed=rank(q,{mapping[k]:v for k,v in c.items()})
            # seed ties resolved by ID in prior algorithm: compare rank exactly for all non-hash.
            if any([inv[x] for x in renamed[m]]!=result[m] for m in result if m!="hash"):
                raise AssertionError((id,"identifier dependence"))
        rows.append({"id":id,"gold":sorted(g),"candidate_count":len(c),"ranks":result})
    summary={}
    for m in rows[0]["ranks"]:
        summary[m]={}
        for k in (3,5,8,12):
            eligible=[r for r in rows if len(r["gold"])<=k]
            hits=[len(set(r["gold"])&set(r["ranks"][m][:k])) for r in rows]
            summary[m][k]={"full":sum(set(r["gold"])<=set(r["ranks"][m][:k]) for r in eligible),"eligible":len(eligible),"recall":mean(h/len(r["gold"]) for h,r in zip(hits,rows)),"precision":mean(h/min(k,r["candidate_count"]) for h,r in zip(hits,rows))}
    out={"n":len(rows),"summary":summary,"rows":rows}
    Path(f"/tmp/rie-eb/{which}-results.json").write_text(json.dumps(out,indent=2))
    print("n",len(rows),"full@8 / eligible, mean recall, mean precision")
    for m,v in summary.items(): print(m,v[8])
if __name__=="__main__":
    run(sys.argv[1],sys.argv[2])
