"""Audit-only adapter for one malformed-in-design Hotpot distractor item.
Preserve frozen evaluator. This one has 2 paragraphs, not 10.
Primary analysis 199 ten-paragraph cases; report the 2-paragraph case separately.
"""
import collections,hashlib,json,sys,time
from pathlib import Path
import pyarrow.parquet as pq
from eval import Embed,rank,metrics,paired

def rows(path):
    allrows=pq.read_table(path).to_pylist(); ids=set(); by=collections.defaultdict(list)
    for r in allrows:
        id=r["id"];assert id not in ids; ids.add(id);by[r["type"]].append(r)
    for kind in ("bridge","comparison"):
        chosen=sorted(by[kind],key=lambda r:hashlib.sha256(("RIE-HOTPOT-20261228:"+r["id"]).encode()).hexdigest())[:100]
        assert len(chosen)==100
        for r in chosen:
            ctx=r["context"];sf=r["supporting_facts"];titles=ctx["title"]; ss=ctx["sentences"]
            assert len(titles)==len(set(titles))==len(ss)
            assert len(titles)==10 or (r["id"]=="5ab69f13554299710c8d1ef3" and len(titles)==2)
            c={};refs={}
            for title,sents in zip(titles,ss):
                for i,s in enumerate(sents):
                    k=f"s{len(c)}"; c[k]=title+": "+s.strip();refs[(title,i)]=k
            g={refs[(t,i)] for t,i in zip(sf["title"],sf["sent_id"])}
            assert len(g)==len(sf["title"]) and g
            yield r["id"],r["question"],c,g,kind,len(titles)

def main():
    source,model,out=sys.argv[1:]; start=time.monotonic();e=Embed(model);rs=[];extra=[]
    for i,(id,q,c,g,kind,paragraphs) in enumerate(rows(source)):
        x={"id":id,"kind":kind,"n":len(c),"gold":sorted(g),"ranks":rank(q,c,e),"paragraphs":paragraphs}
        (rs if paragraphs==10 else extra).append(x)
        if (i+1)%25==0: print("processed",i+1,flush=True)
    assert len(rs)==199 and len(extra)==1
    ms={k:metrics(rs,k) for k in (3,5,8,12)}
    result={"rows":rs,"out_of_condition":extra,"metrics":ms,"encoded":e.encoded,"at_limit":e.truncated,"seconds":time.monotonic()-start}
    Path(out).write_text(json.dumps(result,indent=2))
    print("summary@8",json.dumps(ms[8],indent=2)); print("encoded",e.encoded,"at_limit",e.truncated,"seconds",result["seconds"])
if __name__=="__main__":main()
