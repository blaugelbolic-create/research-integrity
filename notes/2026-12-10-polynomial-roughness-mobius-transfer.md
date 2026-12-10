# Polynomial roughness and the shifted-Mobius transfer attempt

Status: obstructed; no twin-prime proof and no novelty claim.

Source: Lü–Wang–Wu, arXiv:2610.20242, https://arxiv.org/abs/2610.20242, section 2.2, equations (2.1),(2.5), Proposition 2.2. The retrieved version identifies Z=exp((log x)^0.24). Its character–Mellin estimate is for that cutoff, not for x^(3/11). The claimed global shifted-Mobius theorem is treated as a preprint claim, not independently verified here.

Let a=3/11, z=x^a and D=x^(2/5). For large x, 2D<z^2 and D>z, hence all z-rough integers in (D,2D] are prime. Therefore the proposed polynomial-cutoff analogue of (2.5) fails already for the principal character and t=0:
sum mu(d) 1_{P^-(d)>z} = -(pi(2D)-pi(D)) ~ -D/log D.
No estimate O_A(D/log^A x) for arbitrary A is possible.

Even on (x,2x], polynomial roughness yields nonzero signed bias. Let N_j count squarefree z-rough integers with j prime factors. For large x only j=1,2,3 occur; repeated-factor terms contribute zero to mu. The PNT and partial summation over ordered prime factors yield N_1~x/log x, N_2~K2*x/log x, N_3~K3*x/log x, with
K2=log((1-a)/a)=0.9808292530117263;
K3=int_a^(1/3) int_t^((1-t)/2) du dt/[t*u*(1-t-u)]
=int_a^(1/3) log((1-2*t)/t)/(t*(1-t)) dt=0.07620144665024246.
In deriving these integrals the final prime lies in the interval determined by the product of the preceding factors, with its lower bound also at least the preceding factor; exponent-boundary strips may be removed first and then sent to zero. Consequently the signed main term is (-1+K2-K3)x/log x = -0.09537219363851616 x/log x. Nonvanishing follows already from K2<1 and N_3>=0. A single scale-independent centering of mu by a constant cannot both remove this main term and cancel on (D,2D], where it would need to cancel the entire prime coefficient.

Exact finite regression executed with an independent smallest-prime-factor sieve; counts of squarefree rough integers m in (x,2x], then the subset with m-2 prime:
x=10000, floor(z)=12, counts [1033,936,61], shifted [137,135,11], signed -158.
x=100000, floor(z)=23, counts [8392,7433,385], shifted [936,816,53], signed -1344.
x=1000000, floor(z)=43, counts [70435,66046,4532], shifted [6702,6078,419], signed -8921.
The integrals were numerically evaluated by scipy.integrate.quad. These finite counts do not establish shifted asymptotics. Intervals are in m rather than p.

Global sum_{p<=x} mu(p+2)=o(pi(x)), even if the preprint is valid, cannot directly imply twins: deleting O(x/log^2 x) twin contributions preserves that statement. Any transfer requires a new scale-sensitive arithmetic estimate; the paper's cited cancellation estimate cannot simply be extended to the polynomial roughness regime. Chen's theorem does not supply that estimate. No new CI run requested: the obstruction is an elementary proof and the small finite regression was already executed.
