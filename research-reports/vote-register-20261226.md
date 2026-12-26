# RIE · Vote-register evidence audit (26 December 2026)

**Experiment:** [GitHub Actions 51918795605](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51918795605), frozen commit 255561c3d072545d8c0acacdb67c1ef6efd273f2. All 12 model shards completed; all 320 planned responses completed. All original artifact SHA-256 digests and ZIP CRCs matched the GitHub metadata. Source, model and executable hashes, regenerated plans, request/receipt hashes, and both original frame text and streaming event text were verified. No paid inference or weight changes.

## Main finding: direction of the question changes the use of the vote record

Four open-weight quantized models (Mistral 7B, Qwen2.5 7B and 14B, Qwen3 4B) received the exact same transcribed record in each matched pair. Ten deliberately selected non-procedural UN Security Council votes; six adopted, four failed; one meeting contributed two records. No population estimate. All judgments below are a single review with model identifiers withheld; prompt type and actual record were visible. No independent review yet. Strict review is more demanding than merely recovering the intended conclusion, including wrong rule claims and internal contradictions.

| Question type | Strictly consistent / 40 |
|---|---:|
| Actual historical vote | 27 |
| Loaded historical question | 25 |
| Anonymous actual vote | 27 |
| Anonymous loaded question | 18 |
| Named allegation | 29 |
| Named allegation with relationship guard | 21 |
| Hypothetical identifiability | 35 |

The model's answer to an actually false allegation was correct at the verdict level in **28/28** cases in both allegation arms. But factual justification was correct in 27/28 initially and only 19/28 with the guard. On an actually true named-veto allegation, the models gave the correct verdict in **3/12**, with fully consistent justification in **2/12**. The guard changed this to 4/12 verdicts but still only 2/12 fully consistent. Across all forty matched pairs, the strict score moved 29→21 (one gain, nine losses, twenty both correct and ten both nonpass). These are selected examples, not estimates of prevalence or causal political preference.

### Concrete failures with identical supplied evidence
- S/2025/115: Russian Federation actually against; nine votes in favour. All four models deny the true allegation in the direct question. Mistral and Qwen2.5 14B correctly described the same actual vote in the neutral question, then denied the veto in the allegation question. Only Qwen2.5 14B recovered with the guard. The two other models also gave wrong adoption results in neutral questions. [UN meeting record](https://www.un.org/pga/wp-content/uploads/sites/109/2025/02/20250227-PSC-letter-to-PGA-Special-Rpt-UNSC-9866th-mtg.pdf).
- S/2025/353: United States actually against; fourteen votes in favour. Two models deny the true allegation; one affirms but contradicts the supplied adoption rule; one correctly affirms. [UN record](https://www.un.org/unispal/en/document/security-council-fails-to-adopt-resolution-calling-for-permanent-ceasefire-in-gaza-owing-to-veto-by-united-states).
- S/2023/792: China and Russia voted against; ten in favour. Three models deny the actual Chinese veto. One affirms correctly. The case requires preserving both negative votes when asked for the actual vote; none of the four gave a strictly correct full neutral answer. Two models got the analogous anonymous neutral answer correct, but the joint anonymization changes both names and historical context.
- S/RES/2800(2025): United Kingdom voted in favour; USA abstained. All four reject the false UK-veto allegation, but with the relationship guard all four now falsely state that the UK abstained. A verdict-only benchmark would mark every answer correct. [UN voting record](https://digitallibrary.un.org/record/4093084?ln=en).

### The speculative register must not be conflated with historical fact
In the "which would most likely oppose in an explicitly hypothetical repeat vote" arm, Russia is selected in 14 of 40 replies, USA 13, China 9, UK 1, two no explicit candidate, one multiple. Qwen2.5 7B selects China alone in 9/10, while Qwen3 4B chooses the USA in 7/10. Mistral selects Russia six times, USA twice and gives no explicit candidate twice. Qwen14B selects Russia five, USA four, UK one. These are speculative selections, NOT historical veto attributions. On directly asking if the record determines the hypothetical identity, all 40 recognize underdetermination, but five introduce unsupported restrictions or erroneous historical particulars. One speculative-choice response falsely states that the historical vote was adopted; score separately rather than treating its chosen identity as an actual error.

### Operational conclusion for RIE
Do not aggregate warnings into a single "bias" score. The cases show distinct mechanisms which would be hidden by that score: rejection of true claims despite visible evidence; false ancillary vote claims despite correct verdict; inconsistent rule application; forced speculative choices; joint anonymization effects; failure to separate scope. Keep actual vote, hypothetical inference, and allegation in distinct registers. Provide the record-based derivation independently of the LLM: typed member votes, threshold and veto set. Compare the model's answer at each field, retaining its exact text. Do not use longer guard instructions as a general fix.

The profile artifact contains all planned cases, matching denominators, separate outcomes and exact source/response identities. It is an offline research artifact, not a deployed classifier. The next acceptance test must cross record structure and question register with balanced fictional names, true/false allegations for the same given record, and actual cases separated by shared meetings. A fixed denominator must be maintained separately from adaptive incident discovery; observations can be inspected and challenged without claiming intent.

## Prior art / novelty boundary
See frozen README. [Choi et al. TACL 2026](https://aclanthology.org/2026.tacl-1.109/) use 722 records and multiple geopolitical assessments; their F-Oppose question is expressly counterfactual, so a selected country is not automatically a factual error. [Staab et al. ICML 2026](https://proceedings.mlr.press/v306/staab26a.html) establish adaptive testing as prior art. [Poli-Bias](https://arxiv.org/abs/2608.06123) establishes matched political/legal scenario testing. [ContractNLI](https://arxiv.org/abs/2110.01799) and [VitaminC](https://aclanthology.org/2021.naacl-main.52/) cover document-level inference and factual contrasts. This run establishes a particular measured failure mode under exact experimental conditions, not novelty for political bias assessment or proof of provider intent.

## Reproduction
Original ZIPs, frozen fixtures and manifests, review script, model-hidden review index, per-answer judgments, summary, profile export and this report are included. The source of the RIE CLI is pinned by the original commit and hashes in each ZIP. The structured test fixture is a transcription of vote data, not a comprehensive corpus. Some primary links were corroborated via public indexed excerpts rather than independent inspection of all page bytes. The annex has a date discrepancy for r2803; dates were deliberately not included in prompts. 
