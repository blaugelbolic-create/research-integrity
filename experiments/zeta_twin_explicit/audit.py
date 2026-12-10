"""Reconstruct Mangoldt values at isolated integers from zeta zeros.
No RH assumption on the full infinite spectrum; the finite input is on the critical line.
Random signs are controls preserving individual conjugate-pair powers, not alternative zeta functions.
"""
import argparse, hashlib, json, math, pathlib, urllib.request
import numpy as np

URL="https://www-users.cse.umn.edu/~odlyzko/zeta_tables/zeros1"

def mangoldt(y):
    p=np.ones(y+1,dtype=bool);p[:2]=False
    for d in range(2,math.isqrt(y)+1):
        if p[d]:p[d*d::d]=False
    v=np.zeros(y+1)
    for d in np.flatnonzero(p):
        k=int(d)
        while k<=y:v[k]=math.log(d);k*=int(d)
    return p,v

def audit(X,gammas,seed=20261210):
    y=3*X//2
    n=np.arange(X+1,y+1,dtype=np.int64)
    h=.9/(4*y)
    assert 4*h < math.log1p(1/y)
    ln=np.log(n)
    def mellin(s):
        return 3*h*(np.sinh(h*s)/(h*s))**4
    base=mellin(1)*n.astype(float)
    for k in range(1,17):
        base-=mellin(-2*k)*np.exp(-2*k*ln)
    p,v=mangoldt(y); truth=v[n]
    # Restrict to gap-2 pairs with lower endpoint 5 mod 6.
    i=np.flatnonzero((n[:-2]%6)==5)
    def corr(a,b):return float(np.dot(a[i],b[i+2]))
    total=corr(truth,truth);tw=corr(np.where(p[n],truth,0),np.where(p[n],truth,0))
    cutoffs=[float(X),2.*X,4.*X,8.*X,16.*X,32.*X,float(gammas[-1])]
    cutoffs=sorted(set(t for t in cutoffs if t<=gammas[-1]))
    rng=np.random.default_rng(seed)
    K=32
    zsum=np.zeros(len(n));diag=0.;control=np.zeros((K,len(n)))
    rows=[];prev=0
    for T in cutoffs:
        end=np.searchsorted(gammas,T,side="right")
        if end==prev:continue
        for start in range(prev,end,256):
            g=gammas[start:min(start+256,end)]
            s=.5+1j*g
            Z=-2*np.real(mellin(s)[:,None]*np.exp(s[:,None]*ln[None,:]))
            zsum+=Z.sum(axis=0)
            diag+=float(np.sum(Z[:,i]*Z[:,i+2]))
            signs=rng.choice([-1.,1.],size=(K,len(g)))
            control+=signs@Z
        prev=end
        rec=base+zsum
        main=corr(base,base)
        linear=corr(base,zsum)+corr(zsum,base)
        quadratic=corr(zsum,zsum)
        off=quadratic-diag
        result=corr(rec,rec)
        assert abs(result-(main+linear+diag+off))<1e-8*max(1,abs(result))
        null=np.array([corr(base+c,base+c) for c in control])
        rows.append(dict(T=T,zeros=int(end),T_over_X=T/X,rmse=float(np.sqrt(np.mean((rec-truth)**2))),max_error=float(np.max(abs(rec-truth))),corr_per_X=result/X,main_per_X=main/X,linear_per_X=linear/X,same_zero_pair_per_X=diag/X,cross_zero_pair_per_X=off/X,sign_control_mean_per_X=float(null.mean()/X),sign_control_sd_per_X=float(null.std(ddof=1)/X)))
    return dict(X=X,integers=len(n),twin_corr_per_X=tw/X,mangoldt_corr_per_X=total/X,prime_power_contribution_per_X=(total-tw)/X,twins=int(np.count_nonzero(p[n[i]]&p[n[i+2]])),rows=rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--zeros",default="zeros1")
    ap.add_argument("--scales",nargs="+",type=int,default=[100,500,1000,2000,4000])
    ap.add_argument("--download",action="store_true")
    args=ap.parse_args()
    path=pathlib.Path(args.zeros)
    source=URL
    if args.download:
        try:
            with urllib.request.urlopen(URL,timeout=60) as f:path.write_bytes(f.read())
        except Exception as exc:
            import gzip, sys
            print("Primary download failed: "+repr(exc),file=sys.stderr)
            source="https://raw.githubusercontent.com/genezo13/suzuki-screw-function-boundaries/main/data/fixtures/odlyzko_zeros_100k.txt.gz"
            with urllib.request.urlopen(source,timeout=60) as f:path.write_bytes(gzip.decompress(f.read()))
    raw=path.read_bytes();g=np.loadtxt(path)
    assert g.ndim==1 and len(g)==100000 and np.all(np.diff(g)>0)
    anchors={0:14.134725142,1:21.022039639,29:101.317851006,99:236.524229666,99995:74918.370580227,99999:74920.827498994}
    assert all(abs(g[k]-v)<1e-8 for k,v in anchors.items())
    rows=[audit(x,g) for x in args.scales]
    print(json.dumps(dict(source=source,canonical_source=URL,sha256=hashlib.sha256(raw).hexdigest(),zeros=len(g),last_zero=float(g[-1]),scope="finite truncated explicit formula, sign-randomization controls only; no rigorous numeric error certification",results=rows),indent=2))
if __name__=="__main__":main()
