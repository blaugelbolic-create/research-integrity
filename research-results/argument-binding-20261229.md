# RIE — externally annotated natural argument binding: results
2026-12-29. Frozen run 52494281802, head d351d9347002a55d05623bca6f292527e43fbda2. Both standard CPU jobs succeeded. Dataset, tokenizer and model hashes were verified by CI; both original returned ZIPs were independently validated against GitHub's SHA256, CRC, and all 92 row hashes/gold labels/metrics reconstructed from pinned dataset by audit.py. 348 actual inferences per variant, four overlength calls skipped per variant (one full-source family); total 696 actual. 35 case families, 132 oracle evidence claims, correlated across variants and packets. No independent new human labeling, although the original positives are externally annotated and the chosen source passages were checked before the run. Not a general causal bias/manipulation test.

## Main results
At p(entailment)>=.90, support recognition only (non-support includes unknown and explicit contradiction):
| Packet | FP32 positive hits | FP32 false support | FP32 correct classifications | q8 positive hits | q8 false support | q8 correct |
|---|---:|---:|---:|---:|---:|---:|
| Gold evidence union | 62/70 | 2/62 | 122/132 | 1/70 | 0/62 | 63/132 |
| Full article | 54/68 | 1/60 | 113/128 | 2/68 | 0/60 | 62/128 |
| Only A | 10/11 | 0/33 | 43/44 | 2/11 | 0/33 | 35/44 |
| Only B | 10/11 | 1/33 | 42/44 | 0/11 | 0/33 | 33/44 |
Total FP32 136/160 positives, 4/188 false support, 320/348 correct. q8 5/160 positives, 0/188 false support, 193/348 correct. A constant non-confirmation baseline would score 188/348, and q8 scarcely exceeds it at this threshold. These counts are descriptive, not independent samples. Family-complete gold union FP32 27/35, q8 0/35.

## Does a comparative role guard improve?
The pre-registered typed role margin (only distinct birth/death roles) removes one false support and one true support in FP32, total 320/348 unchanged, neither a general breakthrough nor a production release. Naively applying a role competition to all cases suppresses four of five independently confirmed dual-role positives in gold union: FP32 5/8 -> 1/8, zero of four dual families completely correct; typed gate retains 5/8. This falsifies using generic competition as a reliable truth filter. In the case 300 (multiple composers), FP32 was 99.17% entailment on swapped death year and 99.83% on the true birth year. The competitor guard blocks the unsupported death-year confirmation, but separately loses a true support. No actual mechanistic causal attribution.

## Relation ranking vs proof
If one assumes the two distinct candidate values each have one of the specified roles, a forced matching by summing entailment scores gives oracle 31/31 correct orientations for FP32 and q8, full article 30/30 and 26/30. This is a relative ranking task, not independent semantic confirmation. Natural date ordering already fixes the date orientations in the 13 date families without needing relevant source text. Post-run diagnostic using the same measurements, not new model calls: the forced assignment also gets the correct orientation in **22/22** FP32 and **20/22** q8 removal inputs (only one of two positive propositions is supported by the selected supplied passage). Thus good matching accuracy is no evidence that both statements were actually warranted. Refuse to infer a missing warrant solely from the pairing. In these removal cases independent FP32 and q8 did not confirm the removed positive claim at .90, although one FP32 unrelated swapped film role remained falsely supported.

## Dataset quality
The independently checked pre-inference excluded candidate 482 assigns the year 1957 to a birth-date relation, though the provided source evidence paragraph has birth year 1926; the 1957 mention is elsewhere. The same document also carries a correct birth-date annotation. This is one concrete inconsistency in the revised benchmark, not a population-wide error estimate. No new gold negative derived merely from an absent label without source review. Films are nonexclusive and swapping is classified as non-supported, not as necessarily false in the world.

## Relationship coverage and next action
Current real-data progress: source spans, temporal/role scope, predicate/argument association and relative alternatives are tested diagnostically. Evidence retrieval and reference-based symbolic logic have separate earlier validated benchmark components; extraction and cross-domain natural inference still not generally validated. Framing/psychology, reader effects, robust longitudinal model comparisons, and automatic source independence remain diagnostic or untested; no inference of intent. Next substantial step: test a source-blind-to-claim role reconstruction with quoted anchors and explicit scoped typed facts, then compare against relative matching AND evidence-removal controls on new independent natural pairs. Do not optimize threshold on this test. Preserve dual-role controls; no forced assignments outside an independently warranted closed finite domain. Previous verified-relations regression reran successfully: 1024 configurations, 1952 minimal witnesses, 2862 cuts. No main/site change.

Original artifacts:
- q8 18132754569, SHA256 51b5578d78f81fd7bbaebd2517d2b66ae148471f6a15b8f2b4aa6bc71b4b891a
- fp32 18132398762, SHA256 f318852694b9c25eb4ef3d587070de8e667a8a7399b7ce612422f004d9a9712d
