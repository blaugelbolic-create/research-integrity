"""Same-zero diagonal: sum-frequency and difference-frequency components.
Uses archived zero data from the successful explicit-formula run.
The finite numerical test is not a certified tail bound or proof of RH.
"""
import json, math, hashlib, pathlib, sys
import numpy as np
from numpy.polynomial.legendre import leggauss

def b8(v):
    # Evaluate on the negative half by symmetry to avoid endpoint cancellation.
    t=-np.abs(np.asarray(v))
    out=np.zeros_like(t,dtype=float)
    for j in range(5):
        out+=(-1)**j*math.comb(8,j)*np.maximum(t+8-2*j,0)**7
    return np.where(t>=-8,out/(256*math.factorial(7)),0.)

def quadrature():
    x,w=leggauss(40)
    s=np.concatenate([x+j for j in range(-7,8,2)])
    weights=np.tile(w,8)*b8(s)
    assert abs(weights.sum()-1)<1e-12
    c=.15;u=1.25+.25*x
    val=-.75*c*.25*np.dot(w,u*((1/(2/(c*u[:,None])+s[None,:]))@weights))
    return float(val),s,weights

def sieve(y):
    p=np.ones(y+1,dtype=bool);p[:2]=False
    for q in range(2,math.isqrt(y)+1):
        if p[q]:p[q*q::q]=False
    powers=[]
    for q in np.flatnonzero(p[:math.isqrt(y)+1]):
        k=int(q)**2
        while k<=y:
            powers.append((k,math.log(q)));k*=int(q)
    powers.sort()
    return p,np.array([a for a,b in powers],dtype=np.int64),np.array([b for a,b in powers])

def arithmetic_Dplus(X,n,h):
    m=n*(n+2)
    p,pow_n,pow_w=sieve(int(math.ceil(m[-1]*math.exp(8*h))))
    sum_prime=0.;sum_powers=0.
    for a in m:
        lo=int(math.floor(a*math.exp(-8*h)))+1
        hi=int(math.ceil(a*math.exp(8*h)))
        q=np.flatnonzero(p[lo:hi])+lo
        sum_prime+=float(np.dot(np.log(q),9*h*b8(np.log(q/a)/h)))
        l=np.searchsorted(pow_n,lo);r=np.searchsorted(pow_n,hi)
        sum_powers+=float(np.dot(pow_w[l:r],9*h*b8(np.log(pow_n[l:r]/a)/h)))
    H=lambda s:9*h*h*(np.sinh(h*s)/(h*s))**8
    pole=H(1)*np.sum(m)
    trivial=sum(H(-2*k)*np.sum(m.astype(float)**(-2*k)) for k in range(1,17))
    return dict(pole=float(pole/X),prime=float(sum_prime/X),powers=float(sum_powers/X),value=float((pole-trivial-sum_prime-sum_powers)/X))

def audit(X,g):
    y=3*X//2;n=np.arange(X+1,y+1,dtype=np.int64);h=.9/(4*y)
    i=np.flatnonzero(n[:-2]%6==5);a=n[i];b=n[i+2]
    dl=np.log1p(2/a);sl=np.log(a)+np.log(b);ab=np.sqrt(a.astype(float)*b)
    Dm=Dp=0.; edges=[0,2*X,4*X,8*X,16*X,g[-1]+1]
    edges=sorted(set(t for t in edges if t<=g[-1]+1))
    bands=[]
    for l,r in zip(edges,edges[1:]):
        z=np.zeros(len(n));gam=g[(g>l)&(g<=r)]
        for k in range(0,len(gam),256):
            gg=gam[k:k+256];rho=.5+1j*gg
            B=3*h*(np.sinh(h*rho)/(h*rho))**4
            Dm+=float(np.sum(2*(abs(B)**2)[:,None]*ab[None,:]*np.cos(gg[:,None]*dl[None,:])))
            Dp+=float(np.sum(2*np.real((B*B)[:,None]*ab[None,:]*np.exp(1j*gg[:,None]*sl[None,:]))))
            z+=(-2*np.real(B[:,None]*np.exp(rho[:,None]*np.log(n)[None,:]))).sum(axis=0)
        bands.append(z)
    Z=np.array(bands)
    matrix=(Z[:,i]@Z[:,i+2].T)/X
    total=Z.sum(axis=0)
    assert abs(matrix.sum()-np.dot(total[i],total[i+2])/X)<1e-9
    arithmetic=arithmetic_Dplus(X,a,h)
    return dict(X=X,T=float(g[-1]),difference_frequency=Dm/X,sum_frequency=Dp/X,same_zero_total=(Dm+Dp)/X,arithmetic_sum_frequency=arithmetic,band_edges=[float(t) for t in edges],band_correlation_matrix=matrix.tolist(),between_bands=float(matrix.sum()-np.trace(matrix)),within_bands=float(np.trace(matrix)),cross_zero=float(matrix.sum()-(Dm+Dp)/X))

if __name__=="__main__":
    path=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "zeros1");raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632"
    g=np.loadtxt(path);assert len(g)==100000 and g[-1]>74920
    D,_,_=quadrature()
    rows=[audit(x,g) for x in (100,500,1000,2000,4000)]
    print(json.dumps({"scope":"finite truncation; conditional RH asymptotic only for difference-frequency limit","source_run":48569544048,"predicted_Dminus_limit":D,"rows":rows},indent=2))
