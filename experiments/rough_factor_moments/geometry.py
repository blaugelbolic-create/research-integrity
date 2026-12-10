"""Independent exact rational exponent geometry and finite weight optimization.
No primality or asymptotic correlation claims.
"""
from fractions import Fraction as F
import random,json
from scipy.optimize import linprog
import numpy as np

def optimal_thresholds(a,t,h):
    n=len(t);best=(-1,None)
    # Index n is the empty suffix.
    for i in range(n+1):
        for j in range(i,n+1):
            if j<n and t[i]+t[j]<1-a:continue
            val=sum(h[i:])+sum(h[j:])
            if val>best[0]:best=(val,(i,j))
    return best

def lp(a,t,h):
    n=len(t);rows=[]
    for i in range(n):
        for j in range(i,n):
            if t[i]+t[j]<1-a:
                row=[0]*n;row[i]+=1;row[j]+=1;rows.append(row)
    res=linprog(-np.array(h),A_ub=np.array(rows) if rows else None,b_ub=np.full(len(rows),2) if rows else None,bounds=[(0,2)]*n,method='highs')
    assert res.success
    return -res.fun

def main():
    grid_checks=0;lp_checks=0
    rng=random.Random(20261210)
    for a in (F(13,50),F(27,100),F(3,11),F(3,10)):
        # Strict > a; pair-product thresholds chosen before testing.
        for den in (120,240,480):
            ts=[F(i,den) for i in range(1,den) if a<F(i,den)<1-2*a]
            for i,t in enumerate(ts):
                for u in ts[i:]:
                    v=1-t-u
                    if v<u or not a<v:continue
                    p=[1-t,1-u,1-v]
                    for theta in ((1+a)/2,F(2,3),F(13,20),F(33,50)):
                        if not (1+a)/2<=theta<=F(2,3):continue
                        cut=1+a-theta
                        # At 2/3 equality can occur for three identical exponents;
                        # distinct actual prime factors cannot have that equality.
                        if t==u==v:continue
                        assert sum(x<=cut for x in p)+sum(x<=theta for x in p)<=2
                        grid_checks+=1
        t=[F(i,300) for i in range(100,151) if F(i,300)<1-2*a]
        for _ in range(30):
            h=[rng.randrange(1000) for _ in t]
            best,_=optimal_thresholds(a,t,h)
            assert abs(lp(a,t,h)-best)<1e-6
            lp_checks+=1
    print(json.dumps({'grid_inequalities':grid_checks,'independent_LP_comparisons':lp_checks,'scope':'finite tests of rational exponent configurations and relaxed additive weight polytope'}))

if __name__=='__main__':main()
