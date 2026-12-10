# Zeta / twin primes: diagonal separation, square-root prime windows (2026-12-10)

Scope: exact Mellin identities, unconditional cancellation of the sum-frequency diagonal, RH-conditional evaluation of the difference-frequency diagonal. No proof of twin-prime infinitude, no claim of novelty or rigorous interval-certified numeric accuracy.

Source: Xiumin Ren, Vinogradov's exponential sum over primes, Acta Arithmetica 124.3 (2006), pp.270–271, Theorems 1(i), 2; https://www.impan.pl/shop/en/publication/transaction/download/product/83888 . In particular {sqrt(p)/6} is equidistributed; by partial summation this also holds for Lambda weights, with prime powers negligible. Context: Korevaar arXiv:0806.0934; Goldston–Montgomery; Pair correlation and twin primes revisited (2016), https://pmc.ncbi.nlm.nih.gov/articles/PMC5095450/ . No claim that these papers establish the specific constants below.

Let c=.15, X an even integer, h=c/X, and n range over X<n<=3X/2-2, n=5 mod 6. Let b_j be the density of a sum of j independent Uniform[-1,1] variables. b_4(0)=1/3; its log-scaled kernel is 3 b_4(log(k/n)/h). Since 4h<log(1+1/(3X/2)) for large X, only k=n contributes. The Mellin transform F_n(s)=3h n^s(sinh(hs)/(hs))^4. The classical explicit formula gives Lambda(n)=A(n)+Z(n), with A=F_n(1)-sum_{k>=1}F_n(-2k), Z=-sum_rho F_n(rho). Absolute convergence follows from decay O(|gamma|^-4) for fixed X and N(T)=O(T log T). For finite truncation T>=X, pointwise tail O(X (X/T)^3 log T) unconditionally, O(sqrt(X)(X/T)^3 log T) under RH, with absolute implied constants for this fixed c. These are conservative asymptotic bounds, not numerical interval certificates.

Decompose sum_n Z(n)Z(n+2) using conjugate zero pairs. For each positive ordinate with zero rho=beta+i gamma, the equal-index contribution has two parts:
Dplus=sum_n sum_{gamma>0}2 Re(F_n(rho)F_{n+2}(rho));
Dminus=sum_n sum_{gamma>0}2 Re(F_n(rho) conjugate(F_{n+2}(rho))).
Multiplicity included in the indexed lists. Other terms are K, the cross-index contribution.

## Unconditional Dplus=o(X)
Put m=n(n+2)=(n+1)^2-1. F_n(s)F_{n+2}(s)=H_m(s)=9h^2 m^s(sinh(hs)/(hs))^8. Its test function is 9h b_8(log(k/m)/h). The explicit formula therefore gives Dplus exactly as the sum over n of
H_m(1)-sum_{j>=1}H_m(-2j)-9h sum_k Lambda(k)b_8(log(k/m)/h).
The trivial zeros contribute o(X). The pole sum is (9c^2/6) X int_1^(3/2) u^2 du+o(X).

For the arithmetic term let v=sqrt(k), u=v/X. On the compact support of b_8, v is within O(1) of ell=n+1, an integer multiple of 6, and
log(k/((ell)^2-1))/h = 2(v-ell)/(cu)+O(1/X), uniformly. The density b_8 is Lipschitz and the support intervals are disjoint for c=.15. The replacement and the O(1) endpoint strips in v cost o(X) after the outer 9h factor (use PNT for total mass and a trivial O(X log X) bound on the endpoint strips). The periodic weight in v for fixed u is G(u,v)=sum_{ell in 6Z} b_8(2(v-ell)/(cu)), with mean cu/12. By Ren's equidistribution theorem and the PNT, the joint normalized measure X^-2 sum Lambda(k) delta_(sqrt(k)/X, sqrt(k) mod 6) tends weakly, on 1<=u<=3/2, to 2u du dr/6. This follows first for rectangles by differences of the prime-counting asymptotics and partial summation, then continuous test functions by uniform approximation. Thus the arithmetic term divided by X tends to 9c int_1^(3/2) 2u*(cu/12)du, exactly the pole limit. Hence Dplus=o(X), with no RH.

