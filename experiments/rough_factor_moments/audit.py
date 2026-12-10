"""Exact cross-cutoff and switched pair-moment regression.
The results are finite identities, not a prime correlation estimate.
"""
import argparse,json,math
from fractions import Fraction as F
import numpy as np

def spf_table(n):
    s=np.zeros(n+1,dtype=np.int32)
    for q in range(2,math.isqrt(n)+1):
        if not s[q]:
            v=s[q*q::q];v[v==0]=q
    return s

def factor(m,s):
    out=[]
    while m>1:
        q=int(s[m]) or m;out.append(q);m//=q
    return out

def floor_power(n,e):
    a,b=e.numerator,e.denominator;t=int(n**(a/b));v=n**a
    while (t+1)**b<=v:t+=1
    while t**b>v:t-=1
    return t

def le(q,n,e):
    return q**e.denominator<=n**e.numerator

def audit(X,spf):
    Y=2*X+2;ps=np.flatnonzero(spf[:Y+1]==0);ps=ps[ps>=2]
    m=ps[(ps>X)&(ps<=2*X)]+2;fs=[(int(n),factor(int(n),spf)) for n in m]
    a=F(27,100);z=floor_power(Y,a);b=floor_power(X,F(1,3));g=floor_power(Y,1-2*a);h=math.isqrt(X)
    A=[(n,f) for n,f in fs if f[0]>z];B=[(n,f) for n,f in A if f[0]>b]
    L=sum(sum(z<q<=b for q in set(f)) for n,f in A)
    HA=sum(sum(g<q<=h for q in set(f)) for n,f in A)
    HB=sum(sum(g<q<=h for q in set(f)) for n,f in B)
    assert HA==HB and L<=2*(len(A)-len(B))
    ell=math.fsum(1/(int(q)-1) for q in ps[(ps>z)&(ps<=b)])
    hh=math.fsum(1/(int(q)-1) for q in ps[(ps>g)&(ps<=h)])
    el=L-ell*len(A);eh=HA-hh*len(A);eb=HB-hh*len(B)
    assert abs(eb-eh-hh*(len(A)-len(B)))<1e-7
    assert eb-eh-hh*el/2>=hh*ell*len(A)/2-1e-7
    cross=dict(S_alpha=len(A),S_beta=len(B),L=L,H=HA,z=z,b=b,g=g,h=h,E_alpha_low_over_S=el/len(A),E_alpha_high_over_S=eh/len(A),E_beta_high_over_S=eb/len(A),forced_max_over_S=hh*ell/(4+hh))
    moments=[];hybrid=[]
    for a in (F(27,100),F(3,11)):
        U=[(n,f) for n,f in fs if not le(f[0],n,a) and len(f)==len(set(f))]
        V=[(n,f) for n,f in U if f[0]**3>n]
        T=sum(len(f)==1 for n,f in U);C=sum(len(f)==3 for n,f in U)
        M=sum(sum(q*q<=n for q in f) for n,f in U)
        assert all(len(f)<=3 for n,f in U) and T==len(U)-M+2*C
        triples=[(n,[q*r for j,q in enumerate(f) for r in f[j+1:]]) for n,f in U if len(f)==3]
        for theta in (F(11,20),F(3,5),F(63,100),F(2,3),1-a):
            c=F(2) if 2*theta<=1+a else F(1) if theta<=F(2,3) else F(2,3)
            P=0;mx=0
            for n,pairs in triples:
                k=sum(le(d,n,theta) for d in pairs)
                assert c*k<=2;P+=k;mx=max(mx,k)
            lower=F(len(U)-M)+c*P
            assert lower<=T
            moments.append(dict(alpha=str(a),theta=str(theta),c=str(c),S=len(U),M=M,triples=C,T=T,P=P,max_pairs=mx,lower=float(lower)))
        for theta in (F(16,25),F(13,20),F(33,50),F(2,3)):
            cut=1+a-theta
            assert (1+a)/2<=theta<=F(2,3)
            c1=c2=0
            for n,pairs in triples:
                k1=sum(le(d,n,cut) for d in pairs);k2=sum(le(d,n,theta) for d in pairs)
                assert k1+k2<=2
                c1+=k1;c2+=k2
            def H(seq,t):
                b=1-t
                return sum(sum(q*q<=n and q**b.denominator>=n**b.numerator for q in f) for n,f in seq)
            a1,b1,a2,b2=H(U,cut),H(V,cut),H(U,theta),H(V,theta)
            assert (c1,c2)==(a1-b1,a2-b2)
            lower=len(U)-M+c1+c2
            assert lower<=T
            hybrid.append(dict(alpha=str(a),theta=str(theta),cutoff=str(cut),P1=c1,P2=c2,A1=a1,B1=b1,A2=a2,B2=b2,lower=lower,T=T,S=len(U),M=M))
    return dict(X=X,cross=cross,moments=moments,hybrid=hybrid)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--large',action='store_true');args=ap.parse_args()
    scales=[100000,1000000,4000000,10000000]+([50000000] if args.large else [])
    spf=spf_table(2*max(scales)+2)
    rows=[audit(x,spf) for x in scales]
    r=next(r for r in rows if r['X']==10000000)
    t=next(t for t in r['hybrid'] if t['alpha']=='3/11' and t['theta']=='2/3')
    assert (t['S'],t['M'],t['P1'],t['P2'],t['lower'],t['T'])==(97451,55534,1104,4375,47396,48427)
    print(json.dumps({'scope':'finite exact factorization and switched identities; no asymptotic proof','rows':rows},indent=2))
