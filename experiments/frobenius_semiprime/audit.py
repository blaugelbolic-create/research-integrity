import numpy as np
import math,json

def sieve(n):
 p=np.ones(n+1,dtype=bool);p[:2]=False
 for q in range(2,math.isqrt(n)+1):
  if p[q]:p[q*q::q]=False
 return p

def run(X, p, ps, R, blocks, a=.26,b=.495):
 qs=ps[(ps>X**a)&(ps<=X**b)]
 n=np.arange((X//6+1)*6,2*X+1,6,dtype=np.int64)
 A=n[p[n-1]]; B=n[p[n+1]]
 pieces=[]
 for q in qs:
  rr=ps[np.searchsorted(ps,(X+1)//q+1):np.searchsorted(ps,(2*X+1)//q,side='right')]
  vals=q*rr-1
  vals=vals[(vals>X)&(vals<=2*X)&(vals%6==0)&(rr>q)]
  pieces.append(vals)
 S=np.concatenate(pieces) if pieces else np.array([],dtype=np.int64)
 assert len(np.unique(S))==len(S) and not p[S+1].any()
 bad=p[S-1];free=S[~bad]; twins=A[p[A+1]]
 def key(v):
  block=np.minimum(((v-X-1)*blocks)//X,blocks-1)
  return block*R+v%R
 def hist(v):
  return np.bincount(key(v),minlength=blocks*R)
 def take(v, limit):
  k=key(v);order=np.argsort(k,kind="stable");k=k[order]
  counts=np.bincount(k,minlength=blocks*R)
  starts=np.cumsum(counts)-counts
  return v[order][np.arange(len(v))-starts[k]<limit[k]]
 hb=hist(B);ht=hist(twins);hf=hist(free)
 # replace only twins or replace all prime labels by semiprime labels
 leftover=int(np.maximum(ht-hf,0).sum()); deficit=int(np.maximum(hb-hf,0).sum())
 limits=np.minimum(ht,hf);added=take(free,limits);removed=take(twins,limits)
 W=np.concatenate([B[~np.isin(B,removed)],added])
 assert len(W)==len(B) and len(np.unique(W))==len(W)
 assert np.array_equal(hist(W),hb) and int(p[W-1].sum())==leftover
 assert not p[added+1].any() and not p[added-1].any()
 return dict(X=X,R=R,blocks=blocks,a=a,b=b,small_factors=len(qs),prime_labels=len(B),twins=len(twins),semiprimes=len(S),semiprime_overlap=int(bad.sum()),free=len(free),unreplaced_twins=leftover,all_prime_labels_deficit=deficit,capacity_ratio=len(free)/len(B))

if __name__=='__main__':
 rows=[]
 for X in (10**5,10**6,10**7):
  p=sieve(2*X+1);ps=np.flatnonzero(p)
  for R,blocks in [(6,1),(30,1),(210,1),(210,4),(2310,4),(2310,16)]:
   rows.append(run(X,p,ps,R,blocks))
  for a in (.4,.45,.48,.49):
   for R in (6,210):
    rows.append(run(X,p,ps,R,1,a,.495))
 print(json.dumps({'scope':'finite actual semiprime replacement values, synthetic prime labels; no twin infinitude claim','asymptotic_constant':math.log((.495/.505)*(.74/.26)),'rows':rows},indent=2))
