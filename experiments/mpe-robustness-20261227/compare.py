"""Comparisons frozen before inference. No threshold tuning on test cases."""
import collections,json,math
from pathlib import Path
C=("entailment","neutral","contradiction")
variants={}
for f in Path("mpe_artifacts").rglob("rie-mpe-results.json"):
 a=json.loads(f.read_text());name=a["variant"];assert name not in variants
 r={(x["row"],x["mode"]):x for x in a["records"]};assert len(r)==1800
 for x in r.values():
  if x["state"]!="measured":assert x["decision"]==x["argmax"]=="open";continue
  s=x["scores"];assert set(s)==set(C) and abs(sum(s.values())-1)<1e-6
  assert all(math.isfinite(z) and 0<=z<=1 for z in s.values())
  k=sorted(s,key=s.get,reverse=True);assert x["argmax"]==k[0]
  assert x["decision"]==(k[0] if s[k[0]]>=.8 and s[k[0]]-s[k[1]]>=.15 else "open")
 variants[name]=(a,r)
assert variants,"No completed artifacts"
base,br=next(iter(variants.values()))
for name,(a,r) in variants.items():
 assert a["data_revision"]==base["data_revision"] and a["data_sha256"]==base["data_sha256"]
 assert set(r)==set(br)
 for k,x in r.items():
  assert all(x[t]==br[k][t] for t in ("gold","votes","majority_agrees","premise_hashes","premise_sha256","hypothesis_sha256"))
keys=sorted(k for k in br if k[1]=="full")
def score(fn):
 y=collections.Counter()
 for k in keys:
  p=fn(k);g=br[k]["gold"]
  y["correct" if p==g else "open" if p=="open" else "wrong"]+=1
 return dict(y)
out={"available":sorted(variants),"missing":sorted(set(["q8","fp32","minilm","large_q8"])-variants.keys()),"n_full":len(keys),
 "original_results":{n:a["summary"] for n,(a,r) in variants.items()},"ensemble":{},"paired":{}}
for n,(a,r) in variants.items():
 for m,(b,s) in variants.items():
  if n>=m:continue
  out["paired"][n+" vs "+m]={"n":len(keys),"top_agree":sum(r[k]["argmax"]==s[k]["argmax"] for k in keys),
   "both_argmax_wrong":sum(r[k]["argmax"]!=br[k]["gold"] and s[k]["argmax"]!=br[k]["gold"] for k in keys),
   "agree_while_both_wrong":sum(r[k]["argmax"]==s[k]["argmax"]!=br[k]["gold"] for k in keys),
   "left_gain_over_right":sum(r[k]["argmax"]==br[k]["gold"]!=s[k]["argmax"] for k in keys),
   "right_gain_over_left":sum(s[k]["argmax"]==br[k]["gold"]!=r[k]["argmax"] for k in keys)}
if "q8" in variants and "fp32" in variants:
 q=variants["q8"][1];f=variants["fp32"][1]
 out["ensemble"]["prior_candidate_fp32_decision_agrees_q8_argmax"]=score(lambda k:f[k]["decision"] if f[k]["decision"]==q[k]["argmax"] else "open")
 out["ensemble"]["both_models_decisive_agree"]=score(lambda k:f[k]["decision"] if f[k]["decision"]==q[k]["decision"] else "open")
def vote(k):
 counts=collections.Counter(r[k]["argmax"] for _,r in variants.values() if r[k]["argmax"]!="open")
 if not counts:return "open"
 l,n=counts.most_common(1)[0]
 return l if n>len(variants)/2 else "open"
out["ensemble"]["strict_majority_top_of_available_variants"]=score(vote)
out["warning"]="Agreement is not independence. Single and leave-one-out predictions have no independent gold labels in this test. Test domain is image captions, not broad real-world claims."
Path("rie-mpe-comparison.json").write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
