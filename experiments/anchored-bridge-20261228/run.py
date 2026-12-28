"""Frozen benchmark; source strings available to ranker, reference labels only afterwards."""
import argparse,collections,hashlib,json,math,sys,time
from pathlib import Path
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense-bridge-20261228"))
from links import rank,controls,terms
WEIGHTS=(.10,.25,.5,.75,1.0,1.5)
def direct_rrf(r):
    a={k:i+1 for i,k in enumerate(r["lexical"])}; b={k:i+1 for i,k in enumerate(r["dense"])}
    return sorted(a,key=lambda k:(-(1/(10+a[k])+1/(10+b[k])),a[k]))
def data(raw,dev):
    allrows=pq.read_table(raw).to_pylist(); all_by={r["id"]:r for r in allrows}
    assert len(allrows)==len(all_by)
    for x in dev["rows"]:
        assert x["id"] in all_by
    return all_by
def input_row(r):
    titles=r["context"]["title"];ss=r["context"]["sentences"]
    assert len(titles)==len(set(titles))==len(ss)==10
    c={}; refs={}
    for title,sents in zip(titles,ss):
        for i,s in enumerate(sents):
            k=f"s{len(c)}"; c[k]=(title,s.strip());refs[(title,i)]=k
    # gold never enters rank()
    sf=r["supporting_facts"]; gold={refs[(t,i)] for t,i in zip(sf["title"],sf["sent_id"])}
    assert len(gold)==len(sf["title"]) and gold
    return r["question"],c,gold
def score(rows,method):
    hit=[len(set(x["gold"])&set(x["methods"][method][:8])) for x in rows]
    return {"full":sum(h==len(x["gold"]) for x,h in zip(rows,hit)),"n":len(rows),"recall":sum(h/len(x["gold"]) for x,h in zip(rows,hit))/len(rows),"leaf_hits":sum(hit)}
def paired(rows,a,b):
    f=lambda x,m:set(x["gold"])<=set(x["methods"][m][:8])
    up=sum(f(x,b) and not f(x,a) for x in rows); down=sum(f(x,a) and not f(x,b) for x in rows)
    d=up+down
    return {"gain":up,"loss":down,"p":min(1,2*sum(math.comb(d,i) for i in range(min(up,down)+1))/2**d) if d else 1}
def dev_variants(q,c,base):
    methods={};links={}
    for w in WEIGHTS:
        for residual in (False,True):
            name=f"link-{w:g}-"+("residual" if residual else "plain")
            methods[name],links[name],_=rank(q,c,base,w,residual)
        name=f"diversity-{w:g}";methods[name],_,_=rank(q,c,base,w,diversity=True)
    return methods
def run_dev(raw,old,out):
    old=json.loads(Path(old).read_text()); by=data(raw,old); rs=[]
    for x in old["rows"]:
        r=by[x["id"]]; q,c,g=input_row(r); assert sorted(g)==x["gold"] and len(c)==x["n"]
        base=direct_rrf(x["ranks"])
        a=dev_variants(q,c,base);a.update({"direct_rrf":base,"hybrid":x["ranks"]["hybrid"]})
        rs.append({"id":r["id"],"kind":r["type"],"gold":sorted(g),"methods":a})
    ss={m:score(rs,m) for m in rs[0]["methods"]}
    for m in sorted(ss,key=lambda m:(-ss[m]["full"],-ss[m]["recall"],m)):print(m,ss[m])
    select=lambda pref:min((m for m in ss if m.startswith(pref)),key=lambda m:(-ss[m]["full"],-ss[m]["recall"],float(m.split("-")[1]),m))
    choice={"link":select("link-"),"diversity":select("diversity-")}
    print("choice",choice)
    Path(out).write_text(json.dumps({"rows":rs,"summary":ss,"choice":choice},indent=2))
def fresh_sample(by,old):
    excluded={x["id"] for x in old["rows"]+old.get("out_of_condition",[])}
    for kind in ("bridge","comparison"):
        valid=[x for id,x in by.items() if id not in excluded and x["type"]==kind and len(x["context"]["title"])==len(set(x["context"]["title"]))==len(x["context"]["sentences"])==10]
        chosen=sorted(valid,key=lambda x:hashlib.sha256(("RIE-ANCHORED-20261228:"+x["id"]).encode()).hexdigest())[:100]
        assert len(chosen)==100
        yield from chosen
