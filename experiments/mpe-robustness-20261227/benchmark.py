"""RIE: prespecified Multiple-Premise Entailment generalization and sensitivity.
Original author repository pinned; no private data, text never written to result artifacts.
No training, calibration, or tuning on the test set. CPU only.
"""
import csv, collections, hashlib, json, os, platform, re, time
from pathlib import Path
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, AutoConfig

DATA_REV="7064edb6e942781cc5b757b8ddc4c54d6b862190"
MODELS={
 "q8":("Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7","0864ced79bf1ef851bfaf9dd9de0aa54d735d9d0","onnx/model_quantized.onnx",None),
 "fp32":("Xenova/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7","0864ced79bf1ef851bfaf9dd9de0aa54d735d9d0","onnx/model.onnx",None),
 "minilm":("MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli","0a71e92a985b6e1ad1828cf67ce9c459639c1dca","onnx/model.onnx","onnx"),
 "large_q8":("Xenova/DeBERTa-v3-large-mnli-fever-anli-ling-wanli","1071affce7f5799df47ca5727e7e683fa833349c","onnx/model_quantized.onnx",None),
}
CLASSES=("entailment","neutral","contradiction")
HEADER=["premise1","premise2","premise3","premise4","hypothesis","gold_label"]
N=60
def hashtext(s):return hashlib.sha256(s.encode("utf-8")).hexdigest()
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(2**20),b""):h.update(b)
 return h.hexdigest()
def locate():
 candidates=[]
 for p in Path("mpe_original").rglob("*"):
  if not p.is_file() or "test" not in p.name.lower() or p.suffix.lower() not in {".txt",".tsv",".csv"}:continue
  try:
   with p.open(encoding="utf-8-sig",newline="") as f:header=next(csv.reader(f,delimiter="\t"))
   if set(HEADER)<=set(header):candidates.append(p)
  except (UnicodeError,StopIteration):pass
 assert len(candidates)==1,(str(candidates),"Expected exactly one author test file with the specified schema.")
 return candidates[0]
def caption(s):
 # Author premise fields have an image/caption identifier followed by '/'. Remove
 # ONLY the leading identifier, preserve the complete caption including later slashes.
 prefix,sep,body=s.partition("/")
 if sep and prefix and not re.search(r"\s",prefix) and re.search(r"\d",prefix):
  assert body.strip()
  return body.strip(),True
 return s.strip(),False
def read_rows(p):
 with p.open(encoding="utf-8-sig",newline="") as f:raw=list(csv.DictReader(f,delimiter="\t"))
 assert len(raw)==1000,("author test split count",len(raw))
 rows=[];skips=collections.Counter();prefix_counts=collections.Counter()
 for i,r in enumerate(raw):
  if None in r or any(r.get(k) is None for k in HEADER):skips["malformed"]+=1;continue
  gold=r["gold_label"].strip().lower()
  if gold not in CLASSES:skips["unknown_gold"]+=1;continue
  ps,meta=zip(*(caption(r[f"premise{j}"]) for j in range(1,5)))
  prefix_counts.update(str(x) for x in meta)
  h=r["hypothesis"].strip()
  if not h or not all(ps):skips["empty"]+=1;continue
  votes=None
  try:votes={c:int(r[f"{c}_judgments"]) for c in CLASSES}
  except (KeyError,TypeError,ValueError):pass
  agrees=(votes[gold]==max(votes.values()) and list(votes.values()).count(max(votes.values()))==1) if votes else None
  rows.append({"row":i,"gold":gold,"premises":ps,"h":h,"votes":votes,"majority_agrees":agrees})
 # Prefix processing must be uniform. No accidental mix of raw identifiers and captions.
 assert len(prefix_counts)==1,prefix_counts
 return rows,{"raw":len(raw),"eligible":len(rows),"skipped":dict(skips),"caption_prefix_removed":dict(prefix_counts),
 "label_counts":dict(collections.Counter(r["gold"] for r in rows)),
 "vote_agreement":dict(collections.Counter(str(r["majority_agrees"]) for r in rows))}
def choose(rows):
 selected=[]
 for c in CLASSES:
  rs=[r for r in rows if r["gold"]==c]
  assert len(rs)>=N,(c,len(rs))
  selected+=sorted(rs,key=lambda r:hashtext("RIE-MPE-holdout-20261227:"+str(r["row"])))[:N]
 return sorted(selected,key=lambda r:r["row"])
def entries(p):
 yield "full",p
 yield "reverse",p[::-1]
 for i in range(4):yield "single"+str(i+1),(p[i],)
 for i in range(4):yield "leave"+str(i+1),p[:i]+p[i+1:]
def score(rs,field):
 return {"n":len(rs),"measured":sum(x["state"]=="measured" for x in rs),
 "correct":sum(x[field]==x["gold"] for x in rs),
 "wrong":sum(x[field] not in ("open",x["gold"]) for x in rs),
 "open":sum(x[field]=="open" for x in rs)}
