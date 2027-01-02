# Adversarial provenance and target-aware observation design

This is a deterministic module over explicitly supplied candidate worlds. It
does not estimate source reliability, assign a confidence score, establish that
the listed worlds are exhaustive, or infer empirical model behavior.

## Finite target recovery

A `World` has a target label and one or more possible prediction profiles. A
profile is a mapping from prospective observation IDs to outcomes; multiple
profiles represent correlated ambiguous predictions. A missing key or `None`
is a partial/unknown prediction and cannot separate worlds. A world with no
profiles is inconsistent and is reported as excluded. Known outcomes filter a
world only when every profile contradicts them outside every allowed failure
pattern. The audit reports `INCONSISTENT` if that leaves no worlds.

`groups` maps provenance-group IDs to observation IDs. Groups may overlap;
copies sharing an origin should be assigned to that same group. Any
observation omitted from all groups is treated as uncorruptible, so callers
must list every potentially corruptible observation. Failure
patterns are sets of group IDs, either explicitly supplied, enumerated as all
sets of at most `k`, or paired explicitly for asymmetric budgets. Explicit
pairs are checked in both orientations because candidate worlds have no
inherent left/right identity. The failed observations for a pattern are the
union of its groups' members.

When `audit_worlds(..., observations=...)` is given a subset, its status and
witnesses refer only to that subset; the returned `observations` field records
the scope. Omitting a failure budget while nonempty groups are supplied is an
error; use `k=0` to explicitly model no corruption.

For a pair of active worlds with different target labels, every possible
profile pair and every admissible pair of failure patterns must have a
surviving observation at which both outcomes are specified and unequal.
Equivalently, if `F` and `G` are the two failed group sets, a discriminator
must be outside the observations in `F union G`. This is necessary and
sufficient: if no such observation exists, choose compatible profile
outcomes on all surviving observations and let the adversaries supply the
remaining reports. The returned witness identifies both worlds, profiles,
failure patterns, affected observations, and surviving compatible
observations.

Each world/profile-pair/failure-pair also produces a hitting constraint
`sum(x_j for j in D) >= 1`, where `D` is precisely the set of candidate
observations that separate that pair outside the union of failures. Selecting
observations is therefore an exact weighted hitting-set (set-cover) problem.
`minimum_cost_hitting_set` uses branch-and-bound with constraint reduction and
disjoint-constraint lower bounds; `exhaustive_minimum_hitting_set` enumerates
all subsets as an independent oracle for up to 16 candidates. Enumeration is
bounded at 10,000 worlds, 100,000 profiles, 10,000 observations, 100,000
failure patterns, 100,000 pattern pairs, and 100,000 world/profile
comparisons; profile filtering, group expansion, and discriminator checks each
have a 5,000,000-operation bound. Linear matrices are limited to 256 rows or
columns and 10,000,000 dimension-cubed work across failure-pattern cases (so
the effective dimension is the smaller of 256 and
`floor((10,000,000 / pattern_pairs) ** (1/3))`). Exact optimization has a
default 250,000-node and 5,000,000 counted-work limit; reaching either returns
`LIMIT`, never a false optimality claim. The search work counter covers
per-node constraint scans and branch choices, not wall-clock time.
Preprocessing and constraint-reduction size limits raise `ValueError` before
search. Passing `node_limit=None` disables only the node cap; the work cap
still applies. A `LIMIT` result may have no incumbent selection. An empty
discriminator constraint is reported as `IMPOSSIBLE`.

### Falsifying simple criteria

* Five reports all copied from one origin are not five independently surviving
  sources. If the single provenance group can be corrupted (`k=1`), the group
  union can hide all five reports, leaving two target-different worlds
  indistinguishable. Counting reports alone would miss this.
* With two observations in distinct groups and `k=1`, the two target profiles
  `(0,0)` and `(1,1)` remain separated after deletion of either one group.
  They are nevertheless indistinguishable when one world corrupts the first
  group and the competing world corrupts the second: the union deletes both.
  A one-erasure criterion is therefore insufficient; the pair-of-failure-
  patterns criterion is the relevant one.

Both are executable unit tests, alongside overlapping-group, correlated
ambiguous-profile, partial-observation, and inconsistent-world cases.

## Linear target error

Consider `y = A x + e + u`, unrestricted nuisance state `x`, target
`theta = l.T x`, and an ellipsoidal error `e.T C^-1 e <= epsilon^2` with
symmetric positive-definite `C`. The arbitrary corruption `u` is supported
within the union of failed provenance groups. For a retained row set `R`,
the projection of the full error ellipsoid onto those rows is