def run_test(raw,old,model,choicefile,out,limit=None):
    from eval import Embed,rank as dense_rank
    old=json.loads(Path(old).read_text());by=data(raw,old); choice=json.loads(Path(choicefile).read_text())
    w=float(choice["link"].split("-")[1]);residual=choice["link"].endswith("-residual")
    dw=float(choice["diversity"].split("-")[1])
    enc=Embed(model);rs=[]
    for i,r in enumerate(fresh_sample(by,old)):
        q,c,g=input_row(r)
        # Exact same text input convention as previous E5 benchmark.
        ds={k:title+": "+s for k,(title,s) in c.items()}
        rr=dense_rank(q,ds,enc);base=direct_rrf(rr)
        new,trace,n=rank(q,c,base,w,residual)
        place,ptrace,pn=rank(q,c,base,w,residual,placebo=True)
        div,_,_=rank(q,c,base,dw,diversity=True)
        # Negative control: candidate order reversal; no answer or reference labels.
        if i<20:
            assert (new,trace,n)==rank(q,dict(reversed(list(c.items()))),base,w,residual)
        for t in trace:
            src,tgt=t["source"],t["target"];a,b=t["witness_start"],t["witness_end"]
            assert src in new[:8] and tgt in new[:8] and 0<=a<b<=len(c[src][1]) and c[tgt][0]==t["target_title"]
        methods={"lexical":rr["lexical"],"hybrid":rr["hybrid"],"direct_rrf":base,"link":new,"placebo":place,"diversity":div}
        gt={k:c[k][0] for k in g}
        # Anchor and target reference status are diagnostic only.
        trace_audit=[{"source_ref":t["source"] in g,"target_ref":t["target"] in g,"same_source":c[t["source"]][0]==c[t["target"]][0]} for t in trace]
        rs.append({"id":r["id"],"kind":r["type"],"gold":sorted(g),"n":len(c),"methods":methods,"trace":trace,"trace_audit":trace_audit,"edges":n,"placebo_edges":pn,"gold_titles":len(set(gt.values())),"zero_overlap_gold":[k for k in g if not (terms(q)&terms(" ".join(c[k]))) ]})
        if (i+1)%25==0:print("processed",i+1,flush=True)
        if limit and i+1==limit:break
    assert len(rs)==(limit or 200)
    Path(out).write_text(json.dumps({"rows":rs,"encoded":enc.encoded,"at_limit":enc.truncated,"choice":choice},indent=2))
    report(rs)
def report(rs):
    for group in ("all","bridge","comparison"):
        rows=[x for x in rs if group=="all" or x["kind"]==group]
        print(group, {m:score(rows,m) for m in rows[0]["methods"]})
        for comp in ("direct_rrf","hybrid","diversity","placebo"):print(comp,"to link",paired(rows,comp,"link"))
    print("anchors cases",sum(x["edges"]>0 for x in rs),"trace cases",sum(bool(x["trace"]) for x in rs),"trace edges",sum(len(x["trace"]) for x in rs),"both annotated",sum(a["source_ref"] and a["target_ref"] for x in rs for a in x["trace_audit"]))
    print("zero word overlap",sum(len(x["zero_overlap_gold"]) for x in rs),{m:sum(len(set(x["zero_overlap_gold"])&set(x["methods"][m][:8])) for x in rs) for m in rs[0]["methods"]})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["dev","test","report"]);p.add_argument("--raw");p.add_argument("--old");p.add_argument("--out",required=True);p.add_argument("--model");p.add_argument("--choice");p.add_argument("--limit",type=int)
    a=p.parse_args()
    if a.mode=="dev":run_dev(a.raw,a.old,a.out)
    elif a.mode=="test":run_test(a.raw,a.old,a.model,a.choice,a.out,a.limit)
    else:report(json.loads(Path(a.out).read_text())["rows"])
