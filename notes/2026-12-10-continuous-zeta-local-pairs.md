# Continuous prime pulses and local zero-pair reduction

Status: elementary exact-support construction; unconditional same-sign cancellation; RH-conditional tail, localization and diagonal evaluation. No proof of twin-prime infinitude, no novelty claim. Prior discrete-square-root result and data are retained. The change of smoothing means individual spectral terms are not equal to the old discrete terms.

Literature: Korevaar, Prime pairs and Zeta's zeros, arXiv:0806.0934, Theorem 3.4 and Section 8, already reduces a different Tauberian double sum under RH to |gamma-gamma'|<sqrt(gamma). https://arxiv.org/abs/0806.0934 . Conrey–Keating, Pair correlation and twin primes revisited (2016), https://doi.org/10.1098/rspa.2016.0548 . Thus localization is not new as a general idea; the logarithmic cutoff below concerns a different localized integral and is not claimed to improve their theorems.

## Construction
Let c=1/20, h=c/X, b_j the probability density of the sum of j independent Uniform[-1,1] variables, k=3b_4. Then integral k=3 and I=integral k^2=9b_8(0)=151/70 (exact convolution polynomial). Let w>=0 be a nonzero C-infinity function of compact support in (1,3/2), or smooth on R supported on the closed interval with all derivatives vanishing at its endpoints. Write v(u)=w(u)/(c u I), P_X(x)=sum_{m>=1} Lambda(m) k(log(m/x)/h). On the support of v(x/X), any contributing m satisfies |m-x|<0.31 for sufficiently large X, and the same holds at x+2. Thus two nonzero pulses necessarily have integer centers m and m+2. Put x=m exp(-ht); then t in [-4,4] and log((m+2)/(x+2))/h=t+O(1/X) uniformly. Because k is Lipschitz and v(x/X) dx=-w(x/X)dt/I, each pair's integrated kernel weight is w(m/X)+O(1/X). Summing even the trivial bound O(X log^2 X) for weighted pairs gives
J_w(X)=sum_m w(m/X)Lambda(m)Lambda(m+2)
=integral v(x/X)P_X(x)P_X(x+2)dx+O(log^2 X).
Replacing Lambda with prime-only weights in J_w costs O(sqrt(X) log^2 X)=o(X). This relation holds without RH.

Mellin explicit formula, by compact support and order-four decay:
P_X(x)=A(x)+U(x)+conj(U(x)),
A(x)=3h x(sinh(h)/h)^4 - sum_{j>=1} 3h x^(-2j)(sinh(-2jh)/(-2jh))^4,
U(x)=-sum_{rho:gamma>0} B_h(rho)x^rho,
B_h(s)=3h(sinh(hs)/(hs))^4.
The zero sums are absolutely convergent at each fixed X on the compact x-range. Multiplicity is counted by indexed zero entries throughout.
A(Xu)=3cu+O(X^-2) uniformly. Against any fixed smooth test f in the u interval, the pulse integral equals (3h/X)sum_m m Lambda(m) f(m/X)+o(1), by the same change of variables, and tends to 3c int u f(u)du by PNT. The shifted pulse has the same limit. Thus normalized mixed linear terms involving A and Z=U+conj(U) tend to zero; normalized pole-pole term tends to M=(9c/I)int u w(u)du.

## All same-sign pairs negligible unconditionally
After x=Xu substitution, each normalized integrated positive-positive pair is B_h(rho)B_h(rho') X^(rho+rho') times
integral v(u) u^beta (u+2/X)^beta' exp(i[gamma log u+gamma' log(u+2/X)])du.
The phase derivative is comparable to gamma+gamma', all higher phase derivatives are O_j(gamma+gamma'), and the smooth amplitude derivatives are uniformly bounded (0<beta,beta'<1). Repeated integration by parts gives O_N((1+gamma+gamma')^-N). Also |B_h(rho)|<=C h uniformly. Therefore the absolute integrated normalized term is bounded by C_N X^(beta+beta'-2)(1+gamma+gamma')^-N. For any fixed pair beta+beta'<2, this tends to zero; the summable majorant follows from N(T)=O(T log T), e.g. N>=5. Dominated convergence proves
(2/X)Re integral v U(x)U(x+2) dx=o(1)
unconditionally. Under RH its bound is O(1/X). This eliminates all same-sign terms in the continuous construction, not just the equal-index sum frequency in the prior discrete construction. It does not show that those terms vanish under arbitrary unsmoothed lattice sampling.

