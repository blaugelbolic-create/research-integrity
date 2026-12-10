import numpy as np, math,json
from fractions import Fraction

def audit(X):
    Y=2*X+2
    spf=np.zeros(Y+1,dtype=np.int32)
    for q in range(2,math.isqrt(Y)+1):
        if not spf[q]:
            v=spf[q*q::q]; v[v==0]=q
    p=np.flatnonzero(spf[X+1:2*X+1]==0)+X+1
    m=p+2;q=spf[m];tw=q==0
    s=~tw; a=q[s]; b=m[s]//a
    eligible=np.fromiter((int(d)**11>int(t)**3 for d,t in zip(a,p[s])),dtype=bool,count=len(a))
    semi=eligible & (spf[b]==0)
    a=a[semi]; b=b[semi]; pp=p[s][semi]
    assert np.all(a*b==pp+2) and np.all(a<=b)
    bands=[]
    for eta in (Fraction(1,200),Fraction(1,100),Fraction(1,50),Fraction(1,25)):
        l=Fraction(3,11)+eta; r=Fraction(1,2)-eta
        left=np.fromiter((int(d)**l.denominator<=int(p0)**l.numerator for d,p0 in zip(a,pp)),dtype=bool,count=len(a))
        right=np.fromiter((int(d)**r.denominator>=int(p0)**r.numerator for d,p0 in zip(a,pp)),dtype=bool,count=len(a))
        bands.append({'eta':str(eta),'left':int(left.sum()),'right':int(right.sum()),'retained_semiprimes':int((~(left|right)).sum()),'retained_with_twins':int((~(left|right)).sum()+tw.sum())})
    qs,counts=np.unique(a,return_counts=True)
    scaled=counts*qs*math.log(X)**2/X
    used=set();matching=0
    for d,e in zip(a,b):
        d=int(d);e=int(e)
        if d!=e and d not in used and e not in used:
            used.update((d,e));matching+=1
    if X==100000:
        primes=np.flatnonzero(spf[:Y+1]==0);primes=primes[primes>=2]
        independent=[]
        for d in primes[(primes>int(X**(3/11)))&(primes<=math.isqrt(Y))]:
            lo=max(int(d),(X+2)//int(d)+1);hi=Y//int(d)
            for e in primes[np.searchsorted(primes,lo):np.searchsorted(primes,hi,side='right')]:
                p0=int(d)*int(e)-2
                if X<p0<=2*X and spf[p0]==0 and int(d)**11>p0**3:
                    independent.append(p0)
        assert sorted(independent)==sorted(pp.tolist())
    return {'X':X,'twins':int(tw.sum()),'semiprimes':len(a),'distinct_small_factors':len(qs),'sum_reciprocal_small_factors':float(np.sum(1/qs)),'max_scaled_per_factor_count':float(scaled.max()),'matching':matching,'bands':bands}
if __name__=='__main__':
    print(json.dumps([audit(x) for x in (100000,1000000,4000000,10000000)],indent=2))
