# RIE · Evidence refinement

Run `node rie/refinement/tests/refinement.test.mjs` from the repository root with Node 20+. No network, private records or dependencies required.

Import guard and refine from dist/refinement_guard.mjs. Supply reviewed possible states with stable nonempty id and values keyed by fields. A refinement retains a subset of unchanged states. Only set closed to true when the admissible set is known to be exhaustive. Missing claims are unreported. An explicit open claim uses {value:"?",confidence:"offen"}. For specified values use "sicher" or "Vermutung".

Inspect after.markers for support, contradiction and unresolved claims. The spillovers list records new certainty following explicit uncertainty when the state set shrinks and the field projection remains ambiguous and unchanged. Partial narrowing and unchanged state sets have separate lists. An empty set requires review. The witnesses refer to supplied states. Input provenance, completeness and text interpretation require independent review. This tool cannot establish causal influence or intent.

The regression suite includes a genuine cross-field implication and enumerates every nonempty subset refinement of the eight synthetic binary states. The tests cover the finite design only.

## Exact two-proposition relation audit

`relation_audit.mjs` is a separate, dependency-free utility for two propositions
over explicitly supplied finite possible worlds. Run its exhaustive synthetic
regressions from the repository root with:

```bash
node rie/refinement/tests/relation_audit.test.mjs
```

Each world has a stable `id` and Boolean `values`; for example,
`{id:"w0", values:{P:false,Q:true}}`. The caller supplies premise records as
`{id, literals:{P:true}, provenance:{source,actor,time,scope}}` and selects the
logical restrictions to apply with `activePremiseIds`. `auditRelations`
returns every attainable pair (`00`, `01`, `10`, `11`), one world witness per
pair, and separate finite-model predicates for equivalence, incompatibility,
each implication direction, exhaustiveness, and all-four-pair coexistence.
That last predicate means all four truth combinations occur in the supplied
model; it is not a claim of statistical or source independence.
`quantifyPopulation` can construct Boolean proposition values from explicit
finite populations and `forall`/`exists` fields; classical finite semantics
make `forall` true and `exists` false over an empty population.

The exact mathematical result is conditional: for supplied world set `W` and
active premise conjunction `C`, the reported pair set is
`{(P(w),Q(w)) | w in W and w satisfies C}`. Adding a consistent restriction
can only shrink this set and leaves at least one admissible world. An empty
input population and a nonempty population filtered to an empty admissible
model are reported separately; neither gets vacuous relation labels.
`minimalDistinguishingPremises` exhaustively finds a smallest (at most 16
supplied premises) constraint subset that removes a requested pair, with
baseline and remaining witnesses. This is minimal by cardinality in the
provided model, with input order breaking ties.

These are finite-model theorems, not claims about reality or completeness of
the supplied worlds. Provenance matching for source, actor, time, and scope is
reported separately from logical filtering: explicitly selected constraints
are applied even when their provenance does not match the requested context,
and their audit marks that mismatch; missing provenance fields are marked
non-adjudicable as well. The tool does not authenticate sources,
interpret untrusted prose, assign confidence, establish source reliability, or
infer independence from distinct sources. Repeated source identifiers are
reported as shared provenance only. `NO_ADJUDICABLE_PREMISE` is a diagnostic
alongside the finite relation, not a claim that any proposition is false.
The tests compare all 16 possible pair subsets against a separately written
exhaustive oracle, including the empty subset, and cover inconsistent premises,
scope mismatch, shared provenance, premise removal/re-addition, asymmetric
implication, lossy coarse compatibility labels, and intentionally corrupted
outputs. They do not change the existing Horn-support semantics.
