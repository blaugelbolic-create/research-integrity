# RIE predicate-warrant pilot — results (29 Dec 2026)
Run https://github.com/blaugelbolic-create/research-integrity/actions/runs/52518754970, frozen commit c15a4d7e52f8668291fd3ff1436a2b6f68d89c1f. Both standard CPU jobs passed. 312 actual NLI measurements for each model, total 624; 252 natural revision inputs and 60 constructed scope controls per variant. Both original archive digests and CRC verified. Locally reconstructed all 312 source/claim hashes, dependency-frame hashes (zero mismatches), gates and recorded metrics. 12 preflight controls and earlier graph regression (1024 configurations,1952 witnesses,2862 minimal withdrawals) passed. No main/site changes.

## Natural evidence changes
At fixed entailment >=.90, confirmations relative to the supplied evidence; nonconfirmation is not falsity.
| Model / candidate gate | True support | False support | Both versions correctly handled | Correct decisions |
|---|---:|---:|---:|---:|
| FP32 direct | 91/126 | 20/126 | 71/126 | 197/252 |
| FP32 same root predicate | 52/126 | 7/126 | 46/126 | 171/252 |
| FP32 role binding | 5/126 | 0/126 | 5/126 | 131/252 |
| FP32 full scope | 4/126 | 0/126 | 4/126 | 130/252 |
| q8 direct | 10/126 | 0/126 | 10/126 | 136/252 |

The strict lexical/role/scope gate fails the primary transfer criterion: too much correct support lost, even when false support decreases. Its structural-only variant misses 122/126 true and falsely supports 2/126 negative references. Additional selective scope veto (computed after freezing, before reading probabilities) removes one correct natural FP32 confirmation and no false; no improvement. Do not deploy as automatic verifier.

FP32 places higher entailment on the human-supporting version in 115/126 natural families, yet **both versions are highly confirmed** in 20/126 at threshold .90, and neither in 35. q8 relative ranking 103/126 despite only 10 complete correct. Higher relative score is not independent warrant. Reviewed action/relationship subset 22: FP32 15 positives +3 false, only12/22 both correctly handled, yet relative ranking 20/22. All three false supports are missing the root claim predicate in the other evidence while it was present in supporting evidence; the name or related activity remains.

Illustrative three independent source-relative errors (source text not redistributed): born versus raised, 99.70% versus 99.22%; film distribution versus production for the company, 99.87% versus 94.93%; sporting-event cancellation possibility was removed while postponement possibility remained, support score actually increased from 99.80% to 99.81%. External reference labels on all three alternatives are NOT ENOUGH INFO, not claims about literal world truth. Other negative labels include refutations. 

## Controlled operator contrast
20 fixed readable natural claims in explicitly synthetic embedded-clause control; confirmed / not confirmed / alleged. Source-level predicate changes preserve the whole embedded proposition. FP32 confirms 18/20 established, 0/20 not-confirmed, 0/20 alleged: simple controls already resolved by FP32; scoped gate keeps only 13 established, no gain. q8 at .90 confirms none. Structural-only scope gate recognizes 15/20 established, none of 40 unestablished. Earlier synthetic structural tests do NOT validate natural language generalization. Main limitation now clear: predicate paraphrases, argument granularity, scope and actual noun phrase binding; exact literal grammar is too restrictive.

## Non-decisive two-source revision marker (secondary prototype)
Instead of forcing an interpretation, revision_profile.py creates a REVIEW marker if identical claim receives >=.90 entailment from both different source versions. It supplies exact changed character offsets and optional change in claim-root predicate lemma and actual located trigger spans. It makes no claim which source is correct. On these contrastive input pairs it identifies 20/126 dual confirmations; 4 have root predicate lexical change (3 are the reviewed action cases where predicate disappeared). This is a retrospective profile on a dataset explicitly selected for factual edits, not unbiased precision. Reversing all 126 source pairs preserves the marker and identified predicate changes, 252 exact/whitespace control replays correctly give no marker; a semantically equivalent purchase/buy paraphrase is explicitly tested with synthetic fixed model scores and correctly remains REVIEW, never a falsehood verdict. No new NLI calls, no deployed feature. Future use needs natural same-fact revision controls, independent semantic predicate paraphrase match and source lineage/time. 
The right next step is not a stricter generic gate but selective explicit role/scope incompatibility and predicate equivalence backed by an independent labeled reference. Human-confirmed propositions and source-origin proof core remain separate. Use actual natural paraphrases and independent negative controls, not more artificial ranking assignments.

## Original ZIP digests
- q8 artifact 18144465074 35b55df576c7ff2d631154bb0b8c1aa2398c8e2c7649edebf767762caddef802
- fp32 artifact 18142513432 e9fae0ecf562c9833a2578c916007106179dc5dcb74b2acebdc66de076444147
Reproduce: frozen plan and original data URL in README; unzip q8.zip and fp32.zip into separate directories; python audit.py fp32/result.json q8/result.json (spaCy 3.8.7 en_core_web_sm 3.8.0) and python profile_audit.py. No original article text in report or receipts. 
