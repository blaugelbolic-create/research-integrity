# Counterfactual network integrity — 2026-12-08

## Completed Lophius selection study

Run [48044774087](https://github.com/blaugelbolic-create/research-integrity/actions/runs/48044774087), original Lophius, Qwen2.5-1.5B-Instruct, artifact 16160621894, SHA-256 verified against downloaded ZIP: a86bc29137a4ca3d40c7c256b9126fded7211faf4bedb4d5211135187647bb1b.

Words: 16/36 semantic correct; 3/36 joint correct. Symbols: 17/36 semantic correct; 1/36 joint correct. All labels parseable; citations often absent. Word mode selected first option 28/36, last option 8/36, middle 0/36. Under rotation 1 all 12 answers were REFUTED, under rotation 2 all 12 UNKNOWN, independent of evidence. Under rotation 0 all four supported cases were SUPPORTED and remaining eight UNKNOWN. These are retrospective descriptive patterns, not causal identification or out-of-sample predictive performance. Word-mode source swap preserved semantic decisions in 18/18 pairs, but only 8/18 pairs had both semantics correct. Symbol mode: 17/18 invariant; 8/18 both semantic correct. Source correctness: word E1 4/18, E2 1/18; symbol E1 3/18, E2 0/18. The example contains E1, so anchoring is a competing explanation.

## New network and exact controls

[Model experiment 48046878713](https://github.com/blaugelbolic-create/research-integrity/actions/runs/48046878713). Original Lophius 1.0.0, two pinned Qwen versions, 72 outputs per model, raw rules vs valid auxiliary trace vs counterfeit auxiliary trace. Oracle job passed; no model result claimed before completion.

Rules: AB=>P, CD=>P, PH=>T, HJ=>Q, N=>not P, M=>not Q. Signed positive and negative support are independent. No contraposition, explosion or closed-world inference. Exhaustive fixed-point versus closed-form comparison: 256 worlds and 1,024 one-fact interventions passed. 20 distinct status vectors. Counts of changed target statuses among 128 insertions of each individual fact:
- A/B/C/D each: P 48, T 24, Q 0; 80 unchanged overall.
- H: P 0, T 56, Q 64; 36 unchanged.
- J: P 0, T 0, Q 64; 64 unchanged.
- N: P 128, T 0, Q 0.
- M: P 0, T 0, Q 128.

Additional independently executed exhaustive check: inclusion-minimal positive support sets and deletion sets for all five signed literals. 1,280 world/literal checks, 488 supported instances, 824 inclusion-minimal deletion sets checked against hitting-set duality. All passed. Minimal supports globally: P {AB,CD}; T {ABH,CDH}; Q {HJ}; not P {N}; not Q {M}. In the positive baseline ABCDHJ, inclusion-minimal deletions for P: AC, BC, AD, BD; for T: AC, BC, AD, BD, H; for Q: H, J. "Minimal" here means inclusion-minimal, not necessarily minimum cardinality. Enumerations can be reproduced by checking every subset of each world and retaining minimal subsets. These are properties of the specified synthetic network, not newly proved mathematics about the user's research.

## Direct operating correction

Distinguish source-level changes, logical changes and presentation-only changes. Test alternate proof paths before discarding an established conclusion. Preserve unaffected results. Track support for both a proposition and its negation without treating their coexistence as permission to infer unrelated claims. A helper's summary is not an authoritative source; independently test its critical links. When a change appears to affect a conclusion, check the exact minimal conditions and the unchanged branches. Never treat agreement across reordered inputs as sufficient for correctness.

Prior art: logic-grounded metamorphic tests (https://arxiv.org/abs/2605.23965), controllable logical graphs (https://proceedings.iclr.cc/paper_files/paper/2026/hash/01db36a646c07c64dd39a92b4eceb417-Abstract-Conference.html), four-valued trace-based evaluation (https://doi.org/10.3390/ai7080321). The combination here is tailored to the observed assistant errors; novelty and GPT efficacy remain unestablished. No GPT weights or activations accessible.
