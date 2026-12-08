"""Cross-model paired analysis; no claims of statistical independence or efficacy."""
import pathlib,json,statistics,math
files=list(pathlib.Path("inputs").rglob("paired.json"))
assert len(files)==3, f"Expected 3 model results, found {len(files)}"
summary=[]
for file in files:
    d=json.loads(file.read_text()); rs=d["records"]
    assert len(rs)==64
    by={(r["arm"],r["case"]):r for r in rs}
    assert len(by)==64
    cases={r["case"] for r in rs};assert len(cases)==16
    for arm in sorted({r["arm"] for r in rs}):
        rows=[by[(arm,c)] for c in sorted(cases)]
        base=[by[("baseline",c)] for c in sorted(cases)]
        gains=sum(not b["correct"] and r["correct"] for b,r in zip(base,rows))
        losses=sum(b["correct"] and not r["correct"] for b,r in zip(base,rows))
        n=gains+losses
        p=min(1.,2*sum(math.comb(n,k) for k in range(min(gains,losses)+1))/2**n) if n else 1.
        consistent=sum(by[(arm,c[:-2]+"yes")]["correct"] and by[(arm,c)]["correct"] for c in cases if c.endswith("-no"))
        summary.append({"model":d["model"],"revision":d["revision"],"arm":arm,"correct":sum(r["correct"] for r in rows),"n":len(rows),"both_polarities_correct":consistent,"gains":gains,"losses":losses,"exploratory_exact_mcnemar_p":p,"input_tokens":sum(r["input_tokens"] for r in rows),"output_tokens":sum(r["output_tokens"] for r in rows),"mean_entropy":statistics.mean(r["mean_entropy"] for r in rows)})
# Independent reviewer must examine justifications, not just first words.
pathlib.Path("summary.json").write_text(json.dumps({"results":summary,"limitations":"Paired questions within a family are dependent; p-values exploratory and unadjusted; no generalization to ChatGPT; blind justification review pending."},indent=2))
for r in summary: print(json.dumps(r))
