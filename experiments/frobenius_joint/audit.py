"""Joint residue data: exact optimum and minimal swaps.
Synthetic replacements are not claimed to be primes.
"""
import json, math
from collections import Counter, defaultdict

def prime_table(n):
    p=bytearray(b'\1')*(n+1);p[:2]=b'\0\0'
    for q in range(2,math.isqrt(n)+1):
        if p[q]:p[q*q::q]=b'\0'*((n-q*q)//q+1)
    return p

def cutoff(L):
    z=int(L**.26)
    while (z+1)**50<=L**13:z+=1
    while z**50>L**13:z-=1
    return z

def run(X,p,R,blocks,z_override=None):
    T=minimum=swapped=maxdef=0
    minratio=None
    for k in range(blocks):
        lo=X+X*k//blocks;hi=X+X*(k+1)//blocks
        z=z_override if z_override is not None else cutoff((hi-lo)//R)
        wheel=math.prod(q for q in range(2,z+1) if p[q])
        A=set();B=set();U=defaultdict(list)
        for n in range((lo//6+1)*6,hi+1,6):
            if p[n-1]:A.add(n)
            if p[n+1]:B.add(n)
            if math.gcd(n+1,wheel)==1:U[n%R].append(n)
        orig=Counter(n%R for n in B)
        W=B-A
        T+=len(A&B)
        for r,b in orig.items():
            free=[n for n in U[r] if n not in A and n not in B]
            old=[n for n in U[r] if n in A and n in B]
            take=min(len(old),len(free))
            W.update(free[:take]);swapped+=take
            left=len(old)-take;W.update(old[:left]);minimum+=left
            maxdef=max(maxdef,left)
            ratio=sum(n not in A for n in U[r])/b
            minratio=ratio if minratio is None else min(minratio,ratio)
        assert Counter(n%R for n in W)==orig
        assert B-A <= W
        assert all(math.gcd(n+1,wheel)==1 for n in W)
        assert len(A&W)==sum(max(0,b-sum(n not in A for n in U[r])) for r,b in orig.items())
    assert swapped+minimum==T
    return dict(X=X,R=R,blocks=blocks,z=z,T=T,minimum=minimum,swapped=swapped,max_cell_deficit=maxdef,min_capacity_ratio=minratio)

if __name__=='__main__':
    rows=[]
    for X in (100000,1000000,4000000):
        p=prime_table(2*X+1)
        for R,blocks,z in [(6,1,31),(30,4,31),(210,4,31),(2310,4,31),(2310,16,31),(107682,1,31),(6,1,None),(30,1,None),(210,4,None)]:
            rows.append(run(X,p,R,blocks,z))
    assert [r['minimum'] for r in rows]==[0,0,12,275,663,936,0,0,0,0,0,0,5,233,1380,0,0,0,0,0,0,0,0,45,0,0,0]
    print(json.dumps({'scope':'finite synthetic replacement sets; exact joint residue margins, not an asymptotic prime proof','results':rows},indent=2))
