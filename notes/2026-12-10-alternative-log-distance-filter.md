# Alternative twin-prime route: compact log-distance filter

Status: exact unconditional filter, frequency truncation bound, no independent lower bound for signed remainder; no proof of twin-prime infinitude, no novelty claim.

Sources: Korevaar, Prime pairs and Zeta's zeros (arXiv:0806.0934); Goldston–Montgomery and Goldston's later pair-correlation work; Montgomery–Vaughan mean-value theorem for Dirichlet polynomials. Polymath8b, arXiv:1407.4897 (GEH admissible triples and sieve parity barrier); Sawin–Shusterman, Annals 196 (2022), 457–506. Update: Tao, 19 Oct 2026, https://terrytao.wordpress.com/2026/10/19/a-sketch-of-the-proof-of-non-existence-of-siegel-zeroes/ ; Granville, arXiv:2611.40179 (30 Nov 2026). The classical conditional route via infinitely many exceptional zeros must not be used if the new exclusion proofs hold. We have not independently verified those manuscripts.

## Exact filter
Use X<p<=3X/2, real weights a_p=log p, and define g as the indicator of [1.15,2.25] convolved with four normalized interval indicators on [-0.0375,0.0375], plus its reflection. It is even, nonnegative, equals one on [1.3,2.1] and its reflection, is zero outside [1,2.4] and its reflection. Fourier convention hat g(u)=integral g(v) exp(-iuv) dv:
hat g(u)=2.2 cos(1.7u) sinc(0.55u) sinc(0.0375u)^4, sinc(v)=sin(v)/v.
For odd primes p<q in this interval, h=q-p=2 gives 4/3<=X log(q/p)<=2 by log(1+y)>=y/(1+y). If h>=4 then X log(q/p)>=8/3. The diagonal is zero. Thus, for S_X(t)=sum a_p p^(it) and J_X=sum_{p,p+2 in interval}log p log(p+2),
2 J_X=(1/(2*pi*X))*integral_R hat g(t/X)|S_X(t)|^2 dt.
This also holds for arbitrary real weights supported on the prime interval, with the weighted pair product on the left. It is not by itself a prime lower bound.

Mean value theorem: for U>=X, integral_U^(2U)|S_X|^2 dt << (U+X) sum a_p^2 << U X log X. Since hat g(u)<< (1+|u|)^(-5), the absolute tail after normalization for T>=X is O(X log X (T/X)^(-4)). In particular T=X log X gives o(X). More convolutions give faster decay with adjusted box width and the same support/plateau. This does not control the signed contribution up to T.

PNT implies for every fixed B the limit of the |t|<=B portion divided by X is
(2.2/(2*pi))*integral_{-B}^B |integral_1^(3/2) u^(it) du|^2 dt.
As B tends to infinity AFTER X tends to infinity, Plancherel makes this 2.2*integral_1^(3/2) u du = 11/8. This positive contribution is not a lower bound for the full integral because hat g changes sign. Under Hardy–Littlewood the full normalized integral would tend to 2 C2 ~1.32032, and the remaining contribution would tend to 2 C2-11/8 ~-0.05468 in the iterated-limit sense. Under finitely many twins, the remainder must cancel 11/8. A strict one-sided lower bound on the signed remainder above -11/8 would prove infinitude (with limits handled in the stated order); no such estimate established.

For a smooth w supported in (1,3/2) replace weights by Lambda(n)w(n/X), obtaining the same identity up to O(sqrt(X) log^2 X), since nonprime prime powers are O(sqrt(X)) and the filter permits only bounded integer gaps. The explicit formula for Psi_w(t)=sum Lambda(n)w(n/X)n^(it) is
X^(1+it) W(1+it) - sum_rho X^(rho+it) W(rho+it) - sum_{k>=1} X^(-2k+it) W(-2k+it),
where W(s)=integral w(u)u^(s-1) du. The smooth Mellin transform decays rapidly in the imaginary direction. This gives a route via actual zero correlations at heights comparable to X and a signed test kernel, not just leading positive-definite statistics. The hard cutoff numeric test below is not an explicit-formula verification with zeros.

## Bounded gap obstruction
For an admissible tuple H all shifts share parity and omit at least one class mod 3. The graph of differences 2 is a matching: no three successive positions at step 2 can occur (would cover mod 3). For nonnegative additive weights w_h, the maximum weight of a subset with no gap 2 is exactly sum_h w_h - sum_{edges {h,j}} min(w_h,w_j). It is >= half total, also by choosing a largest residue-class weight mod 3. Thus a guarantee of weight <= that maximum is not enough on its own. This is an elementary finite statement, not an obstruction to every joint-weight or bilinear sieve.

## Executed independent finite tests
X, number of primes in (X,3X/2], number of twins fully in interval, J_X/X:
10000,525,67,0.5937260555676601
100000,4256,477,0.6560901672097429
1000000,35657,3427,0.6744394977938019
4000000,129703,11056,0.6569496443537546
Every twin log distance was in plateau, every consecutive larger prime gap had scaled log distance >=2.4, hence every nonconsecutive gap as well.
Direct numerical Fourier quadrature (step 2, cutoff 256X, double precision):
X=1000: direct 2J=1520.6358806008009; quadrature=1520.635879430227; relative error -7.70e-10.
X=2000: direct 2J=2427.2593387720217; quadrature=2427.2593391172427; relative error 1.42e-10.
No asymptotic inference or certified quadrature accuracy claimed. Minimal reproduction:

```python
import numpy as np, math
for X in [1000,2000,10000,100000,1000000,4000000]:
    Y=3*X//2
    p=np.ones(Y+1,dtype=bool);p[:2]=False
    for d in range(2,math.isqrt(Y)+1):
        if p[d]:p[d*d::d]=False
    a=np.flatnonzero(p[X+1:])+X+1
    tw=a[a<=Y-2];tw=tw[p[tw+2]]
    s=X*np.log1p(2/tw); gap=np.diff(a)
    bad=X*np.log1p(gap[gap>=4]/a[:-1][gap>=4])
    assert np.all((s>=1.3)&(s<=2.1)) and np.all(bad>=2.4)
    J=2*np.dot(np.log(tw),np.log(tw+2))
    print(X,len(a),len(tw),J/(2*X))
    if X>2000:continue
    vals=np.log(a/X);w=np.log(a)
    dt=2.;T=256*X;acc=0.
    for k in range(0,int(T/dt)+1,2048):
        ts=np.arange(k,min(k+2048,int(T/dt)+1))*dt;u=ts/X
        gh=2.2*np.cos(1.7*u)*np.sinc(.55*u/np.pi)*np.sinc(.0375*u/np.pi)**4
        S=np.exp(1j*ts[:,None]*vals[None,:])@w
        h=gh*abs(S)**2
        if k==0:h[0]*=.5
        if k+2048>=int(T/dt)+1:h[-1]*=.5
        acc+=h.sum()
    val=dt*acc/(np.pi*X)
    print(J,val,(val-J)/J)
    assert abs(val-J)<1e-6*J
```

Open obligation: independent one-sided control of the signed high-frequency remainder. The filter and truncation estimate do not prove this. No CI run started because the finite calculation was already executed and the central issue is analytic.
