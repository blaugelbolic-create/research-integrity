"""Local E5 embedding retrieval, with source-to-source bridges.
Only question/hypothesis and candidate visible source strings enter ranking.
"""
import argparse, collections, hashlib, json, math, sys, time
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"entailment-retrieval-20261228"))
from retrieval import tokens, chars, vecs, dot, load

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def norm(v):
    v=np.asarray(v,dtype=np.float64)
    return (v-v.min())/(v.max()-v.min()) if v.max()>v.min() else np.zeros_like(v)
def cos(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)

class Embed:
    def __init__(self,path):
        self.t=Tokenizer.from_file(str(Path(path)/"tokenizer.json"))
        self.t.enable_truncation(max_length=256)
        self.t.enable_padding()
        o=ort.SessionOptions();o.intra_op_num_threads=4;o.inter_op_num_threads=1
        self.s=ort.InferenceSession(str(Path(path)/"model_quantized.onnx"),sess_options=o,providers=["CPUExecutionProvider"])
        self.cache={};self.truncated=0;self.encoded=0
    def __call__(self, texts):
        new=sorted(set(texts)-self.cache.keys())
        for i in range(0,len(new),48):
            xs=new[i:i+48]; enc=self.t.encode_batch(xs)
            ids=np.array([e.ids for e in enc],np.int64); mask=np.array([e.attention_mask for e in enc],np.int64)
            typ=np.array([e.type_ids for e in enc],np.int64)
            self.truncated+=int(np.sum(mask.sum(1)==256));self.encoded+=len(xs)
            inp={"input_ids":ids,"attention_mask":mask,"token_type_ids":typ}
            out=self.s.run(None,{x.name:inp[x.name] for x in self.s.get_inputs()})[0]
            assert out.ndim==3 and out.shape[:2]==mask.shape
            p=(out*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
            self.cache.update(zip(xs,cos(p).astype(np.float32)))
        return np.stack([self.cache[t] for t in texts])

def rank(q,c,enc):
    ids=sorted(c,key=lambda x:(c[x],x)); texts=[c[k] for k in ids]
    n=len(ids); qv=enc(["query: "+q])[0]; dv=enc(["passage: "+x for x in texts]); raw=dv@qv
    dense=norm(raw)
    w=[tokens(q)]+[tokens(x) for x in texts]
    vw,vc=vecs(w),vecs([chars(x) for x in w])
    lexical=np.array([.65*dot(vw[0],x)+.35*dot(vc[0],y) for x,y in zip(vw[1:],vc[1:])])
    lg=np.array([[0 if i==j else .8*dot(vw[i+1],vw[j+1])+.2*dot(vc[i+1],vc[j+1]) for j in range(n)] for i in range(n)])
    lseed=np.argsort(-lexical,kind="stable")[:5]; old=lexical+.5*np.max(lexical[lseed,None]*lg[lseed],axis=0)
    # Dense bridge similarities centered at min/max of off-diagonal entries.
    gg=dv@dv.T
    mask=~np.eye(n,dtype=bool); dg=np.zeros_like(gg); dg[mask]=norm(gg[mask])
    hybrid=.5*norm(lexical)+.5*dense
    scores={"lexical":lexical,"old_bridge":old,"dense":dense,"hybrid":hybrid}
    for base in ("dense","hybrid"):
        d=scores[base]; seed=np.argsort(-d,kind="stable")[:5]
        for graph,g in (("dense",dg),("combined",.5*dg+.5*lg)):
            bridge=np.max(d[seed,None]*g[seed],axis=0)
            for weight in (.25,.5,1.):
                scores[f"{base}_{graph}_{weight:g}"]=d+weight*bridge
    # Fixed reciprocal rank fusion as additional comparator: equal weights.
    ranks=[np.argsort(np.argsort(-v,kind="stable"),kind="stable")+1 for v in (lexical,dense,old)]
    scores["rrf"]=sum(1/(10+r) for r in ranks)
    return {key:[ids[i] for i in np.argsort(-val,kind="stable")] for key,val in scores.items()}

def hotpot(path):
    import pyarrow.parquet as pq
    allrows=pq.read_table(path).to_pylist(); ids=set()
    by=collections.defaultdict(list)
    for r in allrows:
        id=r["id"];assert id not in ids; ids.add(id)
        by[r["type"]].append(r)
    for kind in ("bridge","comparison"):
        chosen=sorted(by[kind],key=lambda r:hashlib.sha256(("RIE-HOTPOT-20261228:"+r["id"]).encode()).hexdigest())[:100]
        assert len(chosen)==100
        for r in chosen:
            ctx=r["context"]; sf=r["supporting_facts"]
            titles=ctx["title"]; ss=ctx["sentences"]
            assert len(titles)==len(set(titles))==len(ss)==10
            c={}; refs={}
            for title,sents in zip(titles,ss):
                for i,s in enumerate(sents):
                    k=f"s{len(c)}"; c[k]=title+": "+s.strip();refs[(title,i)]=k
            g={refs[(t,i)] for t,i in zip(sf["title"],sf["sent_id"])}
            assert len(g)==len(sf["title"]) and g
            yield r["id"],r["question"],c,g,kind

def evaluate(rows,enc):
    out=[]
    for row in rows:
        id,q,c,g,*rest=row
        ranks=rank(q,c,enc)
        # Compare old lexical ranking against original frozen runner on the same strings.
        out.append({"id":id,"kind":rest[0] if rest else "entailment","n":len(c),"gold":sorted(g),"ranks":ranks})
        if len(out)%25==0: print("processed",len(out),flush=True)
    return out
def metrics(rows,k=8):
    result={}
    for m in rows[0]["ranks"]:
        eligible=[x for x in rows if len(x["gold"])<=k]
        hit=[len(set(x["gold"])&set(x["ranks"][m][:k])) for x in rows]
        result[m]={"full":sum(set(x["gold"])<=set(x["ranks"][m][:k]) for x in eligible),"eligible":len(eligible),"recall":float(np.mean([h/len(x["gold"]) for x,h in zip(rows,hit)])),"precision":float(np.mean([h/min(x["n"],k) for x,h in zip(rows,hit)]))}
    return result
def paired(rows,a,b,k=8):
    ok=lambda x,m:set(x["gold"])<=set(x["ranks"][m][:k])
    e=[x for x in rows if len(x["gold"])<=k]
    up=sum(ok(x,b) and not ok(x,a) for x in e);down=sum(ok(x,a) and not ok(x,b) for x in e);n=up+down
    return {"gains":up,"losses":down,"p":min(1,2*sum(math.comb(n,i) for i in range(min(up,down)+1))/2**n) if n else 1}
def main():
    p=argparse.ArgumentParser();p.add_argument("corpus",choices=["dev","hotpot"]);p.add_argument("source");p.add_argument("model");p.add_argument("output");a=p.parse_args()
    start=time.monotonic();enc=Embed(a.model)
    rows=evaluate(load(a.source) if a.corpus=="dev" else hotpot(a.source),enc)
    assert len(rows)==(187 if a.corpus=="dev" else 200)
    ms={k:metrics(rows,k) for k in (3,5,8,12)}
    out={"rows":rows,"metrics":ms,"encoded":enc.encoded,"at_limit":enc.truncated,"seconds":time.monotonic()-start}
    Path(a.output).write_text(json.dumps(out,indent=2))
    print("summary@8",json.dumps(ms[8],indent=2)); print("encoded",enc.encoded,"at_limit",enc.truncated,"seconds",out["seconds"])
if __name__=="__main__":main()
