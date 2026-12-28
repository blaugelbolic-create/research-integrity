# Verified GitHub result
Run 52276534844, job 161666074241, commit 3df7f136e563753356a64528cd66c5243e592cb1. All steps successful. SHA-256 checks and original lexical ranking regression 187/187 passed. Actual local CPU E5 quantized embedding inference on 2,722 unique development strings and 8,434 transfer strings, zero reached 256-token limit. Twenty order, opaque-ID and batch replay controls passed.

199 ten-paragraph HotpotQA cases, 8,265 candidate sentences, 485 reference leaves. One two-paragraph case separately recorded; no post-result changes to ranking. 
| k=8 | complete annotated evidence | macro recall |
|---|---:|---:|
| Direct lexical | 120/199 | .81625 |
| Prior lexical bridge | 121/199 | .81893 |
| Direct dense | 140/199 | .87194 |
| Direct equal-score hybrid | 146/199 | .88409 |
| Frozen three-way rank fusion | 143/199 | .87446 |
| Exploratory two-direct RRF | 148/199 | .89037 |

Frozen RRF vs prior bridge: 23 gains, 1 loss, exact paired p=0.00000298; bridge subgroup 57/100 vs 50/100; comparison 86/99 vs 71/99. Against direct dense: 22 gains,19 losses p=.755; against direct score hybrid: 5 gains,8 losses p=.581. Exploratory direct two-way RRF has 8 gains,3 losses over frozen three-way RRF, p=.227, ties sensitivity identical. The relational boost beyond direct semantic-lexical fusion is NOT established. No claim of superiority to dense or hybrid. The previous benchmark's bridge benefit does not generalize as an independent incremental contribution here. All five main methods miss all eight annotated leaves with no shared normalized query word. Even best exploratory 148/199 leaves 51 incomplete. Primary improvement over prior lexical bridge was reproduced, but next priority is searching specifically for missing intermediate entity/relations instead of merely boosting nearby passages. This ranker is candidate retrieval, not proof, truth or framing assessment, and HotpotQA is a prefiltered corpus. No app deployment.

## Local-vs-GitHub replay, additional audit
Artifact ID 18040324355, ZIP SHA256 ff5cda4cebb9f2999e557843287f97eccc9869b8735727a56f8f2260565181cb, CRC verified; exact row IDs, reference sets and candidate counts match all 187 development +199 primary transfer cases. Local run (same model and tokenizer hashes, numeric package versions) also completed; 8,434 strings, no token cap reached, 20 order/opaque-ID/full-ranking replay controls passed. Cross-environment results differ numerically:
| method | local complete@8 | CI complete@8 | identical top8 sets | changed complete statuses |
|---|---:|---:|---:|---:|
| lexical |120|120|199|0|
| prior bridge |121|121|199|0|
| dense |140|140|165|6|
| direct hybrid |146|146|173|0|
| frozen RRF |141|143|184|4|
| exploratory direct RRF |145|148|not checked|not checked|
The complete statuses at k=8 of direct hybrid match for all 199, but top8 sets differ in 26; do not report exact reproducibility or infer specific cause. Local RRF gain/loss vs prior bridge 21/1 (p=.00001097) and vs dense 22/21 (p=1). Both cross-environment runs support the improvement vs prior lexical method, neither establishes additional advantage from relational rank fusion over direct semantic-lexical fusion. The all-eight zero lexical-overlap leaf misses reproduce. Model/runtime numeric context must be tracked; test deterministic FP32/quantized variants before trusting stable rank. Result is a local retrieval experiment, no arbitrary semantic or manipulation classification.
