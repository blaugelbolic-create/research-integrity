# Unconditional smooth-height cutoff and reflection diagonal for the twin-prime pulse (2026-12-10)

Status: self-derived mathematical reduction, unconditional; numerical regressions executed; independent proof audit and novelty unresolved. No proof of twin-prime infinitude. Preserve previous RH-conditional sharp-cutoff reduction and earlier discrete square-root identity (different smoothing). The new result uses a smooth multiplier and includes all real parts; do not identify a same-index diagonal with the new reflection diagonal in the absence of RH.

Literature: Korevaar, Prime pairs and Zeta's zeros, https://arxiv.org/abs/0806.0934; Conrey–Keating, Pair correlation and twin primes revisited, https://arxiv.org/abs/1604.06124; Keating–Smith, Twin prime correlations from the pair correlation of Riemann zeros, https://arxiv.org/abs/1903.07057, introduction and equations (1.2)–(1.13), explicitly a formal/heuristic inversion, including lower-order terms; Goldston's Montgomery function and related results do not furnish the signed lower bound here. General explicit formula, Riemann–von Mangoldt counting estimate, Plancherel, Cauchy estimates used as classical inputs. No claim that these specific statements are absent from all prior work.

## Setup retained
c=1/20, h=c/X, k=3 b_4 (density of sum of 4 iid Uniform[-1,1]), I=int k^2=151/70. Use w(u)=exp(1-1/[1-(4u-5)^2]) on (1,1.5), 0 outside, v=w/(cuI).
P_X(x)=sum Lambda(n) k(log(n/x)/h)
=A(x)+Z(x), Z=U+conj U, U=-sum_{gamma>0} B_h(rho)x^rho,
B_h(s)=3h(sinh(hs)/(hs))^4.
A(x)=B_h(1)x-sum_{j>=1}B_h(-2j)x^-2j. Use the complete multiset of nontrivial zeros with 0<beta<1; no RH. Absolutely convergent for fixed X on compact x-range. On the chosen interval pulses do not overlap neighboring integer centers. As previously proved, J_w(X)=sum_n w(n/X)Lambda(n)Lambda(n+2)=int v(x/X) P_X(x)P_X(x+2) dx+O(log^2 X). The prime-only twin sum differs by O(sqrt X log^2 X). After division by X the mixed A-Z terms are o(1) by PNT, main A-A tends to M=9c/I int u w(u)du. The normalized same-sign U-U term is o(1) unconditionally by the previous nonstationary-phase proof; this remains true after any bounded real height multiplier tending to 1 at fixed heights (same summable majorant).

