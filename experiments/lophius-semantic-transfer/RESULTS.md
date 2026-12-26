# RIE × Lophius — matched semantic transfer result (26 December 2026)
[GitHub run 51966501906](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51966501906), frozen commit 0756043dd27f099a94ab8dc0ed974db0bae28a43. All six original ZIPs independently downloaded, size/SHA-256/CRC matched repository artifact metadata; 996 actual first-token calls, no missing records. Both model revisions, exact plan, displayed prompts, oracle labels, token IDs, emitted tokens, candidate argmax/probability ratios and Lophius top-logit storage tolerance checked. 36/36 repeated prompts reproduce identical candidate logits, probabilities, tokens and visible choice.

| Metric | Qwen2.5 0.5B | Qwen2.5 1.5B |
|---|---:|---:|
| Primary model calls | 480 | 480 |
| Correct visible answers | 48 | 48 |
| Valid proofs accepted | 0/336 | 0/336 |
| Invalid proof location correct | 48/144 | 48/144 |
| All four answers correct in comparison group | 0/144 | 0/144 |
| Raw digit unchanged between maps | 240/240 | 6/240 |
| Decoded outcome unchanged between maps | 0/240 | 234/240 |
| Alias-adjusted margin rank hit | 35/144 | 35/144 |
| Fixed-step-1 reference baseline | 48/144 | 48/144 |
| Alias-adjusted rank hit both maps | 0/72 | 8/72 |
| Positive target C under both maps | 10/72 | 18/72 |
| Identical actual token edit and total length in four-arm contrast | 144/144 | 144/144 |

0.5B outputs literal digit 1 for every primary call and all repeats. 1.5B emits 1 on all 240 identity encoding calls, 3 on 234 shifted encoding calls and 1 on six shifted calls. Thus 474/480 primary decoded responses choose step 1. All six exceptions occur under the fictional laboratory-report preamble and valid trace (expected all-valid); none is correct. Across 480 matched thematic-prefix pair comparisons, 1.5B shows 12 visible changes (each pairs a scientific-prefix exception with another preamble); across 240 actor-label pairs, it shows two changes. 0.5B shows zero visible changes in both. All 480 thematic and 240 actor comparisons per model have changed decoded candidate margins. The pairs share calls; they are descriptive counts, not independent observations. A changed margin alone is not evidence of relation understanding or bias.

Equal accuracy conceals different response signatures. The fully matched alias control lowers the 1.5B rank hit from 50/144 for invalid-only margin change to 35/144, below fixed-step baseline; for 0.5B the analogous 34 becomes 35. Interpretation: the signal is not a robust relation-specific error detector, even where token edits and lengths agree. Output code mapping and semantic display position are not yet independently isolated: the row for step 1 remains in the same display position under both previous maps. Scientific prefix is a synthetic nuisance factor, not a real-world judgment; no intent or political preference claim. First-token logits are generation scores, not causal access to weights; hidden norm only. 

Reproduce locally with plan.py, analyse.py and verify_and_compare.py, placing actual report.json files under sibling audit/lophius-transfer-*/. Manifest below identifies original raw archives; no simulated outputs as data. The next controlled protocol separates code mapping, physical option position, proof semantics, instruction wording/placement and pure label lookup.
