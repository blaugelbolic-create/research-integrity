"""Refresh scientific context at the newer verified public source.
No model download or Lean rebuild. Exact algebra is a source-derived identity, not a new kernel certificate.
"""
import json,pathlib,re,hashlib,subprocess
root=pathlib.Path("public-lean")
pin="5d67922b20d4c4b4664fbc3f62cf21678a3e0340"
old="58ae95b6f96af6f7955a19b6ef8699cb4f520ec0"
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==pin
receipt=json.loads(pathlib.Path("research-refresh/audit-receipt.json").read_text())
assert receipt["source_revision"]==pin
audit={x["name"]:x["axioms"] for x in receipt["observations"]}
assert all(set(v)<={"propext","Classical.choice","Quot.sound"} for v in audit.values())
spec={
"certified_fact_budget_subtract":"CrystallineDirectCap",
"combined_explicit_star":"CrystallineSplitCombined",
"combined_exact_saving":"CrystallineSplitCombined",
"combinedLengthCost":"CrystallineSplitCombined",
"combinedDivLogCost":"CrystallineSplitComparison",
"combined_divlog_star":"CrystallineSplitComparison",
"combined_divlog_window":"CrystallineSplitComparison",
"joint_split_explicit_star":"CrystallineSplitMain",
"provider_explicit_star":"CrystallineSplitProvider",
"provider_explicit_star_depth":"CrystallineSplitDepthProvider",
"splitDepthIndexCap_bound":"CrystallineSplitDepthProvider",
"split_depth_local_provider":"CrystallineSplitDepthProvider",
"splitDepthIndexCap":"CrystallineSplitDepthProvider",
"chainNorm_linear_candidate":"CrystallineSplitNorm",
"comparison_divlog":"CrystallineSplitComparison",
"Data.exists_indexDvd_Bmu_divisible_geometric":"CrystallineSplitGeometricWitness",
"Data.IsGoodDatum.gaugeLe_geometric_marked":"CrystallineSplitGeometricWitness",
"Data.IsGoodDatum.gaugeLe_geometric_empty":"CrystallineSplitGeometricWitness",
"splitGeometricGaugeLoss":"CrystallineSplitGeometricWitness",
"splitGeometricMarkedCost":"CrystallineSplitGeometricLocal",
"splitGeometricEmptyCost":"CrystallineSplitGeometricLocal",
"splitGeometric_marked_exponent":"CrystallineSplitGeometricLocal",
"splitGeometric_empty_exponent":"CrystallineSplitGeometricLocal",
"geometricGauge_zero_off_support":"CrystallineSplitGeometricProvider",
"geometricGaugeCap":"CrystallineSplitGeometricProvider",
"geometricGaugeCap_bound":"CrystallineSplitGeometricProvider",
"geometricDepthDivLogCost":"CrystallineSplitGeometricProvider",
"geometric_depth_local_provider":"CrystallineSplitGeometricProvider",
"geometric_depth_divlog_star":"CrystallineSplitGeometricProvider",
"geometric_depth_divlog_window":"CrystallineSplitGeometricProvider",
}
declre=r"(?m)^[ \t]*(?:(?:private|protected|noncomputable|unsafe|local|partial)[ \t]+)*(?:theorem|lemma|def|abbrev|opaque)[ \t]+"
def extract(s,name):
    m=re.search(declre+re.escape(name)+r"(?![\w.'])",s)
    assert m,name
    end=re.search(declre+r"|(?m:^end\b|^set_option\b|^/--|^variable\b)",s[m.end():])
    stop=m.end()+end.start() if end else len(s)
    block=s[m.start():stop].strip()
    first=s[:m.start()].count("\n")+1
    return block,[first,first+block.count("\n")]
declarations={}
for name,module in spec.items():
    path=pathlib.Path("extensions")/(module+".lean")
    blob=(root/path).read_bytes()
    src,lines=extract(blob.decode(),name)
    qualified=name if name.startswith("Data.") else ("Data."+name if module in ["CrystallineSplitGeometricLocal","CrystallineSplitGeometricWitness"] else "SharpCrystalline."+name)
    declarations[name]={"module":module,"path":str(path),"lines":lines,"source":src,"sha256":hashlib.sha256(blob).hexdigest(),"url":f"https://github.com/blaugelbolic-create/crystalline-lean-public-ci/blob/{pin}/{path}#L{lines[0]}-L{lines[1]}","axiom_report":audit.get(qualified)}
# Previous evidence is preserved, not re-labelled as a new audit.
prior=json.loads(next(pathlib.Path("inputs").rglob("verified-reference-seed.json")).read_text())
assert prior["revision"]==old
regression=[]
for name,entry in prior["declarations"].items():
    original=subprocess.check_output(["git","-C",str(root),"show",old+":"+entry["path"]])
    assert hashlib.sha256(original).hexdigest()==entry["sha256"]
    now=declarations[name]
    old_source=extract(original.decode(),name)[0]
    regression.append({"name":name,"source_unchanged":old_source==now["source"],"old_url":entry["url"],"new_url":now["url"]})
