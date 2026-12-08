# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reproduce the locally executed independent certificate mutation reference.
Usage: python certificate_regressions.py holdout-artifact.zip
Checks defined signed Horn semantics, not natural-language translation.
"""
import json,zipfile,collections,hashlib,sys
raw=open(sys.argv[1],"rb").read()
assert hashlib.sha256(raw).hexdigest()=="9084d082896fea7b02a96a85e87916228a56a90f82ab3e216139d7e1d617f0a6"
with zipfile.ZipFile(sys.argv[1]) as z:d=json.loads(z.read("report.json"))
c=collections.Counter()
for x in d["results"]:
    if "packet" not in x:continue
    p=x["packet"]
    facts={r["literal"] for r in p["facts"] if r["status"]=="admitted"}
    rules={r["id"]:r for r in p["rules"] if r["status"]=="admitted"}
    s=set(facts);trace=[]
    while True:
        old=len(s)
        for k,r in rules.items():
            if set(r["if"])<=s and r["then"] not in s:
                trace.append((k,r["then"]));s.add(r["then"])
        if len(s)==old:break
    def validate(t,full=False):
        u=set(facts)
        for i,(k,h) in enumerate(t,1):
            r=rules.get(k)
            if r is None or r["then"]!=h or not set(r["if"])<=u:return i
            u.add(h)
        if full and any(set(r["if"])<=u and r["then"] not in u for r in rules.values()):return len(t)+1
        return 0
    q=p["targets"][0];neg=q[1:] if q.startswith("!") else "!"+q
    pred="True" if q in s else "False" if neg in s else "Unknown"
    assert pred==x["gold"] and validate(trace,True)==0
    c["complete_valid"]+=1
    for i,(k,h) in enumerate(trace):
        for other,r in rules.items():
            if r["then"]!=h:
                t=trace[:];t[i]=(other,h)
                assert validate(t,True)==i+1
                c["same_conclusion_wrong_rule"]+=1
        t=trace[:];t[i]=("not_a_rule",h)
        assert validate(t,True)==i+1
        c["nonexistent_rule"]+=1
    if trace:
        assert validate(trace[:-1],True)==len(trace)
        c["incomplete_closure"]+=1
        assert validate(trace[:-1],False)==0
        c["valid_partial_trace"]+=1
    for i in range(len(trace)-1):
        t=trace[:];t[i],t[i+1]=t[i+1],t[i]
        if trace[i][1] in rules[trace[i+1][0]]["if"]:
            assert validate(t)==i+1
            c["dependent_steps_swapped"]+=1
        else:
            assert validate(t,True)==0
            c["independent_steps_swapped"]+=1
assert dict(c)=={"complete_valid":115,"same_conclusion_wrong_rule":9442,"nonexistent_rule":482,"incomplete_closure":108,"valid_partial_trace":108,"independent_steps_swapped":233,"dependent_steps_swapped":141}
print(json.dumps(dict(c),indent=2))
print("total",sum(c.values()))
