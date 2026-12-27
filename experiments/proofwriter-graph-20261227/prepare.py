"""Read the pinned structured ProofWriter OWA test mirror, no raw dataset redistribution."""
import json, hashlib, collections
from pathlib import Path
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
REV="9be2d7bac9fe776c2b9155259a907838e90cf559"
DIGEST="03305265ef072de219cb10718366d652734bcd0e5ca615c22d3f6d726246475c"
p=hf_hub_download("rlhf-and-friends/proofwriter","OWA/test.parquet",revision=REV,repo_type="dataset")
assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==DIGEST
rows=pq.read_table(p).to_pylist();assert rows and all(set(["id","depth","family","facts","rules","questions","theory_text"])<=set(r) for r in rows)
groups=collections.defaultdict(list)
for i,r in enumerate(rows):groups[str(r["depth"])+"|"+r["family"]].append((i,r))
selected=[]
for g,items in sorted(groups.items()):
 items.sort(key=lambda ir:hashlib.sha256(("RIE-structured-PW-20261227:"+str(ir[0])+":"+ir[1]["id"]).encode()).hexdigest())
 selected += [{"row":i,**r} for i,r in items[:8]]
Path("pw-input.json").write_text(json.dumps({"revision":REV,"data_sha256":DIGEST,"total_theories":len(rows),"groups":{k:len(v) for k,v in groups.items()},"selected":selected}))
print(json.dumps({"total_theories":len(rows),"selected_theories":len(selected),"selected_questions":sum(len(r["questions"]) for r in selected),"groups":{k:len(v) for k,v in groups.items()}}))
