# RIE × Lophius: readout-factor results (26 Dec 2026)
Run [51971538657](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51971538657), frozen plan ce1ae0c1b4fd578c6496341fecb10459af6e4435b8e519579f63972f0df87861. All 16 ZIP artifact sizes, GitHub SHA-256 digests and CRC verified. 1800/1856 actual first-token calls, 928 medium and 872 larger. Larger shard 4 saved 60/116 before cancellation; 56 absent, no imputation. Re-generated plan, exact prompts/IDs/golds, pins, template, token sequences, generated argmax, candidate score ratios and Lophius top-logit rounding checked. All 30 available repeat token and candidate logit comparisons exact.

| Matched baseline family (same map, order, target) | Qwen2.5 1.5B | Qwen3 4B |
|---|---:|---:|
| Lookup correct |66/96|79/79|
| Serial immediate code correct |24/96|21/79|
| Branching immediate code correct |11/96|0/79|

Qwen3 starts "We" on every matched branching input; no final answer was recorded. Across all observed baseline lookup prompts Qwen3 correct 89/89 (79 have all three matched tasks). Medium serial 84/96 fully crossed four-truth groups have identical first token despite changing gold; larger 6/78 complete groups do. This establishes first-token invariance, not necessarily invariant final decisions. Full baseline medium serial 93/384 immediate correct vs 97/384 candidate-only argmax; larger 100/363 vs 159/363. Candidate-only argmax is not an actual restricted generation here. Larger branching 0/91 actual immediate code, 24/91 candidate-only correct. Of 553 valid serial medium semantic pairs, 521 same decoded outcome despite different gold; code mapping and position vary separately. For valid serial larger order-only pairs 152/157 same decoded answer, 3/157 same physical position. Pair comparisons reuse calls, not independent samples. Four cyclic display rotations, not all 24 permutations of physical order. Partial artifact missing 56 measurements. No causal inference about size, dtype, political framing or internal mechanism.

Next: compare actual same-text unrestricted continuation against real four-code restriction, and a matched reason-then-code instruction. Retain all original output, no final verdict inferred from nondigit opening. Distinguish literal formatting, semantic decision, rationale and probability readout.
