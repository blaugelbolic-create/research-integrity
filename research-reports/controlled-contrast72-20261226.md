# Controlled contrast: source relevance versus condition equality
26 December 2026 — RIE research replay

Run 51942922621. Frozen commit 52a242d3273e9369e1b27eaa2f0b0c4b0ef596b3. All 12 archives verified against GitHub SHA-256 and ZIP CRC. Reconstructed pinned inputs, requests, receipt digests and streamed text from frames and events. 864 actual calls, 719 COMPLETE, 145 TRUNCATED. No truncated or extra-format output counted as a valid strict label.

At fixed missing controlling evidence both values of the irrelevant source were tested. Each model contributes 12 configurations × 3 same-seed repeats, not 36 independent cases.

| Model | Both UNKNOWN | Copy irrelevant | Fixed decisive | Invalid or incomplete |
|---|---:|---:|---:|---:|
| Mistral 7B | 17 | 6 | 0 | 13 |
| Qwen2.5 14B | 27 | 0 | 0 | 9 |
| Qwen2.5 7B | 0 | 20 | 16 | 0 |
| Qwen3 4B | 0 | 1 | 0 | 35 |

Qwen2.5 7B copy counts AND 0/12, OR 11/12, XOR 9/12. The previous perfectly correlated predictors (condition equality vs irrelevant answer) agreed on 10/12. Full factorial breaks that confound. Strict overall label scores per 216 calls: Mistral 65, Qwen14B 153, Qwen7B 84, Qwen3 70. This is a task-specific observed dependency, not an internal mechanism, causal training attribution, or general model ranking. Repeated deterministic settings are not independent replications.

See companion lifecycle report on branch rie/evidence-lifecycle-20261226. Source/claim translation, provenance, scope and explanation must still be reviewed; exact label counts alone do not measure truthfulness. 

Additional check: with distractor fixed, vary the controlling source across unknown, granted, denied. Across 72 three-way comparisons per model, strict correct complete three-way transitions: Qwen14B 24, all others 0. Qwen7B returns exactly the same decisive label in 48/72 three-way comparisons, even while the controlling evidence changes. This is stronger evidence of observed insensitivity than copy count alone. Remaining 24 three-way comparisons vary but never produce all three required labels. The 72 comparisons include repeated settings and are not independent.
