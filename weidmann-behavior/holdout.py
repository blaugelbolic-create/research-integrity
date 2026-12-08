# SPDX-License-Identifier: AGPL-3.0-or-later
"""Prospective test of the frozen controlled-language compiler; no model inference."""
import collections,hashlib,json,pathlib,random,zipfile,sys
from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq
from verify import audit,regression_checks,compile_theory
from rie.core import analyze
REV="ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd"
FILE="data/test-00000-of-00001-3e27b013c60e12d8.parquet"
with zipfile.ZipFile(sys.argv[1]) as z:
    raw=z.read("benchmark-output/report.json")
old=json.loads(raw)
assert old["data_revision"]==REV
excluded={x["theory_sha256"] for x in old["cases"]}
path=hf_hub_download("tasksource/proofwriter",FILE,repo_type="dataset",revision=REV)
data_sha=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
assert data_sha==old["data_sha256"]
rows=pq.read_table(path,columns=["id","theory","question","answer","maxD","config"]).to_pylist()
groups=collections.defaultdict(list)
for row in rows:
    if "-OWA-" not in row["id"] or row["answer"] not in ("True","False","Unknown"):continue
    if not row["question"] or not row["theory"]:continue
    if hashlib.sha256(row["theory"].encode()).hexdigest() in excluded:continue
    kind="paraphrase" if "NatLang" in row["id"] else "controlled"
    groups[kind,row["answer"]].append(row)
rng=random.Random(8261214);seen=set(excluded);cases=[]
for kind in ("controlled","paraphrase"):
    for label in ("True","False","Unknown"):
        pool=groups[kind,label];rng.shuffle(pool)
        target=40 if kind=="controlled" else 10
        chosen=0
        for row in pool:
            sha=hashlib.sha256(row["theory"].encode()).hexdigest()
            if sha in seen:continue
            seen.add(sha)
            cases.append({"id":f"held-{len(cases):03d}","dataset_id":row["id"],"theory":row["theory"],"question":row["question"],"gold":row["answer"],"kind":kind,"theory_sha256":sha})
            chosen+=1
            if chosen==target:break
        assert chosen==target,(kind,label,chosen)
assert len(cases)==150
# Freeze manifest before calling compiler. No filtering by parse success or outcome.
out=pathlib.Path("holdout-output");out.mkdir(exist_ok=True)
manifest=[{k:c[k] for k in ("id","dataset_id","kind","theory_sha256","gold")} for c in cases]
(out/"manifest.json").write_text(json.dumps(manifest,indent=2))
results=[]
for c in cases:
    try:
        results.extend(audit({"cases":[c]}))
    except (ValueError,RuntimeError,AssertionError) as e:
        # Keep every selected case, including resource limits and unexpected mismatches.
        results.append({"id":c["id"],"status":"ERROR","reason":type(e).__name__+": "+str(e)})
by={r["id"]:r for r in results}
assert len(by)==len(cases)
summary=[]
for kind in ("controlled","paraphrase"):
    rr=[by[c["id"]] for c in cases if c["kind"]==kind]
    summary.append({"kind":kind,"n":len(rr),"covered":sum("match" in x for x in rr),"correct":sum(x.get("match",False) for x in rr),"wrong":sum("match" in x and not x["match"] for x in rr),"excluded_or_error":sum("match" not in x for x in rr)})
for s in summary:print(json.dumps(s))
print(json.dumps({"checks":regression_checks([x for x in results if "packet" in x])}))
(out/"report.json").write_text(json.dumps({"dataset_revision":REV,"dataset_sha256":data_sha,"development_theories_excluded":len(excluded),"compiler_sha256":hashlib.sha256(pathlib.Path(__file__).with_name("verify.py").read_bytes()).hexdigest(),"summary":summary,"results":results,"limits":"Retrospectively developed parser frozen before disjoint theory sampling. Same dataset generator and vocabulary, not external-domain validation. Paraphrases intentionally unsupported. No GPT efficacy claim."},indent=2))
