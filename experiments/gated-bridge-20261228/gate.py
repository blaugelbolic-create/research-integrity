"""Frozen gate: do not expand when the question already explicitly names >=2 candidate entities.
Validation uses 200 new questions, no earlier tuning IDs.
"""
import json,sys,collections,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"anchored-bridge-20261228"))
from run import data,fresh_sample,input_row,run_test,score,paired
from links import alias,matches

def named_count(q,c):
    titles={t for t,_ in c.values()}
    aa={t:alias(t) for t in titles}; cnt=collections.Counter(a for a in aa.values() if a)
    return sum(bool(a) and cnt[a]==1 and bool(matches(q,a)) for a in aa.values())

def exclusion(raw,oldpath,out):
    old=json.loads(Path(oldpath).read_text()); by=data(raw,old)
    first=list(fresh_sample(by,old)); prior={x["id"] for x in old["rows"]+old["out_of_condition"]}
    assert len(prior)==200 and len(first)==200
    excluded={"rows":[{"id":x["id"]} for x in old["rows"]]+[{"id":r["id"]} for r in first],"out_of_condition":old["out_of_condition"]}
    assert len({x["id"] for x in excluded["rows"]+excluded["out_of_condition"]})==400
    Path(out).write_text(json.dumps(excluded,separators=(',',':'),sort_keys=True))

def audit(raw,oldpath,out):
    old=json.loads(Path(oldpath).read_text()); by=data(raw,old); expected=list(fresh_sample(by,old))
    result=json.loads(Path(out).read_text()); rs=result["rows"]
    assert len(rs)==len(expected)==200
    cnt=collections.defaultdict(collections.Counter)
    for x,r in zip(rs,expected):
        q,c,g=input_row(r)
        assert x["id"]==r["id"] and set(x["gold"])==g and x["n"]==len(c)
        n=named_count(q,c);x["named_count"]=n
        x["methods"]["gated"]=x["methods"]["direct_rrf"] if n>=2 else x["methods"]["link"]
        b=g<=set(x["methods"]["direct_rrf"][:8]); f=g<=set(x["methods"]["link"][:8]);z=g<=set(x["methods"]["gated"][:8])
        s=cnt[(x["kind"],min(n,2))];s["n"]+=1;s["ungated_gain"]+=f and not b;s["ungated_loss"]+=b and not f;s["gate_gain"]+=z and not b;s["gate_loss"]+=b and not z
    print("GATE_COUNTS",dict(cnt))
    for group in ("all","bridge","comparison"):
        rows=[x for x in rs if group=="all" or x["kind"]==group]
        print(group, {m:score(rows,m) for m in ("direct_rrf","hybrid","link","gated","placebo","diversity")})
        for comp in ("direct_rrf","hybrid","link","placebo","diversity"): print(comp,"to gated",paired(rows,comp,"gated"))
    Path(out).write_text(json.dumps(result,indent=2))
if __name__=="__main__":
    raw,old,model,choice,out=sys.argv[1:]
    exclusion(raw,old,out+".exclude.json")
    run_test(raw,out+".exclude.json",model,choice,out)
    audit(raw,out+".exclude.json",out)