## RH-conditional Dminus/X limit
Under RH, write b=log(1+2/n)/h, a=n(n+2), and
B_h(t)= (sinh(h/2+it)/(h/2+it))^4.
Then the contribution at n is 18h^2 sqrt(a) sum_{gamma>0}|B_h(h gamma)|^2 cos(h gamma b).
The Riemann–von Mangoldt counting formula, with error O(log(T+2)), and integration by parts replace the zero sum by (1/(2*pi*h)) int_0^infty |B_h(t)|^2 cos(bt) log(t/(2*pi*h))dt with error O(log X), uniformly in n: b stays in a compact interval separated from 8, and the integrand and its scaled derivative are integrable with a logarithmic weight.
Let S,S' be independent sums of 4 Uniform[-1,1]. Then |B_h(t)|^2=E[exp(h(S+S')/2) exp(it(S-S'))]; the tilted difference measure is even and supported on [-8,8]. Since b>8 for all large X, the unweighted cosine integral vanishes by Fourier inversion. The log integral equals
-(pi/2) E[exp(h(S+S')/2)/(b+S-S')].
This follows from the Abel-regularized cosine transform of log t, equal to -pi/(2r) for r>0, uniformly for r bounded away from zero. The compact support ensures that separation; the original sinc-decaying integral is absolutely convergent. Therefore the difference-frequency contribution at n is
-(9/2) h sqrt(a) E[exp(h(S+S')/2)/(b+S-S')]+O(log X/X).
By Riemann summation on the fixed residue class, Dminus/X tends to
-d(c)=-(3c/4) int_1^(3/2) u E[1/(2/(cu)+S_8)]du,
S_8 sum of 8 Uniform[-1,1]. Numerically d(.15)=.006860877553164614 (ordinary 40-point Gauss-Legendre on each density polynomial interval, no certified decimal error). The proof evaluates the diagonal assuming RH; it does not infer RH from finite ordinates.

## Main/linear terms and exact remaining obstacle
A(n)=3c n/X+O(X^-2) uniformly. With the prime number theorem in the two residue classes modulo 6, main/X -> 0.02671875 and linear/X ->0.2278125. For the linear identity substitute Z=Lambda-A; no pair conjecture is used. Combining Dplus and Dminus yields under RH
(1/X) sum_n Lambda(n)Lambda(n+2)=0.247670372446835...+K/X+o(1).
Nonprime prime powers cost O(sqrt(X) log^2 X)=o(X), so the left is the normalized twin sum. If finitely many twin primes, the cross-index term must converge to -0.247670372446835... under RH. A limsup strictly larger than this value would suffice under RH, but is not proved. The gap is genuine; the exact infinite zero sum encodes the prime pair correlation. The observed positive finite cross term is not a lower bound for arbitrarily large X.

## Reproducibility
First explicit formula run 48569181584 failed at source TLS before calculations. Repaired run 48569544048 succeeded; actual log source was the canonical Odlyzko URL (fallback not used); SHA256 3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632, 100000 ordinates, last 74920.827498994. At X=4000 direct Mangoldt correlation/X=.728859590237151, reconstructed=.7245575083323262; main=.02667025657266529, linear=.22628694439528926, same-zero=-.006911746327184335, cross=.478512053691556. 32 sign-randomization replicates for each scale preserve individual conjugate-pair quadratic terms but change cross and linear terms; mean .017714167978125472 at X=4000. This is a finite intervention, not an alternative zeta function or proof of independence. A second workflow uses the archived table by exact SHA, rather than downloading or rerunning the first analysis, to check Dplus against the independent arithmetic calculation and record the cross-height band matrix. See experiments/zeta_twin_diagonal. Verify its actual run logs before claiming completion.


## Completed second CI receipt
Run https://github.com/blaugelbolic-create/research-integrity/actions/runs/48570474611, job 149236810402, completed successfully. It reused the first run's archived zero table, SHA verified. Actual log outputs:
X | Dminus/X | Dplus/X (finite zero sum) | Dplus/X (independent arithmetic sum)
--- | --- | --- | ---
100 | -0.006016408605164667 | -0.0002599217623425417 | -0.00025992176039138395
500 | -0.006653395859565047 | 0.000027879337873581613 | 0.000027879337288416196
1000 | -0.006773738872928802 | 0.0002409526947593815 | 0.00024095269508957363
2000 | -0.0068086925179462274 | 0.0001104014432235335 | 0.00011040145513463644
4000 | -0.006839035524895417 | -0.00007271080229124275 | -0.00007271078435941651

Largest absolute difference in Dplus is <1.8e-11 in these 5 double-precision tests, not certified interval arithmetic. Dminus trend agrees with predicted RH-conditional limit -0.006860877553164641, not a proof of RH. For X=4000 the five bands [0,2X],(2X,4X],(4X,8X],(8X,16X],(16X,T] contribute total between-band .3131892714257443, within-band .15841103593862743 (includes same-zero diagonal), cross-index .4785120536915584. Removing same-zero diagonal from within-band gives .1653227822658141. Between-band terms account for ~65.45% of cross-index term in this finite experiment. No asymptotic positivity inferred. All valid prior results retained; no further CI rerun triggered by this receipt.
