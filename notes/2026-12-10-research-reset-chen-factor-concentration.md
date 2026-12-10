# Research audit: parity parameter and arithmetic concentration of Chen factors

Status: no proof of twin-prime infinitude; no claim of novelty. A rigorous consequence of classical upper sieve and the strong Chen theorem is derived below. The earlier conditional spectral endpoint and finite factor-moment formulas are retained, but their relevance to a positive lower bound is downgraded: no independent signed remainder estimate has been found.

## Primary sources checked
* Green–Tao, Restriction theory of the Selberg sieve, with applications (2006), p.165, Theorem 6.1 and footnote 3: https://www.numdam.org/item/JTNB_2006__18_1_147_0.pdf . Strong Chen primes on (N/2,N], factors >p^(3/11). The theorem uses an unspecified positive absolute constant; footnote distinguishes the earlier cumulative version. Do not assign a numerical value to this constant.
* Ford–Maynard, On the theory of prime-producing sieves, https://www.ford126.web.illinois.edu/wwwpapers/prime-producing-sieves.pdf , Theorems 2.1, 2.7: lower bound follows only from their precise Type I/II hypotheses and boundedness/comparison assumptions; these have not been proved for our shifted prime sequence.
* Bombieri asymptotic sieve, as explained in Tao, 17 July 2016, https://terrytao.wordpress.com/2016/07/17/notes-on-the-bombieri-asymptotic-sieve/ , equations (7)–(8). Under EH, parity parameter delta_x can be zero; no claim that EH is proved.
* Ford, sieve notes, https://ford126.web.illinois.edu/sieve2023.pdf ; classical Selberg upper bound in dimension two. Only the uniform upper estimate, not a prime-pair asymptotic, is used here.
* Current roughness papers, including Ratliff deposits, have not been verified and are not admitted as inputs.

## Reassessment of previous strongest claims
Read existing notes: zeta-unconditional-reflection-cutoff (blob e14bd572697692a3518433c30262a76f6e28de1b), rough-factor-moment-proof-audit (d78cbb49e90045e24e3c1c9ca98754fc0504001d), polynomial-roughness-mobius-transfer (9b176fd70de078bfbbe2f0cee2f077763e646d16). This is a targeted audit, not a complete independent verification of every historical theorem.
Under EH and the hypothesis of finitely many twins, Bombieri's parity parameter tends to zero because the prime-prime von Mangoldt sum is o(x) (prime powers cost O(sqrt(x) log^2 x)). For any fixed roughness a>0, the weighted count of products of three distinct primes, all factors >=n^a, shifted by a prime, is o(x/log x) by the odd-factor case of Bombieri's factor-distribution theorem. To apply its continuous-test formulation choose a nonnegative smooth majorant supported away from zero exponents, equal to one on the compact rough simplex. On a dyadic interval divide by log x to obtain N3=o(x/log^2 x). Hence the previously derived correction 0<=P_theta+P_(1+a-theta)<=2N3 is itself o(x/log^2 x) in this adverse conditional scenario. The numerical recovery of loss does not exclude it. This conclusion is conditional on EH; it does not assert EH or the adverse hypothesis is true. The positive spectral limsup criterion is sufficient for a quantitative lower bound on a subsequence, stronger than mere infinitude; it is not established by positivity of the other terms. No signed Type II estimate or new lower bound on actual twin count obtained.

## Uniform independent arithmetic consequence
Let a=3/11. Write T_X for twins with X<p<=2X and C_X for strong Chen primes in that range (p+2 prime or product qr, q<=r both >p^a). Theorem 6.1 supplies C_X>=c X/log^2 X for some c>0 and all sufficiently large X.
For any prime s>=X^a for which a factorization p+2=sr with r>=X^a is possible, s<=(2X+2)/X^a. Put Y=X/s, so Y>>X^a. The cofactor r lies in an interval of length O(Y), is comparable to Y, and both forms r and sr-2 must be prime. Apply the standard two-dimensional Selberg upper sieve with z=Y^(1/10). For sufficiently large X, s>z (indeed Y<=X^(1-a)). For every odd prime l<=z, the two distinct forbidden residue classes of r(r s-2) modulo l are 0 and 2/s; for l=2 there is one. Both prime values exceed z, and for squarefree d composed of these l the count in an interval of length O(Y) is its expected CRT main term plus O(2^omega(d)). These are precisely the uniform ordinary upper-sieve inputs: the local product is O(log^-2 z) and the standard Selberg level/error estimate is O(Y/log^2 Y) (one may decrease the fixed exponent of z if needed). Thus uniformly in s
deg_X(s) := #{r prime: X<sr-2<=2X, r>=X^a, sr-2 prime} <= C X/(s log^2 X)
for an absolute C. This uses no unproved distribution theorem for primes in progressions and the large coefficient s does not affect the constants. The square s=r may be included in this upper bound.
For every X-dependent set B of primes the number of Chen semiprimes with smaller factor in B is therefore <= C X/log^2 X sum_{s in B, X^a<s<=sqrt(2X+2)} 1/s. This is a genuine bound on actual primes, not synthetic labels.
In particular remove lower and upper exponent strips of widths eta: q<=p^(a+eta) or q>=p^(1/2-eta). Their reciprocal mass is at most
log((a+eta)/a)+log((1/2)/(1/2-eta))+o(1)
by prime Mertens, using p in (X,2X]. Choose fixed eta>0 with eta<(1/2-a)/2 and C times the displayed constant <c/4, possible by continuity at zero. Then for sufficiently large X
#{p in C_X: p+2 prime OR p+2=qr, p^(a+eta)<q<p^(1/2-eta), q<=r} >= (c/2) X/log^2 X.
Thus the qualitative exponent in the cited strong Chen theorem can be increased strictly while simultaneously excluding nearly equal semiprime factors. No numerical eta or record claim. This conclusion follows directly from known theorems; novelty not established.

Further, either T_X>=c X/(4 log^2 X) or there are >=c X/(4 log^2 X) such semiprime shifts. Regard each distinct unordered pair {q,r} as an edge of a graph on primes; there are no loops since q<p^(1/2-eta). The maximum degree is <= C X^(1-a-eta)/log^2 X since all factors exceed X^(a+eta). Greedily selecting an edge and removing all incident edges deletes at most twice that maximum degree. Therefore in the second case there exist >> X^(a+eta) distinct strong Chen primes whose shifts are pairwise coprime. This is an unconditional dichotomy; it does not exclude its semiprime branch.

## Finite independent regression
Local run of experiments/chen_factor_concentration/audit.py, exact integer exponent tests, SPF sieve to 20000002. For X=100000 independently enumerated all prime products and matched the classified shifted primes exactly.
X | twins | strong semiprimes | remaining semiprimes after removing both strips eta=1/50 | greedy pairwise-disjoint-factor matching size (all strong semiprimes)
100000 | 936 | 820 | 683 | 62
1000000 | 6702 | 5965 | 4965 | 165
4000000 | 21758 | 20504 | 16874 | 308
10000000 | 48427 | 45800 | 37404 | 453
The eta=1/50 choice is only a finite test, not the analytic eta (which depends on unknown c,C). The greedy finite matching uses all strong semiprimes, not only the retained strip, and is not a maximum matching. No extrapolation. No CI rerun requested: the finite script was executed locally and the central obligation is analytic. Reproducibility does not change mathematical status.
