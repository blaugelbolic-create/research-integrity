"""Continuous compact pulse test, real zeta zeros, opposite-sign pair localization.
Numerical quadrature is not interval-certified. Uses immutable archived zero data.
"""
import argparse, hashlib, json, math, pathlib
import numpy as np
from numpy.polynomial.legendre import leggauss

C=.05
I=151/70
SHA="3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632"

def k(t):
    a=-np.abs(np.asarray(t));v=np.zeros_like(a,dtype=float)
    for j in range(3):v+=(-1)**j*math.comb(4,j)*np.maximum(a+4-2*j,0)**3
    return np.where(a>=-4,v/32,0.)

def w(u):
    v=1-(4*(np.asarray(u)-1.25))**2
    return np.exp(1-1/np.maximum(v,1e-300))*(v>0)

def b8(t):
    a=-np.abs(np.asarray(t));v=np.zeros_like(a,dtype=float)
    for j in range(5):v+=(-1)**j*math.comb(8,j)*np.maximum(a+8-2*j,0)**7
    return np.where(a>=-8,v/(256*math.factorial(7)),0.)

def constants():
    x,q=leggauss(64);t=np.concatenate([x+j for j in range(-7,8,2)])
    p=np.tile(q,8)*b8(t);u=1.25+.25*x;uw=.25*q*w(u)
    assert abs(p.sum()-1)<1e-12
    main=9*C/I*np.dot(uw,u)
    diag=-9/(2*I)*np.dot(uw,1/(2/(C*u[:,None])+t[None,:])@p)
    return dict(I=I,main=float(main),diag=float(diag),baseline=float(main+diag))

def sieve(n):
    p=np.ones(n+1,dtype=bool);p[:2]=False
    for d in range(2,math.isqrt(n)+1):
        if p[d]:p[d*d::d]=False
    lam=np.zeros(n+1)
    for d in np.flatnonzero(p):
        j=int(d)
        while j<=n:lam[j]=math.log(d);j*=int(d)
    return lam

def audit(X,g,scale,mesh):
    T=min(scale*X,g[-1]);g=g[g<=T];h=C/X;rho=.5+1j*g
    coef=-3*h*(np.sinh(h*rho)/(h*rho))**4
    def zp(x):
        a=np.log(x);out=np.empty(len(a),dtype=complex)
        for i in range(0,len(a),128):
            s=a[i:i+128]
            out[i:i+len(s)]=(np.exp(1j*s[:,None]*g[None,:])@coef)*np.sqrt(x[i:i+len(s)])
        return out
    def main(x):
        A=3*h*(np.sinh(h)/h)**4*x
        for j in range(1,9):
            A-=3*h*(np.sinh(-2*j*h)/(-2*j*h))**4*x**(-2*j)
        return A
    nx=int(X*mesh/2)
    x=X+(np.arange(nx+2*mesh)+.5)/mesh
    u=x[:nx]/X;weight=w(u)/(C*u*I)/(X*mesh)
    U=zp(x);U0=U[:nx];U2=U[2*mesh:]
    A=main(x);A0=A[:nx];A2=A[2*mesh:]
    same=float(np.dot(weight,2*np.real(U0*U2)))
    opp=float(np.dot(weight,2*np.real(U0*U2.conj())))
    pole=float(np.dot(weight,A0*A2))
    linear=float(np.dot(weight,2*(A0*U2.real+A2*U0.real)))
    rec=float(np.dot(weight,(A0+2*U0.real)*(A2+2*U2.real)))
    assert abs(rec-(pole+linear+same+opp))<1e-10
    lam=sieve(3*X//2+5)
    n=np.rint(x).astype(int);pulse=lam[n]*k(np.log(n/x)/h)
    integral=float(np.dot(weight,pulse[:nx]*pulse[2*mesh:]))
    n=np.arange(X,3*X//2+1);direct=float(np.dot(w(n/X),lam[n]*lam[n+2])/X)

    # For each ordinate, use prefix sums over the allowed partner ordinates.
    # This evaluates every close pair without enumerating the full matrix.
    # Quadrature resolves the bounded difference phase and the shift phase.
    y,q=leggauss(384);u=1.25+.25*y;weight=.25*q*w(u)/(C*u*I)
    xx=X*u
    limits=[0.,2.,8.,32.,128.,256.,512.]
    indices=[(np.searchsorted(g,g-d,'left'),np.searchsorted(g,g+d,'right')) for d in limits]
    result=np.zeros(len(limits))
    for a,v in zip(xx,weight):
        z=coef*np.exp(1j*g*np.log(a))*math.sqrt(a)
        z2=(coef*np.exp(1j*g*np.log(a+2))*math.sqrt(a+2)).conj()
        prefix=np.concatenate(([0j],np.cumsum(z2)))
        for j,(l,r) in enumerate(indices):
            result[j]+=2*v*np.real(np.dot(z,prefix[r]-prefix[l]))
    # All pair sums here are signed. A small remainder is not monotonic in cutoff.
    return dict(X=X,T=float(T),zeros=int(len(g)),mesh=mesh,direct=direct,pulse_integral=integral,reconstructed=rec,pole=pole,linear=linear,same_sign=same,opposite_sign=opp,near=[dict(delta=d,value=float(v),remainder=float(opp-v),ordered_pairs=int(np.sum(r-l))) for d,v,(l,r) in zip(limits,result,indices)],offdiag=float(opp-result[0]))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--zeros',default='zeros1')
    ap.add_argument('--X',type=int,required=True)
    args=ap.parse_args()
    raw=pathlib.Path(args.zeros).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA
    g=np.loadtxt(args.zeros)
    rows=[audit(args.X,g,64,64),audit(args.X,g,math.log(args.X),64)]
    if args.X==100: rows.append(audit(args.X,g,64,96))
    print(json.dumps(dict(scope='finite approximate quadrature, no asymptotic or RH proof',source_run=48569544048,sha256=SHA,constants=constants(),rows=rows),indent=2))
if __name__=='__main__':main()
