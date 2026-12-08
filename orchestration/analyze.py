"""Reuse original Lophius results and distinguish model failure from output parsing."""
import pathlib, json, re, statistics
paths=sorted(pathlib.Path("inputs").rglob("report.json"))
assert len(paths)==2,paths
reports=[]
for f in paths:
    d=json.loads(f.read_text()); cases={x["id"]:x for x in d["cases"]}
    # Independent graph traversal oracle; check earlier benchmark truth labels.
    for c in cases.values():
        adj={v:[] for v in "ABCDEF"}
        for a,b in c["edges"]:adj[a].append(b)
        stack=[c["target"]];seen=set()
        while stack:
            a=stack.pop()
            if a in seen:continue
            seen.add(a);stack.extend(adj[a])
        assert sorted(seen)==c["expected"],c["id"]
    rows=d["rows"];assert len(rows)==64 and len({(r["case"],r["arm"]) for r in rows})==64
    for r in rows:
        expected=set(cases[r["case"]]["expected"])
        assert set(r["expected"])==expected
        assert r["exact"]==(r["format_ok"] and set(r["predicted"])==expected)
    results=[]
    for arm in sorted({r["arm"] for r in rows}):
        rr=[r for r in rows if r["arm"]==arm]
        valid=[r for r in rr if r["format_ok"]]
        # Only salvage unambiguous single-letter lists with alternate separators, never prose.
        recovered=0
        for r in rr:
            if r["format_ok"]:continue
            s=r["raw"].strip().strip("[]()").strip()
            if re.fullmatch(r"[A-F](?:[;,\s]+[A-F])*[.]?",s):
                recovered+=set(re.findall("[A-F]",s))==set(r["expected"])
        results.append({"arm":arm,"n":len(rr),"exact":sum(r["exact"] for r in rr),"invalid_format":len(rr)-len(valid),"logical_errors_among_valid":sum(not r["exact"] for r in valid),"unambiguous_format_salvage":recovered,"missed_nodes_valid_only":sum(len(r["missed"]) for r in valid),"tokens":sum(r["input_tokens"]+r["output_tokens"] for r in rr)})
    reports.append({"model":d["model"],"revision":d["revision"],"oracle_cases":len(cases),"oracle_exact":len(cases),"results":results})
out={"models":reports,"decision":"Use deterministic dependency closure once edges are established. Reserve Lophius inference for evidence interpretation and ambiguous or novel relations. Do not select a prompt arm on exact-match accuracy alone; inspect format and logical errors separately.","limitation":"Synthetic graph traversal oracle, not automated discovery of the real graph or proof validity."}
pathlib.Path("decision.json").write_text(json.dumps(out,indent=2))
print(json.dumps(out))
