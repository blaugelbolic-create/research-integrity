"""Source-bound evidence extraction from public Lean extensions; not a kernel dependency audit."""
import pathlib, re, json, hashlib, subprocess
root=pathlib.Path("public-lean")
pin="58ae95b6f96af6f7955a19b6ef8699cb4f520ec0"
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==pin
spec={
"certified_fact_budget_subtract":"CrystallineDirectCap",
"combined_explicit_star":"CrystallineSplitCombined",
"combined_exact_saving":"CrystallineSplitCombined",
"combined_divlog_star":"CrystallineSplitComparison",
"combined_divlog_window":"CrystallineSplitComparison",
"joint_split_explicit_star":"CrystallineSplitMain",
}
decls={}
for name,module in spec.items():
    path=pathlib.Path("extensions")/(module+".lean")
    blob=(root/path).read_bytes(); s=blob.decode()
    match=re.search(r"(?m)^theorem "+re.escape(name)+r"\b",s);assert match,name
    end=re.search(r"(?m)^(?:theorem |lemma |def |end |/--)",s[match.end():])
    stop=match.end()+end.start() if end else len(s)
    block=s[match.start():stop].strip()
    l1=s[:match.start()].count("\n")+1;l2=l1+block.count("\n")
    decls[name]={"module":module,"path":str(path),"sha256":hashlib.sha256(blob).hexdigest(),"lines":[l1,l2],"url":f"https://github.com/blaugelbolic-create/crystalline-lean-public-ci/blob/{pin}/{path}#L{l1}-L{l2}","source":block}
edges=[]
for consumer,supplier in [("combined_explicit_star","certified_fact_budget_subtract"),("combined_divlog_star","combined_explicit_star"),("combined_divlog_window","combined_divlog_star")]:
    block=decls[consumer]["source"]
    matches=[i+decls[consumer]["lines"][0] for i,line in enumerate(block.splitlines()) if re.search(r"\b"+supplier+r"\b",line)]
    assert matches,(consumer,supplier)
    edges.append({"supplier":supplier,"consumer":consumer,"kind":"explicit source reference","lines":matches})
def closure(seed):
    out={seed}
    while True:
        new=out|{e["consumer"] for e in edges if e["supplier"] in out}
        if new==out:return sorted(out)
        out=new
assert len(closure("certified_fact_budget_subtract"))==4
packet={"revision":pin,"source_run":47641319826,"declarations":decls,"edges":edges,"impact":{k:closure(k) for k in decls},"scope":"Explicit witnessed source references, a selected subset, not exhaustive Lean kernel dependencies. Earlier CI axiom audit is separate evidence; no new kernel build here.","open_obligations":["The window theorem requires hT and the analytic bound w; neither is discharged by the transfer alone.","Exact cost saving identity does not establish existence of arbitrary improved suppliers.","Compare the full cost asymptotics, including index and length terms, before asserting a global improvement."]}
pathlib.Path("evidence-output").mkdir(exist_ok=True)
pathlib.Path("evidence-output/packet.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2))
for edge in edges: print(json.dumps(edge))
print("Explicitly witnessed impact:",json.dumps(packet["impact"]))
