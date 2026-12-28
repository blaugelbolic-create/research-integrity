"""Independent output replay against pinned source metadata, no rank tuning."""
import json,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"/"anchored-bridge-20261228"))
from run import data,fresh_sample,input_row,score,paired,report
from links import alias,matches,token_spans
oldpath,rawpath,resultpath=sys.argv[1:]
old=json.loads(Path(oldpath).read_text()); by=data(rawpath,old); expected=list(fresh_sample(by,old))
result=json.loads(Path(resultpath).read_text());rs=result["rows"]
assert len(rs)==len(expected)==200
assert not {x["id"] for x in rs}&{x["id"] for x in old["rows"]+old["out_of_condition"]}
stats=collections.Counter()
for row,r in zip(rs,expected):
    assert row["id"]==r["id"] and row["kind"]==r["type"]
    q,c,g=input_row(r); assert row["n"]==len(c) and set(row["gold"])==g
    for m,rank in row["methods"].items():assert len(rank)==len(c) and set(rank)==set(c)
    new=set(row["methods"]["link"][:8]);base=set(row["methods"]["direct_rrf"][:8]);trace={t["target"]:t for t in row["trace"]}
    gain=(new-base)&g;loss=(base-new)&g
    stats["gold_gain"]+=len(gain);stats["gold_loss"]+=len(loss)
    stats["gain_linked"]+=sum(k in trace for k in gain)
    stats["gain_from_gold_anchor"]+=sum(k in trace and trace[k]["source"] in g for k in gain)
    stats["cases_full_gain"]+=g<=new and not g<=base;stats["cases_full_loss"]+=g<=base and not g<=new
    for t,audit in zip(row["trace"],row["trace_audit"]):
        src,tgt=t["source"],t["target"];a,b=t["witness_start"],t["witness_end"]
        assert src in new and tgt in new and c[src][0]!=c[tgt][0]
        assert c[tgt][0]==t["target_title"]==t["literal_title"]
        assert (a,b) in matches(c[src][1],alias(c[tgt][0]))
        assert audit=={"source_ref":src in g,"target_ref":tgt in g,"same_source":False}
        stats["verified_exact_traces"]+=1
        stats["trace_source_ref"]+=src in g;stats["trace_target_ref"]+=tgt in g;stats["trace_both_ref"]+=src in g and tgt in g
print("independent aligned audit",dict(stats))
report(rs)
