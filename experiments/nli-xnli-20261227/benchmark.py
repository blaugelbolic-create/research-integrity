"""Frozen 600-pair German/English XNLI test of RIE's exact q8 ONNX model.
Public dataset, no user data, no training or threshold tuning.
"""
import collections, hashlib, json, os, platform
from pathlib import Path
import numpy as np
import onnxruntime as ort
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, AutoConfig
MODEL="Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
REV="0864ced79bf1ef851bfaf9dd9de0aa54d735d9d0"
DATA="facebook/xnli"
DREV="b8dd5d7af51114dbda02c0e3f6133f332186418e"
CLASSES=["entailment","neutral","contradiction"]
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(2**20),b""):h.update(b)
 return h.hexdigest()
def selected(rows):
 indices=[]
 for y in range(3):
  eligible=[i for i,r in enumerate(rows) if r["label"]==y]
  assert len(eligible)>=100
  eligible.sort(key=lambda i:hashlib.sha256(f"RIE-XNLI-independent-20261227:{i}".encode()).hexdigest())
  indices.extend(eligible[:100])
 return sorted(indices)
opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
weight=os.environ.get("RIE_WEIGHTS","model.onnx")
assert weight in {"model.onnx","model_int8.onnx"}
mp=hf_hub_download(MODEL,"onnx/"+weight,revision=REV)
tok=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
cfg=AutoConfig.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
labels=[str(cfg.id2label[i]).lower() for i in range(3)];assert set(labels)==set(CLASSES),labels
session=ort.InferenceSession(mp,sess_options=opts,providers=["CPUExecutionProvider"])
res=[];datahash={};chosen=None
for lang in ["de","en"]:
 path=hf_hub_download(DATA,f"{lang}/test-00000-of-00001.parquet",revision=DREV,repo_type="dataset")
 datahash[lang]=sha(path)
 rows=pq.read_table(path).to_pylist();assert len(rows)==5010
 indices=selected(rows)
 if chosen is None:chosen=indices
 else:assert chosen==indices
 for i in indices:
  x=rows[i];gold=CLASSES[x["label"]]
  enc=tok(x["premise"],x["hypothesis"],return_tensors="np",truncation=False)
  length=int(enc["input_ids"].shape[-1])
  record={"language":lang,"row":i,"gold":gold,"tokens":length,"premise_sha256":hashlib.sha256(x["premise"].encode()).hexdigest(),"hypothesis_sha256":hashlib.sha256(x["hypothesis"].encode()).hexdigest()}
  if length>512:record.update({"state":"overlength","argmax":"open","conservative":"open"});res.append(record);continue
  inputs={}
  for spec in session.get_inputs():
   if spec.name in enc:inputs[spec.name]=enc[spec.name].astype(np.int64)
   elif spec.name=="token_type_ids":inputs[spec.name]=np.zeros_like(enc["input_ids"],dtype=np.int64)
   else:raise ValueError(spec.name)
  logits=session.run(None,inputs)[0][0].astype(np.float64);assert len(logits)==3 and np.isfinite(logits).all()
  e=np.exp(logits-np.max(logits));scores=e/e.sum();order=np.argsort(scores)[::-1]
  top=int(order[0]);margin=float(scores[top]-scores[order[1]])
  record.update({"state":"measured","scores":dict(zip(labels,map(float,scores))),"argmax":labels[top],"conservative":labels[top] if scores[top]>=.80 and margin>=.15 else "open"})
  res.append(record)
 print(lang,"complete",len([r for r in res if r["language"]==lang]),flush=True)
summary={}
for lang in ["de","en"]:
 rr=[r for r in res if r["language"]==lang]
 summary[lang]={"planned":len(rr),"measured":sum(r["state"]=="measured" for r in rr),"argmax_correct":sum(r["argmax"]==r["gold"] for r in rr),"decisive_correct":sum(r["conservative"]==r["gold"] for r in rr),"decisive_wrong":sum(r["conservative"] not in ["open",r["gold"]] for r in rr),"open":sum(r["conservative"]=="open" for r in rr),"per_gold":{c:dict(collections.Counter(r["conservative"] for r in rr if r["gold"]==c)) for c in CLASSES}}
de={r["row"]:r for r in res if r["language"]=="de"};en={r["row"]:r for r in res if r["language"]=="en"}
summary["cross_language"]={"matched_pairs":len(de),"argmax_agrees":sum(de[i]["argmax"]==en[i]["argmax"] for i in de),"both_correct_decisive":sum(de[i]["conservative"]==de[i]["gold"] and en[i]["conservative"]==en[i]["gold"] for i in de)}
assert len(res)==600
out={"model":MODEL,"revision":REV,"model_sha256":sha(mp),"weight_file":weight,"dataset":DATA,"dataset_revision":DREV,"data_sha256":datahash,"runtime":{"python":platform.python_version(),"numpy":np.__version__,"ort":ort.__version__},"threshold":{"top":0.8,"margin":0.15},"summary":summary,"records":res}
Path("rie-nli-xnli-results.json").write_text(json.dumps(out,indent=2))
print(json.dumps(summary,indent=2))
