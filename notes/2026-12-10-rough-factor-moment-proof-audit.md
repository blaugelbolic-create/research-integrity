# Cross-cutoff defect and switched factor-moment correction (2026-12-10)

Scope: elementary unconditional identities/inequalities for shifted primes; conditional analytic criterion only. Not a proof of twin-prime infinitude, not a novelty claim. Previous results retained; the simultaneous-residue and Chen roughness audit is not rerun.

## Sources
* Calzado, Integers 26 (2026) A117, Theorem 2, eq. (9)-(10), https://math.colgate.edu/~integers/aa117/aa117.pdf
* Green–Tao, JTNB 18 (2006), p.165, Theorem 6.1 and footnote 3, https://www.numdam.org/article/JTNB_2006__18_1_147_0.pdf
* Ford–Maynard, arXiv:2407.14368, https://arxiv.org/abs/2407.14368
* Runbo Li, arXiv:2611.29075, Theorem 1.1(I)–(IV), https://arxiv.org/abs/2611.29075
* Ratliff v3, https://zenodo.org/records/20383867, not admitted as a proved input; newer version not retrieved.

## Cross-cutoff obstruction
Let X<p<=2X, Y=2X+2, m=p+2, alpha=27/100, z=Y^alpha, b=X^(1/3), and define A and B by least prime factor greater than z and b respectively. All A have at most 3 prime factors counted with multiplicity. For large X, B subset A. Let L=(z,b] and H=(Y^(1-2alpha),sqrt(X)]. Sum incidences of distinct prime divisors over each set and window. Each divisor in H forces a prime cofactor, which exceeds sqrt(X), so M_A(H)=M_B(H). Every member of A\\B has at most two divisors in L, since three would have product <=X<m and there cannot be a fourth factor. Thus M_A(L)<=2(|A|-|B|).
Let ell=sum_{q in L}1/(q-1), h=sum_{q in H}1/(q-1), E_C(J)=M_C(J)-|C|sum_{q in J}1/(q-1). Then
E_B(H)-E_A(H)-h E_A(L)/2 >= h ell |A|/2.
At least one absolute defect >= h ell |A|/(4+h). Limit coefficient log(25/23)log(100/81)/(4+log(25/23))=0.0043028696093. This refutes simultaneous little-o estimates for these three terms, not Calzado's single-cutoff hypothesis.

## Switched correction
For a in (1/4,1/3), use squarefree m and local least-factor cutoff m^a. S_a counts this rough set; S_b at b=1/3 is a subset. Excluding nonsquarefree rough m costs O(X^(1-a)+sqrt X), negligible at the Chen scale. At a=3/11 the local cutoff on m instead of p loses O(X^a) boundary cases: each prime q between p^a and (p+2)^a restricts p to an interval of length two.
Write M_a(J) for number of distinct prime divisor incidences with t=log(q)/log(m) in J subset (0,1/2]. Then a rough m is prime, semiprime or a product of 3 distinct primes. For a triple every factor is <sqrt(m). Hence T=S_a-M_a((a,1/2])+2N3.
For theta<=2/3, P_theta counts unordered pairs of different factors with product <=m^theta. Only triples contribute. The complementary factor has exponent >=1-theta>=1/3. Semiprimes counted in M_a([1-theta,1/2]) have both factors >m^(1/3) (equality cannot occur for squarefree m), and cancel in M_b. Therefore
P_theta=M_a([1-theta,1/2])-M_b([1-theta,1/2]).
For (1+a)/2<=theta<=2/3, set cut=1+a-theta. Two different pair products have exponent sum 1+t_common>1+a. If a pair is <=cut it cannot coexist with another <=theta. If no pair <=cut, at most two pairs <=theta (all three <=2/3 implies identical exponents, impossible for distinct prime factors). Thus P_cut+P_theta<=2N3, and T>=S_a-M_a+P_cut+P_theta. This correction requires only single prime-divisor counts up to sqrt(m), not actual distribution estimates for the pair-product moduli.

At a=3/11, theta=2/3, cut=20/33, J0=[1/3,1/2], J1=[13/33,1/2], Jall=(a,1/2].
Let E_a(J)=M_a(J)-S_a integral_J dt/t. Then
T >= (1-log(11/6)) S_a + log(99/52)(S_a-S_b)
 - [E_a(Jall)-E_a(J0)-E_a(J1)+E_b(J0)+E_b(J1)].
The centering integrals match reciprocal-prime sums asymptotically; joint little-o assumptions at different cutoffs need not be consistent. Only the displayed signed bound is sufficient. No independent estimate for it has been obtained.

## Optimal finite histogram relaxation
For high factors t_i>=1/3, impose additive correction weights 0<=w_i<=2 and w_i+w_j<=2 if lower bin endpoints t_i+t_j<1-a (including loops). This suffices since triples have at most two high factors. In this conservative relaxation, an optimum for nonnegative histogram counts can be chosen monotone: replacing each w_i with the maximum of earlier weights preserves all nested pair constraints. Extreme points are integral in {0,1,2}: a component of nonintegral coordinates with tight pair edges is bipartite, and admits a small alternating +/- perturbation, contradicting extremality. Applying monotone domination to an integral optimum yields two suffix thresholds, with their sum >=1-a if both nonempty. The finite threshold enumeration is exact for this relaxed polytope, not a proof of optimality over arbitrary sieve methods.
Local regressions: 4 scales, largest X=10^7; 13,476 rational-grid inequalities and 120 numerical LP comparisons against exact finite enumeration. At X=10^7, a=3/11, T=48427, S=97451, M=55534, P_cut=1104, P_theta=4375, lower=47396. Code and independently configured CI in experiments/rough_factor_moments. Larger CI requested; check actual logs before declaring it passed.

## Source applicability
Li's bilinear regions in Theorem 1.1 do not cover two prime factors each >X^(3/11): in (I) 7t1+12t2<4 fails, in (II) 16t1+107t2<41/2 fails, (III) requires one factor <=X^(1/5), (IV) one <=X^(1/4). A large advertised total level cannot be applied without its factor geometry. Switching removes this particular product-modulus issue but not the missing distribution estimate for the actual rough shifted-prime sequence.