# Source references only; no claim that this is a full kernel dependency graph.
pairs=[
("certified_fact_budget_subtract","combined_explicit_star"),
("combined_explicit_star","combined_divlog_star"),
("combined_divlog_star","combined_divlog_window"),
("certified_fact_budget_subtract","provider_explicit_star"),
("provider_explicit_star","geometric_depth_divlog_star"),
("geometric_depth_local_provider","geometric_depth_divlog_star"),
("geometricGauge_zero_off_support","geometric_depth_divlog_star"),
("geometricGaugeCap_bound","geometric_depth_divlog_star"),
("splitDepthIndexCap_bound","geometric_depth_divlog_star"),
("chainNorm_linear_candidate","geometric_depth_divlog_star"),
("comparison_divlog","geometric_depth_divlog_star"),
("geometric_depth_divlog_star","geometric_depth_divlog_window"),
("Data.exists_indexDvd_Bmu_divisible_geometric","geometric_depth_local_provider"),
("split_depth_local_provider","geometric_depth_local_provider"),
("splitGeometric_marked_exponent","Data.IsGoodDatum.gaugeLe_geometric_marked"),
("splitGeometric_empty_exponent","Data.IsGoodDatum.gaugeLe_geometric_empty"),
("Data.IsGoodDatum.gaugeLe_geometric_marked","Data.exists_indexDvd_Bmu_divisible_geometric"),
("Data.IsGoodDatum.gaugeLe_geometric_empty","Data.exists_indexDvd_Bmu_divisible_geometric"),
]
edges=[]
for a,b in pairs:
    d=declarations[b]; short=a.split(".")[-1]
    matches=[d["lines"][0]+i for i,l in enumerate(d["source"].splitlines()) if re.search(r"(?<![\w'])"+re.escape(short)+r"(?![\w'])",l)]
    assert matches,(a,b)
    edges.append({"supplier":a,"consumer":b,"lines":matches,"status":"explicit source reference"})
# Verify the exact shared-cost structure before deriving the cancellation.
norm=lambda x:re.sub(r"\s+","",x)
body=lambda name:norm(declarations[name]["source"].split(":=",1)[1])
assert body("combinedLengthCost")=="C+Ls+Ll+2*KA+D.x^99"
a=body("combinedDivLogCost")
g=body("geometricDepthDivLogCost")
assert a.replace("A.sum","E.sum").replace("(splitGaugeCapD)","(geometricGaugeCapD)").replace("*splitIndexCapD","*splitDepthIndexCapD")==g,(a,g)
for name in ["geometric_depth_divlog_star","geometric_depth_divlog_window","geometric_depth_local_provider"]:
    assert declarations[name]["axiom_report"] is not None,name
def closure(seed):
    out={seed}
    while True:
        new=out|{e["consumer"] for e in edges if e["supplier"] in out}
        if new==out:return sorted(out)
        out=new
comparison={
"identity":"combinedDivLogCost(D,E) - geometricDepthDivLogCost(D,E) = 2*(splitGaugeCap(D)-geometricGaugeCap(D)) + 10*log(1+b^2)*(splitIndexCap(D)-splitDepthIndexCap(D))",
"status":"Exact source-derived algebraic identity from the displayed definitions; not independently Lean-elaborated as a new theorem.",
"ordering":"The new bound is no larger iff the displayed weighted sum is nonnegative. Componentwise cap domination is sufficient, not necessary.",
"countermodels":[{"gauge_difference":-1,"index_difference":0,"log_factor":1,"saving":-2},{"gauge_difference":-1,"index_difference":1,"log_factor":1,"saving":8}],
"countermodel_scope":"Abstract real cap differences only, not constructed instances of Data P. They falsify an algebra-only inference of monotonicity.",
"open":"Prove actual cap comparison or uniform weighted sum bounds on admissible D; the analytic window w and hT are still explicit obligations. Do not equate finite source theorem with an asymptotic GRH result."
}
out=pathlib.Path("refresh-output");out.mkdir(exist_ok=True)
report={"revision":pin,"audit_receipt":receipt,"prior_revision":old,"regression":regression,"declarations":declarations,"edges":edges,"impact":{k:closure(k) for k in declarations},"cost_comparison":comparison,"scope":"Selected actual source references and previous kernel audit observations. No complete proof-term dependency export, no new model inference, no new kernel build."}
(out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
summary={"revision":pin,"audit_observations":len(audit),"selected_declarations":len(declarations),"source_edges":len(edges),"prior_unchanged":sum(r["source_unchanged"] for r in regression),"prior_count":len(regression),"cost_comparison":comparison,"central_impact":closure("Data.exists_indexDvd_Bmu_divisible_geometric")}
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False))
