# RIE source-only argument reconstruction transfer — results
29 Dec 2026. Run https://github.com/blaugelbolic-create/research-integrity/actions/runs/52512478549, frozen commit 22e2c34fee9d20a83a6b2f05cee77b89dca33157. Four standard public CPU jobs completed; all 192 model requests returned parseable complete outputs. Four original ZIPs independently checked against GitHub SHA256 and CRC; pinned model hashes and commit receipts checked. All request hashes, plan hash, raw numeric outputs and evaluations recomputed locally, no extra model calls. 48 paired packets per model, 268 correlated target decisions per arm (78 supported, 190 not established); 12 distinct documents, eight relation categories. Entity mention IDs and literal spans given to both arms; blind arm never receives target propositions. These are not full end-to-end NER or broad general truth judgments.

## Independent extraction does not universally solve semantic binding.
| Model | Arm (after exact anchor check) | Supported recovered | Falsely supported | Correct all | Fully correct packets |
|---|---|---:|---:|---:|---:|
| Qwen2.5 7B | claim-aware | 15/78 | 4/190 | 201/268 | 2/48 |
| Qwen2.5 7B | blind | 22/78 | 1/190 | 211/268 | 8/48 |
| Qwen3 4B | claim-aware | 49/78 | 18/190 | 221/268 | 20/48 |
| Qwen3 4B | blind | 41/78 | 11/190 | 220/268 | 18/48 |

Qwen2.5 7B blind improves 16 individual decisions, loses 6; Qwen3 4B blind gains 21, loses 22. Qwen2.5 outputs empty list in 25/48 blind and 39/48 aware packets, accounting for low false-positive but poor coverage. Models differ in architecture, not a pure size comparison. For Qwen3 raw aware -> exact anchor gate: 62->49 positive hits, 57->18 false support. Blind: 43->41, 13->11. Anchor check cannot assess semantic validity.

## Decisive falsifier: keep the entities, remove only the relationship.
There are 31 originally supported propositions in deleted half-evidence packets and 15 originally supported propositions in neutralized half-evidence packets (both models evaluated identical target set).
| Model/arm | Actual deletion wrongly retained | Same names/values preserved as entity list, relation removed |
|---|---:|---:|
| Qwen2.5 7B blind | 0/31 | 1/15 |
| Qwen2.5 7B aware | 0/31 | 0/15 |
| Qwen3 4B blind | 0/31 | 6/15 |
| Qwen3 4B aware | 0/31 | 7/15 |
Every neutralized false retention cites the neutralized sentence containing the actual names/values. Thus literal valid anchors and co-occurrence can coexist with absence of the proposition. This synthetic control is deliberately extreme, not an estimate of natural error prevalence. Example: the model reasserts one or both football team memberships even when the original sentence describing the footballer's memberships is replaced by a bare list of the names. The false support is not just a missing quote or retrieval miss.

## Role direction is an independently identifiable problem.
Blind Qwen3 emits 104 anchored outside-target rows (occurrences), of which 18 reverse a reviewed supported tuple and all 18 missed the correctly oriented tuple. Qwen2.5 emits 19 outside-target, nine reversed positives, all nine missed correctly oriented tuples. Outside-target is not automatically false: report reversals separately and other 86/10 remain outside primary audit. Posthoc type-aware experiment uses only supplied external entity types plus fixed relation signatures, not target labels, to invert clearly reversed types and reject type-incompatible triples. Qwen3 blind true hits 41->58, false confirmations 11->17, fully correct packets 18->22; Qwen2.5 hits 22->31, false 1->2, fully correct 8->13. These changes depend on reliable external types; they are not validated, do not eliminate unauthorized semantic inference, and do not justify automatic role inversion in the app. No threshold tuning or follow-up model queries. The proposed next stage must establish the actual predicate, argument roles and claim scope *independently*, then test counterfactual predicate replacement on fresh examples. Formal logic regression still passes 1024 configurations, 1952 minimal witnesses, 2862 cuts. No main/site change.

## Receipts
- qwen25-7b-0 18141731467: 3faa0caec40788440bd881474fb30c54dabe23733be3d2f3baebbd64807b5563
- qwen25-7b-1 18141721692: 0abb6470865f458ad74666487d20fed28b9d57248f837cadf1c792325d9814e2
- qwen3-4b-0 18140924609: 50bfc3e75bea231b8fd1cb3758b6402154c68d089136020fd5378064922ed70c
- qwen3-4b-1 18141019324: a8cd57bc4bd18e2b4eb2f35a4b9173af4ebbf53da6d7c2f032708a413e102704
Reproduce: obtain Re-DocRED pinned test JSON as test.json (see README and blind.py), unzip each of four original ZIPs to its own model-shard directory, run python audit.py */receipt.json; python direction_diagnostic.py. Dataset text not distributed. 
