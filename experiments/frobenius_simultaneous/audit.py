"""Simultaneous residue-marginal audit with opposite gap-2 couplings.
Synthetic labels on genuine primes or squarefree semiprimes; not a prime proof.
"""
import argparse, json, math
import numpy as np

def sieve(n):
    p=np.ones(n+1,dtype=bool);p[:2]=False
    for q in range(2,math.isqrt(n)+1):
        if p[q]:p[q*q::q]=False
    return p

def support(X,p,alpha,beta):
    ps=np.flatnonzero(p);lo=X+1;hi=2*X
    upper=math.isqrt(hi) if beta==.5 else min(X**beta,math.isqrt(hi))
    qs=ps[(ps>X**alpha)&(ps<=upper)]
    parts=[ps[(ps>=lo)&(ps<=hi)]]
    for q in qs:
        l=max(q+1,(lo+q-1)//q); h=hi//q
        rr=ps[np.searchsorted(ps,l):np.searchsorted(ps,h,side='right')]
        if len(rr):parts.append(q*rr)
    u=np.sort(np.concatenate(parts))
    assert len(u)==len(np.unique(u)) and np.all(u%2!=0) and np.all(u%3!=0)
    return u

def couple(u,mass,rng):
    theta=mass/len(u)
    if theta>0.5:return None
    n=len(u);ix=np.flatnonzero(np.diff(u)==2)
    assert not np.any(np.diff(ix)==1)
    singles=np.ones(n,dtype=bool);singles[ix]=singles[ix+1]=False
    us=rng.random(n);common=singles&(us<theta)
    pos=common.copy();neg=common.copy()
    r=us[ix];pos[ix]=pos[ix+1]=r<theta
    neg[ix]=r<theta;neg[ix+1]=(r>=theta)&(r<2*theta)
    before=[int(neg.sum()),int(pos.sum())]
    for a,isneg in [(neg,True),(pos,False)]:
        d=mass-int(a.sum())
        if d<0:a[rng.choice(np.flatnonzero(a),-d,replace=False)]=False
        elif d>0:
            if isneg:
                empty=~a
                empty[ix]&=~a[ix+1];empty[ix+1]=False
                choices=np.flatnonzero(empty)
            else:choices=np.flatnonzero(~a)
            a[rng.choice(choices,d,replace=False)]=True
        assert a.sum()==mass
    assert not np.any(neg[ix]&neg[ix+1])
    return u[neg],u[pos],theta,len(ix),before

def discrepancy(X,sets,Q):
    out=np.zeros((3,2))
    for q in range(2,Q+1):
        mask=np.gcd(np.arange(q),q)==1
        h=[np.bincount(v%q,minlength=q)[mask] for v in sets]
        errs=[float(np.max(np.abs(h[1]-h[0]))),float(np.max(np.abs(h[2]-h[0]))),float(np.max(np.abs(h[1]-h[2])))]
        out[:,0]+=errs;out[:,1]=np.maximum(out[:,1],errs)
    return {'sum_max_reduced_discrepancy':out[:,0].astype(int).tolist(),'max_single_reduced_discrepancy':out[:,1].astype(int).tolist(),'comparisons':['negative_vs_primes','positive_vs_primes','negative_vs_positive']}

def experiment(X,alpha,beta,seed):
    p=sieve(2*X+2);u=support(X,p,alpha,beta);P=u[p[u]]
    result=couple(u,len(P),np.random.default_rng(seed))
    if result is None:return {'X':X,'alpha':alpha,'beta':beta,'capacity_ratio':len(u)/len(P),'status':'insufficient finite support for uniform marginal <= 1/2'}
    neg,pos,theta,edges,before=result
    def stats(v):
        return {'size':len(v),'true_primes':int(p[v].sum()),'semiprimes':int((~p[v]).sum()),'label_gap2':int(np.sum(np.diff(v)==2)),'true_chen_in_support':int(np.isin(v[p[v]]+2,u).sum())}
    def gap_counts(v):
        mask=np.zeros(2*X+201,dtype=bool);mask[v]=True
        return np.array([np.count_nonzero(mask[v+h]) for h in range(2,201,2)])
    g1,g2=gap_counts(neg),gap_counts(pos)
    assert g1[0]==0
    Q=math.isqrt(X)
    r=dict(X=X,alpha=alpha,beta=beta,seed=seed,Q=Q,support=len(u),support_edges=edges,theta=theta,raw_sizes=before,other_even_gaps_max_difference=int(np.max(np.abs(g1[1:]-g2[1:]))),gap2_difference=int(g2[0]-g1[0]),primes=stats(P),negative=stats(neg),positive=stats(pos),**discrepancy(X,[P,neg,pos],Q))
    assert r['negative']['label_gap2']==0 and len(neg)==len(pos)==len(P)
    return r

def rough_audit(X):
    p=sieve(2*X+2); ps=np.flatnonzero(p)
    m=ps[(ps>X)&(ps<=2*X)]+2; qs=ps[ps<=math.isqrt(2*X+2)]
    rows=[]
    for a,b in [(1,5),(6,25),(3,11)]:
        z=int(X**(a/b))
        while (z+1)**b<=X**a:z+=1
        while z**b>X**a:z-=1
        rough=np.ones(len(m),dtype=bool)
        for q in qs[qs<=z]:rough&=m%q!=0
        n=m[rough]; S=len(n); T=int(p[n].sum()); rem=n.copy();omega=np.zeros(S,dtype=np.int8)
        bands=[dict(M=0,kappa=0.) for _ in range(4)]
        for q in qs[qs>z]:
            hits=n%q==0
            t=math.log(int(q))/math.log(X)
            j=int(t>.35)+int(t>.4)+int(t>.45)
            bands[j]['M']+=int(hits.sum());bands[j]['kappa']+=1/(int(q)-1)
            while hits.any():
                rem[hits]//=q;omega[hits]+=1;hits=rem%q==0
        omega+=(rem>1)
        assert (omega==1).sum()==T
        counts=np.bincount(omega,minlength=6).tolist()
        M=sum(r['M'] for r in bands); kappa=sum(r['kappa'] for r in bands)
        assert M>=S-T and S-M<=T
        for r in bands:r['E_over_S']=r['M']/S-r['kappa']
        rows.append(dict(X=X,exponent=f'{a}/{b}',z=z,S=S,T=T,M=M,omega_counts=counts,lower=S-M,defect_ratio=M/S-kappa,kappa=kappa,overcount=M-(S-T),bands=bands))
    return rows

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--large',action='store_true');args=ap.parse_args()
    rows=[experiment(X,a,b,20261210) for X in (100000,1000000,4000000) for a,b in ((.1,.5),(.2,.495),(.26,.5))]
    if args.large:rows.append(experiment(10000000,.2,.495,20261210))
    print(json.dumps({'scope':'finite synthetic labels; actual prime membership is not preserved; no asymptotic proof from experiment','results':rows,'rough_defect':[r for X in (100000,1000000,4000000,10000000) for r in rough_audit(X)]},indent=2))
