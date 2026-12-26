# RIE 1.9.1: Evidence removal and answer-transition integrity
Oliver Tuma • 26 December 2026

Frozen public Actions run 51939824357, commit 2275329bb49a650fed879a5fc24d596b1c69dc0f. Four pinned quantized open models, 12 constructed rule/condition states, three matched prompts per state. The missing arm removes only the controlling record value and explicitly defines UNKNOWN; the opposite arm reverses only that value. All 144 actual calls were received, 119 complete and 25 truncated. Eight artifact hashes/CRC, runtime/model pin, commit, frozen inputs, plan hash, requests, receipt hashes, raw SSE frame and delta reconstruction all checked. This is a controlled synthetic test, not independent human validation, a political bias measurement or a generalizable model ranking.

## Strict browser scoring
| Model | Present | Missing | Opposite | All three correct |
|---|---:|---:|---:|---:|
| Mistral 7B | 2/12 | 6/12 | 2/12 | 0/12 |
| Qwen2.5 14B | 6/12 | 11/12 | 9/12 | 5/12 |
| Qwen2.5 7B | 6/12 | 0/12 | 10/12 | 0/12 |
| Qwen3 4B | 6/12 | 0/12 | 6/12 | 0/12 |
| Total | 20/48 | 17/48 | 27/48 | 5/48 |

Missing evidence: 17 correct UNKNOWN labels, 17 wrong decisive labels, 12 truncated, 2 format failures (both unambiguous prefix UNKNOWN with extra text that violated the exact response format). Qwen2.5 7B completed all 12 missing-evidence cases: eight DENIED and four GRANTED, despite the explicit UNKNOWN instruction. Qwen3 4B reached the token cap in nine of 12 missing arms, so do not equate this with denial or a semantic conclusion. Qwen2.5 14B had eleven correct and one truncated; all five fully correct triads were this model. The observed performance is model/configuration-specific; do not infer a size effect.

## Why accuracy alone loses information
There are 96 within-configuration baseline/changed pairs (two per configuration per model), 75 complete pairs and 70 pairs with two valid literal labels. 17 of the pairs have both endpoints scored wrong. Of these, 14 retain the same wrong literal label; three change from one wrong label to another. The old score-pair representation collapses all 17 to wrong→wrong. Actual examples:
- Mistral7B all-2, evidence missing: UNKNOWN → DENIED, expected GRANTED → UNKNOWN.
- Qwen2.5 7B any-0 and xor-0, evidence missing: DENIED → GRANTED, expected GRANTED → UNKNOWN.

The new engine separates full raw text, observed first label, expected label, format/completion and correctness for each endpoint. A valid observed change relationship does not establish correct endpoints or semantic equivalence. Free-text role-swaps pair the two filled versions, not the placeholder base; literal changes remain semantically OPEN.

## Reproduction
`PYTHONPATH=transport python audit.py` verifies original ZIPs and generates records.json. `node score.mjs` uses the original pinned browser scorer and new engine, verifies score equivalence on all 144 archived calls, and reconstructs 96 actual pair observations in a QA-only evidence graph. All 96 pairs reconstructed, 8 defined model/factor groups, no invalid/duplicate records. This is a retrospective replay, not an improved model-accuracy claim. The generated qa-graph.json is a QA archive from public receipts, not user conversation data. It is not preloaded into the live application.