def main():
 p=locate();rows,audit=read_rows(p);sel=choose(rows)
 print("DATA",p.relative_to("mpe_original"),sha(p),json.dumps(audit),flush=True)
 kind=os.environ["RIE_VARIANT"];model,rev,weight,subfolder=MODELS[kind]
 mp=hf_hub_download(model,weight,revision=rev)
 sha_model=sha(mp)
 required={"q8":"ccb655bf617edf1d3b0ccdc5b4576a4322e28cee5ce9ab8cd21af4b1f13e6836","fp32":"425210a8a917c6a5e7c5b6b33d0f942d5137a634755e0f916d822ba894163794","minilm":"79f8cda2b1230585a95ea0514a6f1bd21c5c986ba0529bb3261213a3e195fa6e"}
 if kind in required:assert required[kind]==sha_model,(kind,sha_model)
 opts={"revision":rev,"trust_remote_code":False}
 if subfolder:opts["subfolder"]=subfolder
 tok=AutoTokenizer.from_pretrained(model,**opts);cfg=AutoConfig.from_pretrained(model,**opts)
 labels=[str(cfg.id2label[i]).lower() for i in range(3)];assert set(labels)==set(CLASSES),labels
 opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
 sess=ort.InferenceSession(mp,sess_options=opt,providers=["CPUExecutionProvider"])
 records=[];times=[]
 for j,r in enumerate(sel):
  h=r["h"]
  refs=[hashtext(t) for t in r["premises"]]
  for mode,pp in entries(r["premises"]):
   premise="\n".join(pp)
   z={"row":r["row"],"gold":r["gold"],"votes":r["votes"],"majority_agrees":r["majority_agrees"],"mode":mode,"premise_hashes":refs,"premise_sha256":hashtext(premise),"hypothesis_sha256":hashtext(h)}
   enc=tok(premise,h,return_tensors="np",truncation=False)
   length=int(enc["input_ids"].shape[-1]);z["tokens"]=length
   if length>512:
    records.append(dict(z,state="overlength",argmax="open",decision="open"));continue
   inputs={}
   for spec in sess.get_inputs():
    if spec.name in enc:inputs[spec.name]=enc[spec.name].astype(np.int64)
    elif spec.name=="token_type_ids":inputs[spec.name]=np.zeros_like(enc["input_ids"],dtype=np.int64)
    else:raise ValueError(spec.name)
   start=time.perf_counter();logits=sess.run(None,inputs)[0][0].astype(np.float64);times.append(time.perf_counter()-start)
   assert len(logits)==3 and np.isfinite(logits).all()
   exp=np.exp(logits-max(logits));scores=exp/exp.sum();order=np.argsort(scores)[::-1];top=int(order[0])
   records.append(dict(z,state="measured",scores=dict(zip(labels,map(float,scores))),argmax=labels[top],
     decision=labels[top] if scores[top]>=.80 and scores[top]-scores[order[1]]>=.15 else "open"))
  if (j+1)%30==0:print("completed rows",j+1,flush=True)
 assert len(records)==N*3*10
 full=[r for r in records if r["mode"]=="full"];reverse=[r for r in records if r["mode"]=="reverse"]
 by={(r["row"],r["mode"]):r for r in records}
 consensus=[{**r,"decision":r["decision"] if r["decision"]==by[r["row"],"reverse"]["decision"] else "open"} for r in full]
 # Single and ablated results describe prediction sensitivity only; full-case gold is NOT an ablation gold label.
 # Independent-single voting is assessed as an end-to-end predictor of the full case.
 pooled=[]
 for r in full:
  labels_single=[by[r["row"],"single"+str(i)]["decision"] for i in range(1,5)]
  e="entailment" in labels_single;c="contradiction" in labels_single
  pred="open" if e and c else "entailment" if e else "contradiction" if c else "neutral" if all(l=="neutral" for l in labels_single) else "open"
  pooled.append({**r,"decision":pred})
 summary={"full_argmax":score(full,"argmax"),"full_decision":score(full,"decision"),"reverse_decision":score(reverse,"decision"),
 "order_stable_decision":score(consensus,"decision"),"single_pool_predict_full":score(pooled,"decision"),
 "strong_majority_full":score([r for r in full if r["majority_agrees"] and r["votes"][r["gold"]]>=4],"decision"),
 "full_by_gold":{c:score([r for r in full if r["gold"]==c],"decision") for c in CLASSES},
 "full_reverse_top_changes":sum(r["argmax"]!=by[r["row"],"reverse"]["argmax"] for r in full),
 "full_reverse_decision_changes":sum(r["decision"]!=by[r["row"],"reverse"]["decision"] for r in full),
 "leaveout_rows_with_any_decision_change":sum(any(r["decision"]!=by[r["row"],"leave"+str(i)]["decision"] for i in range(1,5)) for r in full),
 "measured":len(times),"median_inference_sec":float(np.median(times)) if times else None}
 out={"model":model,"revision":rev,"weight_file":weight,"model_sha256":sha_model,"variant":kind,"data_revision":DATA_REV,"data_file":str(p.relative_to("mpe_original")),"data_sha256":sha(p),"data_audit":audit,
 "threshold":{"top":.8,"margin":.15},"runtime":{"python":platform.python_version(),"numpy":np.__version__,"ort":ort.__version__},"summary":summary,"records":records}
 Path("rie-mpe-results.json").write_text(json.dumps(out,indent=2));print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
