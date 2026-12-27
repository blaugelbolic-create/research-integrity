# RIE · Evidence refinement

Run `node rie/refinement/tests/refinement.test.mjs` from the repository root with Node 20+. No network, private records or dependencies required.

Import guard and refine from dist/refinement_guard.mjs. Supply reviewed possible states with stable nonempty id and values keyed by fields. A refinement retains a subset of unchanged states. Only set closed to true when the admissible set is known to be exhaustive. Missing claims are unreported. An explicit open claim uses {value:"?",confidence:"offen"}. For specified values use "sicher" or "Vermutung".

Inspect after.markers for support, contradiction and unresolved claims. The spillovers list records new certainty following explicit uncertainty when the state set shrinks and the field projection remains ambiguous and unchanged. Partial narrowing and unchanged state sets have separate lists. An empty set requires review. The witnesses refer to supplied states. Input provenance, completeness and text interpretation require independent review. This tool cannot establish causal influence or intent.

The regression suite includes a genuine cross-field implication and enumerates every nonempty subset refinement of the eight synthetic binary states. The tests cover the finite design only.