## RH-conditional high-height tail and logarithmic near-pair cutoff
Assume RH. For R>=X, a dyadic block of U(Xu) has coefficient a_gamma=-B_h(1/2+i gamma)X^(1/2+i gamma), size O(X^-1/2 (X/R)^4). On a fixed compact u interval slightly larger than [1,3/2], insert a fixed nonnegative smooth majorant. The Gram kernel of u^(1/2+i gamma) is O((1+|gamma-gamma'|)^-2). Each absolute row sum is O(log R) by N(t+1)-N(t)=O(log(t+2)); Schur's bound therefore gives
||U_(R,2R] (X dot)||_2^2 << log R sum |a_gamma|^2 << log^2 R (X/R)^7.
Minkowski over dyadic blocks gives tail L2 norm << log T (X/T)^(7/2) for T>=X. The same applies to the shifted range. For T=X log X this is O(log^(-5/2) X). The full real Z has L2 norm O(sqrt(log X)) by disjoint pulses and sum Lambda^2<<X log X. In using this tail bound for the quadratic Z correlation, replace both real Z factors first; the error is O(log^(-2) X) by Cauchy. No unproved bound for the full complex U norm is needed. The same-sign term remains O(1/X) with the finite height cutoff.

For the surviving positive-negative pairs at heights <=T, let Delta=gamma-gamma'. If |Delta|>4 log X, derivative of phase
gamma log u-gamma' log(u+2/X)
is Delta/u+2gamma'/(X u(u+2/X)), has magnitude comparable to |Delta|, and higher derivatives are O_j(|Delta|). Repeated integration by parts gives O_N((1+|Delta|)^-N). Under RH coefficient product is O(1/X). For each gamma, unit difference bins contain O(log T) partners. Summing over gamma<=T yields total absolute normalized far-pair bound
<< (T/X) log^2 T (log X)^(1-N) = O(log^(4-N) X),
hence o(1) with N=6. Only gamma,gamma'<=X log X, |gamma-gamma'|<=4 log X are needed at main-term precision in this smoothing. This is a sufficient cutoff, not asserted optimal. In the equal-index diagonal the height truncation can also be removed: absolute normalized tail << log T (X/T)^7 under RH.

## RH-conditional diagonal
For each x=Xu and positive ordinate, the equal-index opposite-sign contribution is
18h^2 sqrt(x(x+2)) sum_{gamma>0} |sinh(h/2+ih gamma)/(h/2+ih gamma)|^8 cos(gamma log(1+2/x)).
Put b=log(1+2/x)/h>8 and t=h gamma. Riemann–von Mangoldt plus integration by parts changes the sum into (2 pi h)^-1 integral_0^infty g_h(t)cos(bt)log(t/(2 pi h))dt with error O(log X), uniformly. Here g_h(t)=|E exp((h/2+it)S_4)|^2 with S_4 sum of 4 uniforms. Its inverse Fourier measure has support [-8,8]; the constant-log part vanishes. The Abel-regularized cosine transform of log t is -pi/(2r) for r>0 (differentiate the gamma-cosine transform). With independent S,S' distributed as S_4, all frequencies b+S-S' stay strictly positive, so the log integral is -pi/2 E[exp(h(S+S')/2)/(b+S-S')]. Dominated convergence and integration against v yield normalized diagonal limit
-D=-(9/(2I)) int w(u) E[1/(2/(cu)+S_8)]du.
The support of S_8 gives D/M <= 1/[4(1-6c)] = 5/14 for c=.05. In particular M-D>=9M/14>0. This positivity requires no numeric quadrature.

## Remaining obligation
Under RH the exact smoothed correlation reduces to
J_w(X)/X=M-D+K_local(X)+o(1),
where K_local is the normalized opposite-sign distinct-index sum at gamma,gamma'<=X log X, |gamma-gamma'|<=4 log X, with the original complex phases and amplitude weights. If multiplicities occur, distinct indices at the same ordinate remain included in K_local. The one-sided bound limsup K_local>-(M-D) would suffice for twin-prime infinitude under RH. No such bound has been proved. Neither the usual pair-spacing distribution alone nor independent finite zero blocks furnish this bound: the kernel depends on absolute height relative to X and the phase exp(i(gamma-gamma')log X), as well as on difference. The previous positive finite cross term is not a proof of asymptotic positivity.

For numeric w(u)=exp(1-1/[1-(4u-5)^2]) inside (1,1.5), zero outside, independent local quadrature gave M=.07867831158292489, D=.01972218217458118, M-D=.05895612940834371. Direct vs continuous arithmetic normalized correlation: X=100 (.33264558490917856,.33524505511023805); 1000 (.3839021882780226,.3842088914780042); 10000 (.3481882483181869,.34821627957914664); 100000 (.39941510637280864,.39941832981167175); 1000000 (.40633055736838236,.4063308846260699). These are ordinary numerical quadratures, not certified intervals.

## CI
experiments/zeta_twin_local_pairs/audit.py, workflow zeta-twin-local-pairs.yml, uses exact archived SHA256 3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632 from run 48569544048. Independent matrix jobs X=100,300,600 test both T=64X and T=X log X, and X=100 repeats a finer quadrature mesh. Prefix sums evaluate every ordered near pair at selected difference thresholds, and include signed remainders. The finite height ratios and mesh precision are diagnostic choices, not asymptotic or proof requirements. Check actual run outputs before claiming verification.
