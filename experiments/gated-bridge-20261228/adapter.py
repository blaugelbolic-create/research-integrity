"""Audit-only handling of unscorable gold reference in the frozen 200 sample."""
import json,sys,collections
from pathlib import Path
import gate
import run

def valid_sample(by,old):
    full=list(gate.fresh_sample(by,old))
    assert len(full)==200
    invalid=[]
    for r in full:
        try:run.input_row(r)
        except KeyError as e:
            assert r["id"]=="5ae61bfd5542992663a4f261" and r["type"]=="bridge" and e.args==(('Jimmy Butler (basketball)',902),)
            invalid.append({"id":r["id"],"kind":r["type"],"reason":"gold sentence index outside provided source"})
            continue
        yield r
    assert len(invalid)==1
    print("UNSCORABLE",invalid,flush=True)

def audit(raw,oldpath,out):
    old=json.loads(Path(oldpath).read_text()); by=run.data(raw,old); expected=list(valid_sample(by,old))
    result=json.loads(Path(out).read_text()); rs=result["rows"]
    assert len(rs)==len(expected)==199 and collections.Counter(x["kind"] for x in rs)=={"bridge":99,"comparison":100}
    cnt=collections.defaultdict(collections.Counter)
    for x,r in zip(rs,expected):
        q,c,g=run.input_row(r)
        assert x["id"]==r["id"] and set(x["gold"])==g and x["n"]==len(c)
        n=gate.named_count(q,c);x["named_count"]=n
        x["methods"]["gated"]=x["methods"]["direct_rrf"] if n>=2 else x["methods"]["link"]
        b=g<=set(x["methods"]["direct_rrf"][:8]); f=g<=set(x["methods"]["link"][:8]);z=g<=set(x["methods"]["gated"][:8])
        s=cnt[(x["kind"],min(n,2))];s["n"]+=1;s["ungated_gain"]+=f and not b;s["ungated_loss"]+=b and not f;s["gate_gain"]+=z and not b;s["gate_loss"]+=b and not z
    print("GATE_COUNTS",dict(cnt))
    for group in ("all","bridge","comparison"):
        rows=[x for x in rs if group=="all" or x["kind"]==group]
        print(group, {m:run.score(rows,m) for m in ("direct_rrf","hybrid","link","gated","placebo","diversity")})
        for comp in ("direct_rrf","hybrid","link","placebo","diversity"): print(comp,"to gated",run.paired(rows,comp,"gated"))
    result["unscorable"]=[{"id":"5ae61bfd5542992663a4f261","kind":"bridge","reason":"gold index 902 outside provided source"}]
    Path(out).write_text(json.dumps(result,indent=2))
if __name__=="__main__":
    raw,old,model,choice,out=sys.argv[1:]
    gate.exclusion(raw,old,out+".exclude.json")
    # Explicitly keep all 200 chosen IDs; only the one impossible-to-score
    # row is excluded from numerical comparisons. No replacement.
    o=json.loads(Path(out+".exclude.json").read_text());by=run.data(raw,o);assert len(list(valid_sample(by,o)))==199
    run.fresh_sample=valid_sample
    run.run_test(raw,out+".exclude.json",model,choice,out,limit=199)
    audit(raw,out+".exclude.json",out)
