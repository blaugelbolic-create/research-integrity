# Twin-prime proof attempt: signed large sieve and spectral obstruction

Scope: unconditional bounds and abstract positive-definite countermodels. No proof of twin-prime infinitude, no novelty claim.

## Signed distribution error
For primes p in (X,2X] with p+2 free of prime divisors <= (p+2)^(3/11), let S be their number, M_q the number with q|p+2. Green–Tao theorem 6.1 (https://www.numdam.org/article/JTNB_2006__18_1_147_0.pdf, p.165) and the upper two-linear-form sieve give S asymp X/log^2 X (the change from p to p+2 at the roughness threshold removes O(X^(3/11)) boundary cases). Calzado theorem 2 (https://math.colgate.edu/~integers/aa117/aa117.pdf, p.4) is conditional on the needed signed error estimate for rough shifted primes; not a BV theorem proving that estimate.

For primes q in (Q,2Q], Q between fixed positive powers of X and <=sqrt(X), write A(chi)=sum_{p in S}chi(p). By character orthogonality the signed defect E_Q=sum_q (M_q-S/(q-1)) equals sum_q 1/(q-1) sum_{nonprincipal chi} conjugate(chi(-2)) A(chi). All nonprincipal characters at a prime modulus are primitive. Cauchy and the multiplicative large sieve (https://kskedlaya.org/ant/chap-largesieve2.html, eq.16.2.1) give
|E_Q| <= (sum_q (q-2)/(q-1))^(1/2) (sum_q 1/(q-1) sum_chi |A(chi)|^2)^(1/2)
<< sqrt((X+4Q^2) S/log Q) << X/log^(3/2) X.
This is larger than S by a factor of order sqrt(log X), even for one dyadic block. This demonstrates failure of this direct bound, not a lower bound for the actual error, nor an impossibility theorem for stronger large-sieve techniques.

## Spectral obstruction (independent of the preceding bound)
For z>=3, W=product_{p<=z}p, rho=phi(W)/W, f(n)=1_{gcd(n,W)=1}/rho, and C_z(h)=W^(-1)sum_{n mod W}f(n)f(n+h). CRT gives
C_z(h)=product_{p<=z}(1-nu_p(h)/p)/(1-1/p)^2
where nu_p(h)=1 if p|h and 2 otherwise.
The sequence C_z is positive definite with positive Fourier measure mu_z (the squared discrete Fourier coefficients of f, supported on fractions k/W). C_z(0)=1/rho=O(log z), 0<C_z(2)<=2.
For X large choose z=(log X)^2, D=log X-1-C_z(0). Define
K_X(h)=C_z(h)+D*1_{h=0}-C_z(2)*1_{|h|=2}.
This is positive definite since its Fourier measure is
mu_z + (D-2*C_z(2)*cos(4*pi*t)) dt,
which is nonnegative when D>=2*C_z(2), true for all sufficiently large X. K_X(0)=log X-1, K_X(2)=0. All other nonzero coefficients are unchanged. Uniformly for even 0<|h|<=X, h!=2, C_z(h)/S(h)=1+o(1) where S(h) is the usual infinite prime-pair singular series: omitted log factors at p not dividing h are O(sum_{p>z} p^-2)=O(1/z); at p dividing h are O(log X/(z log z)). Odd h have zero coefficients. Thus the correct diagonal scale and all other Hardy–Littlewood coefficients (uniformly in this sense) coexist with zero gap-2 coefficient. Fejer smoothing gives nonnegative trigonometric polynomials, with coefficient multiplier (1-|h|/N)_+, and keeps the gap-2 coefficient zero.
This is an abstract spectral countermodel, not the Fourier spectrum of the actual von Mangoldt function, and does not claim nonnegative prime-supported coefficient realizability. Positivity, local factors, and the other correlation coefficients alone cannot force the missing coefficient. A successful spectral proof must use additional arithmetic structure.

## Executed finite regression
Independent FFT of periodic indicators and direct CRT counts agreed for all 32,586 residues across z=3,5,7,11,13 (W=6,30,210,2310,30030). Numerical eigvalsh of 128x128 Toeplitz matrices for (X,z)=(10^6,7),(10^12,13),(10^24,19),(10^100,31) gave minimum eigenvalues 5.8118653095,19.2096402954,46.6892718557,221.5702889265 respectively. Other coefficients unchanged exactly as constructed. These numerical tests are not the proof; positivity follows from the displayed Fourier measure. No full proof obtained.

Minimal reproduction (Python NumPy and SymPy):
```python
import numpy as np, math
from sympy import primerange
for z in [3,5,7,11,13]:
    ps=list(map(int,primerange(2,z+1))); W=math.prod(ps); n=np.arange(W)
    f=(np.gcd(n,W)==1).astype(float)
    count=np.rint(np.fft.ifft(np.abs(np.fft.fft(f))**2).real).astype(int)
    expected=np.ones(W,dtype=int)
    for p in ps: expected*=np.where(n%p==0,p-1,p-2)
    assert np.array_equal(count,expected)
for X,z in [(10**6,7),(10**12,13),(10**24,19),(10**100,31)]:
    def corr(h):
        return math.prod((1-(1 if h%p==0 else 2)/p)/(1-1/p)**2 for p in primerange(2,z+1))
    h=np.arange(128); k=np.array([corr(int(j)) for j in h]); k[0]=math.log(X)-1;k[2]=0
    assert np.linalg.eigvalsh(k[np.abs(h[:,None]-h[None,:])])[0]>0
```
