"""Smooth cutoff and reflected diagonal audit.
Ordinary floating point. Off-line real parts are synthetic stress tests only.
"""
import argparse,json,math,hashlib,pathlib
import numpy as np
from numpy.polynomial.legendre import leggauss
C=.05
I=151/70
SHA="3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632"
def step(t):
    t=np.clip(t,0,1);a=np.exp(-1/np.maximum(t,1e-300));b=np.exp(-1/np.maximum(1-t,1e-300));return a/(a+b)
def chi(y):return step((y+.22)/.17)*step((.68-y)/.20)
def m(t):
    r=np.clip(np.abs(t)-1,0,1);return 1-r*r*(3-2*r)
def k(t):
    a=-np.abs(t);return np.where(a>=-4,((np.maximum(a+4,0))**3-4*np.maximum(a+2,0)**3)/32,0.)
def mangoldt(Y):
    p=np.ones(Y+1,dtype=bool);p[:2]=False
    for d in range(2,math.isqrt(Y)+1):
        if p[d]:p[d*d::d]=False
    lam=np.zeros(Y+1)
    for q in np.flatnonzero(p):
        n=int(q)
        while n<=Y:lam[n]=math.log(q);n*=int(q)
    return lam
def arithmetic(X):
    N=1<<math.ceil(math.log2(256*X));y=-.25+np.arange(N)/N;x=X*np.exp(y);h=C/X
    n=np.rint(x).astype(int);lam=mangoldt(int(n.max())+1)
    A=3*h*(np.sinh(h)/h)**4*x
    for j in range(1,9):A-=3*h*(np.sinh(-2*j*h)/(-2*j*h))**4*x**(-2*j)
    f=chi(y)*(lam[n]*k(np.log(n/x)/h)-A)
    freq=2*np.pi*np.fft.fftfreq(N,1/N);F=np.fft.fft(f)/N
    norm=lambda z:float(np.linalg.norm(z))
    rows=[]
    for r in (math.sqrt(math.log(X)),8,16,32,64):
        T=r*X;err=norm((1-m(freq/T))*F);sharp=norm((np.abs(freq)>T)*F)
        equal_max_sharp=norm((np.abs(freq)>2*T)*F)
        rows.append(dict(T_over_X=r,error=err,sharp_error=sharp,sharp_same_max_height=equal_max_sharp,bound_scaled=err*r**3/math.sqrt(math.log(X))))
    return dict(X=X,N=N,norm=norm(F),H3_scaled=norm((freq/X)**3*F)/math.sqrt(math.log(X)),rows=rows)
def commutator():
    N=32768;y=-.25+np.arange(N)/N;freq=2*np.pi*np.fft.fftfreq(N,1/N);rows=[]
    for T in (128,512,2048):
        for b in (.01,.5,.99):
            for ratio in (.25,1.3,1.8,2.2):
                g=ratio*T;f=chi(y)*np.exp((b+1j*g)*y);F=np.fft.fft(f)/N
                e=float(np.linalg.norm((m(freq/T)-m(ratio))*F))
                rows.append(dict(T=T,beta=b,ratio=ratio,error=e,scaled=T*e))
    return rows
def weight(u):
    v=1-(4*u-5)**2
    return np.exp(1-1/np.maximum(v,1e-300))*(v>0)
def reflection(X,g,ratio):
    T=ratio*X;g=g[g<=min(2*T,g[-1])];h=C/X
    nodes,q=leggauss(128);u=1.25+.25*nodes;x=X*u;v=.25*q*weight(u)/(C*u*I)
    total=np.zeros(4);maxprod=0.
    for i in range(0,len(g),512):
        gam=g[i:i+512,None]
        # artificial symmetric displacement, same ordinate, no claim of actual off-line zeros
        b=.5+.49*np.sin(gam)
        B=lambda b:3*h*(np.sinh(h*(b+1j*gam))/(h*(b+1j*gam)))**4
        base=B(.5);Bb=B(b);Br=B(1-b)
        phase=np.exp(-1j*gam*np.log1p(2/x[None,:]))
        mask=m(gam/T)**2
        p0=abs(base)**2*np.sqrt(x*(x+2))[None,:]*phase
        p1=Bb*Br.conj()*np.exp(b*np.log(x)+(1-b)*np.log(x+2))*phase
        p2=Br*Bb.conj()*np.exp((1-b)*np.log(x)+b*np.log(x+2))*phase
        # Same-index artificial terms do not have complementary exponents.
        s1=abs(Bb)**2*np.exp(b*(np.log(x)+np.log(x+2)))*phase
        s2=abs(Br)**2*np.exp((1-b)*(np.log(x)+np.log(x+2)))*phase
        vals=[p0,p1,p2,(s1+s2)/2]
        for j,p in enumerate(vals):total[j]+=2*np.dot(np.sum(mask*p.real,axis=0),v)
        maxprod=max(maxprod,float(np.max(abs((p1+p2)/2-p0))))
    return dict(X=X,ratio=ratio,ordinates=len(g),line=float(total[0]),reflected=float((total[1]+total[2])/2),reflected_diff=float((total[1]+total[2])/2-total[0]),individual_reflection_max_integrated_diff=float(max(abs(total[1]-total[0]),abs(total[2]-total[0]))),synthetic_same_index=float(total[3]),max_pointwise_pair_diff=maxprod)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--zeros",default="zeros1");ap.add_argument("--mode",choices=["arithmetic","reflection"],required=True);args=ap.parse_args()
    if args.mode=="arithmetic":
        out=dict(arithmetic=[arithmetic(X) for X in (100,500,2000,8000)],commutator=commutator())
        assert len(out["commutator"])==36
        assert max(r["scaled"] for r in out["commutator"])<8
        assert all(r["rows"][3]["error"]<.006 for r in out["arithmetic"])
    else:
        raw=pathlib.Path(args.zeros).read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA
        g=np.loadtxt(args.zeros);assert len(g)==100000 and g[-1]>74920
        out=dict(sha256=SHA,reflection=[reflection(X,g,r) for X in (100,300,600,1000,2000) for r in (math.sqrt(math.log(X)),32)])
        assert len(out["reflection"])==10
        assert all(abs(r["reflected_diff"])<.0001 for r in out["reflection"])
    print(json.dumps({"scope":"numerical audit only; synthetic reflected real parts, not alternative zeta zeros",**out},indent=2))
if __name__=="__main__":main()