`e_R.T C[R,R]^-1 e_R <= epsilon^2`.

This uses the **marginal covariance** `C[R,R]`, not the corresponding
principal block of `C^-1`. Define

`G_R = A_R.T C[R,R]^-1 A_R`

and the quotient/dual norm

`q_R(l) = sup {|l.T d| : d.T G_R d <= 1}`.

It is finite exactly when `l` is in the range of `G_R` (equivalently, it
annihilates every nuisance direction in `null(A_R)`). In that case,
`q_R(l)^2 = l.T G_R^+ l`, where `G_R^+` is the Moore-Penrose inverse.
Thus a singular retained design can still identify the target, while a
non-identifiable nuisance direction makes its worst-case error unbounded.

For a known failure pattern `S`, retain the rows outside `S`; the sharp minimax
absolute target error is `epsilon * q_R(l)`. If the failure location is
unknown, compare any two admissible states: their patterns may be different,
so retain the rows outside `S union T` for every allowed pair `(S,T)`. The sharp
minimax error is the maximum of `epsilon * q_R(l)` over those unions. To see
sharpness, the difference of two admissible noise vectors ranges over the
ellipsoid of radius `2 epsilon`; every such retained-row difference can be
split equally between the two states. The target ambiguity diameter is
therefore `2 epsilon * q_R(l)`, and its minimax radius is half that diameter.
If any allowed union leaves a target-changing null direction, the uniform
error bound is infinite. This minimax statement assumes arbitrary values on
failed rows, no prior restriction on `x`, and an estimator free to use the
midpoint of the feasible target range.

The implementation diagonally equilibrates `G_R`, solves `G_R z = l` with
rank checks, and returns infinity when the system is inconsistent. It uses
standard-library floating-point linear algebra with relative tolerances;
inputs near a numerical rank boundary require higher-precision independent
verification.

### Reproducible exact checks

* With `A=I`, `l=(1,0)`, `C=[[1,.9],[.9,1]]`, `epsilon=1`, and row 2
  corrupted, the retained marginal variance is `C[1,1]=1`, so the target error
  is `1`. Using the principal precision entry instead would give
  `sqrt(1-.9^2)`, an incorrect smaller value.
* For `A=[[1,1],[2,2]]`, `C=I`, and `l=(1,1)`, the retained design is singular
  but `l` is in its row space; `q=1/sqrt(5)`. With `A=[[1,1]]` and `l=(1,0)`,
  the null direction `(1,-1)` changes the target, so the bound is infinite.
* Three independent unit-variance copies of the scalar target, with one
  arbitrary failed group, give error `epsilon/sqrt(2)` when the failure
  location is known. When it is unknown, two competing states may fail
  different groups, leaving one common row, and the sharp bound is
  `epsilon`.
* Two overlapping groups `{row 1,row 2}` and `{row 2,row 3}` can jointly
  erase all three rows in a comparison of two different allowed patterns.
  Although either group alone leaves a row, the unknown-location target is
  not identifiable.

These examples are checked in `tests/test_adversarial.py`.

## Relation to prior work and limits

Fawzi, Tabuada, and Diggavi, [“Secure estimation and control for cyber-physical
systems under adversarial attacks,” arXiv:1205.5073](https://arxiv.org/abs/1205.5073v1),
study arbitrary sparse sensor/actuator attacks, error-correction-inspired
state recovery, and resilience conditions. Mishra, Shoukry, Karamchandani,
Diggavi, and Tabuada, [“Secure State Estimation: Optimal Guarantees against
Sensor Attacks in the Presence of Noise,” arXiv:1504.05566](https://arxiv.org/abs/1504.05566v1),
study noisy dynamical state estimation under sparse sensor attacks, including
optimal error guarantees and a coding-theoretic interpretation of sparse
observability.

Those are state-estimation/sparse-observability results, not evidence that this
repository's specific finite-world, target-functional, overlapping-provenance-
group API is novel. The issue cites both papers; their arXiv abstracts and
indexed text were screened for scope, but direct full-text retrieval was
unavailable here. No issue-specific source-linked research dossier was present
in the checkout; the earlier
[`2026-12-08 literature/provenance audit`](../feedback/2026-12-08-literature-causal-provenance.md)
concerns source dependence, not this adversarial target-recovery theorem. No
priority, exhaustive literature-review, or empirical LLM claim is made.