## 1. Localized Fourier multiplier removes RH from high-height cutoff
Use logarithmic variable y=log(x/X), take a fixed C-infinity compact cutoff chi equal to 1 on [0,log(1.5)+epsilon] and a slightly larger compact neighborhood on which pulses remain disjoint, e.g. support inside (-.22,.68) for large X. Let f(y)=chi(y) Z(Xe^y). k is a cubic spline in H^3; derivatives up to weak order 3 have finite L2 norm. Each pulse has width O(h) in y. Disjointness and sum_{n~X} Lambda(n)^2 << X log X give ||f^(j)||_2 << X^j sqrt(log X) for 0<=j<=3. The A term has bounded derivatives on this support. These are unconditional.
Take even real Lipschitz m with 0<=m<=1, m=1 for |t|<=1, m=0 for |t|>=2. Let Q_T be the Fourier multiplier m(xi/T) in the angular-frequency convention. By Plancherel,
||f-Q_T f||_2 << T^-3 ||f'''||_2 << (X/T)^3 sqrt(log X).
Write f=-sum a_rho chi(y)e^(beta y+i gamma y) with a_rho=B_h(rho)X^rho. Uniformly for beta in [0,1], chi(y)e^(beta y) has rapid Fourier decay and bounded weighted Fourier L2 norms. For a single exponential, Plancherel and the Lipschitz multiplier give
||Q_T(chi e^(beta y+i gamma y))-m(gamma/T)chi e^(beta y+i gamma y)||_2 << 1/T.
When |gamma|<=T/2, m(gamma/T)=1 and the difference only involves Fourier frequencies relative to gamma of magnitude >=T/2; hence it is O_N(T^-N) for each fixed N.
The elementary bound |a_rho| << (1+|gamma|/X)^-4 follows from 0<beta<1 and h=c/X. By N(t)=O(t log(t+2)), the sum of all absolute coefficients is O(X log X), and for T>=X the sum over |gamma|>T/2 is O(X^4 T^-3 log T). Absolute convergence justifies application of the bounded multiplier termwise. Summing the commutator estimates gives
||Q_T f - chi Z_T(Xe^y)||_2 << X log X T^-N + (X/T)^4 log T,
where Z_T=-sum m(gamma/T)B_h(rho)x^rho, with support |gamma|<=2T.
Combining, for T>=X (absorb the first small term),
||chi(Z-Z_T)(Xe^y)||_2 << sqrt(log X)(X/T)^3 + (X/T)^4 log T.
Choose T=X sqrt(log X). This is O(log^-1 X). Change variables from y to u=e^y and shift x to x+2 on the compact interval (bounded Jacobians). The full Z has local L2 norm O(sqrt(log X)) from the arithmetic pulse argument, and Z_T also by triangle. Thus the normalized correlation error replacing both Z factors is O(log^-1/2 X). No RH or density hypothesis. This is a soft asymptotic bound, not a certified finite tail estimate; the constant depends on fixed c and chi.

## 2. Unconditional polylogarithmic pair localization
For U_T(x)conj(U_T(x+2)), put y=log u, Delta=gamma-gamma'. In the normalized integral, the phase is e^(i Delta y) times exp(-i gamma' log(1+2e^-y/X)); global phase exp(i Delta log X) has unit modulus. The amplitude includes w(e^y), fixed analytic factors e^(beta y)(e^y+2/X)^beta', and the latter shift phase. The powers with beta,beta' in [0,1] and logarithms are analytic with uniform bounds in a fixed complex neighborhood of the compact y interval, apart from the shift phase bound exp(C T/X)=exp(C sqrt(log X)).
The cutoff w(e^y) is Gevrey order 2: for y inside its support let d be distance to either endpoint, use a complex disk radius epsilon*d. Its analytic denominator 1-(4e^z-5)^2 is comparable to d on this disk, with real part of reciprocal >=c0/d by a fixed small epsilon; the bound on w is C exp(-c0/d). Cauchy's estimate gives derivative bound C r!(epsilon d)^-r exp(-c0/d) <= C A^r(r!)^2 after optimizing over d; the zero extension is smooth. The same disk estimate for the product with the analytic factors gives L1 derivative bounds C exp(C sqrt(log X)) A^r(r!)^2. Integrate e^(i Delta y) by parts r times, choosing r proportional to sqrt(|Delta|), to obtain kernel bound C exp(C sqrt(log X)-c1 sqrt(|Delta|)).
All coefficients |a_rho| are O(1), and the number of ordered pairs at heights <=2T is O(X^2 log^3 X). Thus choosing L=C_* log^2 X for some sufficiently large fixed C_* (e.g. such that c1 sqrt(C_*)>3) eliminates |Delta|>L with o(1) normalized absolute error. Alternatively L=log^3 X needs no chosen constant and also works asymptotically. The fixed C_* is not numerically evaluated. This bound does not require RH; it is weaker in difference width than the prior RH-conditional O(log X) cutoff. The two results are compatible and both retained.

## 3. Replace RH same-index diagonal with reflection pairing, unconditionally
The functional equation and conjugation imply the involution rho -> iota(rho)=1-conj(rho) within positive ordinates, preserving multiplicities. Choose a bijection of reflected copies for repeated off-line zeros; on the critical line take each index to itself. For the opposite-sign pair sum remove exactly one ordered pair per index, namely (rho,iota(rho)). These pairs all have Delta=0 and lie in the retained band. Off-line equal-index pairs not selected by this rule remain in the remainder. Under RH this is precisely the old equal-index diagonal.
The corresponding normalized reflection contribution R_X is
2 Re int v(u) sum_{gamma>0} m(gamma/T)^2 B_h(beta+i gamma) conjugate(B_h(1-beta+i gamma)) (Xu)^beta (Xu+2)^(1-beta) exp(-i gamma log(1+2/(Xu))) du.
In particular the sum of the two real exponents is exactly 1, independent of beta.
Replace beta by 1/2 in each reflection pair, not in other pairs. Uniformly in gamma, B_h=O(h), its first and second beta derivatives are O(h^2), O(h^3) by the integral representation B_h=3h E exp(h rho S_4). Write the product of the powers as sqrt(x(x+2)) exp((beta-1/2)log(x/(x+2))); the logarithm is O(X^-1). Thus the first beta derivative of the complete pair coefficient is O(X^-2) and the second O(X^-3). The height factor is unaffected by beta. Since each reflected index is present, average the terms at beta and 1-beta; their first-order Taylor errors cancel. The total error replacing by beta=1/2 is O(N(2T) X^-3)=O(X^-2 log^(3/2) X). This replacement is an estimate on selected terms, not an assertion about zero locations.
In the resulting critical-line-shaped diagonal, remove the smooth multiplier: absolute error from ordinates >T is O(log T (X/T)^7)=o(1), by Riemann–von Mangoldt and |B_h|<<h(1+h gamma)^-4. The remaining zero-counting integral depends only on the ordinates with multiplicities, not on RH. Reuse the previously derived cosine-log calculation:
b=log(1+2/x)/h>8, S_4 and S'_4 independent sums of 4 uniforms. With g_h(t)=|E exp((h/2+it)S_4)|^2, RvM and integration by parts replace sum_{gamma>0} g_h(h gamma) cos(bh gamma) by (2 pi h)^-1 int_0^infty g_h(t)cos(bt)log(t/(2 pi h))dt + O(log X), uniformly in x. The constant-log cosine transform vanishes (support of S_4-S'_4 in [-8,8]); Abel-regularized cosine-log transform at positive r gives -pi/(2r). Consequently
R_X -> -D, D=(9/(2I)) int w(u) E[1/(2/(cu)+S_8)]du,
S_8 sum of 8 iid uniforms. The sign and bound D/M<=1/[4(1-6c)]=5/14 follow from S_8>=-8 and u<=1.5. Hence M-D>=9M/14>0. No RH is used in this reflection evaluation. This does not evaluate the *ordinary* diagonal without RH.

## 4. Unconditional endpoint, still obstructed
Let K_rest be 2 Re of the normalized opposite-sign pair sum over both positive ordinates <=2T with |gamma-gamma'|<=L, excluding precisely rho'=iota(rho), and using actual beta,beta', original B_h, m multipliers and exact phase. Then
J_w(X)/X=M-D+K_rest(X)+o(1)
unconditionally. Numerically M=.07867831158292489, D=.01972218217458118, M-D=.05895612940834371, previously computed (not interval-certified). A limsup K_rest>-(M-D) would imply infinitely many twin primes without RH. No such independently proved strict bound exists here. Nonnegativity of J_w yields only a non-strict asymptotic lower bound, which is not progress toward positivity. No model of RH failure can be inferred from stress tests. Same-sign cancellation, truncation and reflection selection do not imply any sign for K_rest. Scientific novelty and independent verification of the full derivation are open.

## 5. Executed finite regression and CI receipts
Run https://github.com/blaugelbolic-create/research-integrity/actions/runs/48586495481, jobs 149294308762 (reflection) and 149294308794 (arithmetic), both success; actual logs retrieved. Uses same archived Odlyzko table as earlier experiments, SHA256 3436c916a7878261ac183fd7b9448c9a4736b8bbccf1356874a6ce1788541632, no re-download. Synthetic reflection stress creates beta=.5+.49*sin(gamma) and 1-beta at each observed ordinate, averaging the two orientations and comparing with the line model at the same ordinates. This does not create valid alternative zeta zeros, and does not change the dataset. At T=32X (m support to 64X; capped by last archived height), results:
X | ordinate count | line model | reflected average | average synthetic same-index term
--- | --- | --- | --- | ---
100 | 6037 | -.01892872335114726 | -.018929036967526194 | -.3998651477530252
300 | 21467 | -.019460093232309444 | -.019460127382709927 | -1.0823334732102126
600 | 47169 | -.019591732805449336 | -.019591741299252192 | -2.0885633061126385
1000 | 83818 | -.01964426869194579 | -.019644271743397064 | -3.3082559384482195
2000 | 100000 | -.019686432633835047 | -.019686433395766728 | -6.224112446071351

All 10 reflection configurations (also T=X sqrt(log X)) succeeded; maximum absolute average difference 8.79391022126641e-7. The asymptotic choice of T still yields poor finite diagonal convergence at small X, e.g. X=2000 line model -.03532034950123397 rather than -.01972218. The cutoff theorem is asymptotic, constants not certified. No extrapolation.

FFT of chi(P-A) at X=100,500,2000,8000; local and CI outputs agree (N up to 2097152). For T=32X, smooth vs hard cutoff at T vs hard at equal maximum 2T:
X | smooth | hard T | hard 2T
--- | --- | --- | ---
100 | .0037936843411064186 | .047068568031158255 | .0015847436294307358
500 | .004429186157928432 | .05516429293138728 | .001850676133503424
2000 | .004874485787039154 | .06093607771095846 | .002036854185084973
8000 | .005314066665376658 | .06640886714705892 | .00222056794674525
The hard cutoff at equal maximal height naturally has lower arithmetic Fourier approximation error. Smoothness is needed for the commutator proof, not for outperforming the hard cutoff at equal support. At T=X sqrt(log X), arithmetic Fourier errors .583624,.664858,.716448,.765791 (large); do not claim numerically accurate reconstruction at this cutoff. The scaled third derivative norms are about 1979–1988 across the four scales; estimated by FFT, not rigorous integration. 36 independent exponential commutator configurations beta=.01,.5,.99, gamma/T=.25,1.3,1.8,2.2, T=128,512,2048; largest T*error per T 6.934964,7.128064,7.141986; low-frequency errors 1.95256e-4,7.06126e-8,1.02769e-13. Numerical results are consistency tests only; all analytic constants are separate from numerical errors.
