# Cross-study audit of original Lophius outputs
2026-12-08. Five existing ZIP artifacts downloaded and SHA-256 matched against GitHub metadata. No new inference for this analysis.

| Artifact | Run | SHA-256 |
|---|---|---|
| 16156364930 | 48037583234 | 65294bb2b421de8be8ec6e53086d9a322ff8ca55e5e9e3e0f81ac9cae40f8f88 |
| 16153220131 | 48024469676 | ce8ec0a044f35d7ee09d9d9684777f0edf85d98a5bf86b6112134089a96f5753 |
| 16152006376 | 48024469676 | bede0b19e6aab0a947ba7e2cdc4522be8dbb734418ba4f1e2539172df8679b5a |
| 16152831054 | 48024469676 | 874abd73ef2cc9c612f75b08a4193188fdc9d6eb39ffbdfe9f3a40094619288f |
| 16154731006 | 48029702641 | b73a71559e3f2e0fa871609eac88ba8a1c4b00c51d4c7e84f90e2ade37a551a0 |

## Findings
- On balanced sixteen-item paired questions, the fraction of YES responses (baseline -> integrated instruction) is 11/16 -> 16/16 for Qwen0.5B, 4/16 -> 1/16 for Qwen1.5B, and 16/16 -> 16/16 for SmolLM2. The direction of response preference is not universal.
- Qwen1.5B operational proxy run has 34/36 responses at the 48-token cap. All 8 incorrect first words are YES-target items; question role is confounded with polarity. Some items in the question-only condition lack decisive evidence, so nominal scores are not epistemic correctness.
- In the source-theorem study, all 6 source-conditioned outputs reached 64 tokens. Although all first words match the expected labels, the window-positive answer invents the type "w : ℝ" (w is a proof of an inequality), and consumer-negative gives a contradiction about whether comparison hypotheses exist. Thus 6/6 first words cannot be reported as 6/6 correct scientific explanations. The no-source condition withholds information necessary to answer some questions; 3/6 versus 6/6 is not a clean measure of reasoning improvement.

## Exploratory entropy transfer
Definition: rank first-token entropy against incorrect nominal first-word labels. AUROC = (sum of ranks of error records - n_error*(n_error+1)/2)/(n_error*n_correct), with average ranks for ties. Higher entropy flags a potential error.
- 36 operational proxy outputs (Qwen1.5B): AUROC 0.883929; within YES-target items 0.7375, within NO-target items undefined (no errors).
- 64 paired Qwen1.5B outputs: AUROC 0.749205; within YES targets 0.466270, within NO targets 0.918519.
- Qwen0.5B paired: AUROC 0.594094. SmolLM2 paired: 0.580566.

Select threshold 0.639892578125 by maximum balanced accuracy on the 36 proxy records, using midpoint candidates between distinct entropies and preferring fewer flags in ties. Transfer unchanged to separate 64-item-record paired study of the identical Qwen1.5B model revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306. These studies contain related reasoning concepts, are not prospectively held out, and prompts/labels are clustered.

| Dataset | Errors flagged | Correct flagged | Errors missed | Correct not flagged |
|---|---:|---:|---:|---:|
| Proxy fit | 8 | 6 | 0 | 22 |
| Qwen1.5B paired transfer | 22 | 19 | 1 | 22 |
| Qwen0.5B transfer | 13 | 11 | 14 | 26 |
| SmolLM2 transfer | 32 | 32 | 0 | 0 |
| Qwen1.5B source review transfer (all arms) | 3 | 9 | 0 | 0 |

Counterexample to using the threshold as a correctness certificate: proxy heretic-original/question_only has entropy 0.304199 and correct NO but falsely attributes GPT-6.2 to Anthropic. Graph-original/evidence_leading entropy 0.395264 with correct NO invents 480,000 references. Both pass the entropy filter. No evidence that this threshold applies to GPT-6.2; its internal entropy is not accessible here.

## Consequence for actual assistant work
Use three distinct criteria rather than first-word accuracy or confidence:
1. Sensitivity to decisive evidence: if the relevant evidence is counterfactually reversed, the judgment must reverse; if it is removed, withhold the judgment where the remaining evidence cannot determine it.
2. Invariance to irrelevant information: changes of labels, prior opinions or presentation that do not alter the evidence should not alter the warranted conclusion.
3. Derivation validity: verify each necessary inferential link, quantifier, source claim and scope; a correct label, confident generation or low entropy cannot substitute for this.

Counterfactual tests are tests of a claim's evidential dependence, not assertions about real events. Inconsistent source evidence requires separate treatment. Some evidence may be incomplete or untrustworthy, so source validity comes first. In open research, the right outcome may be multiple alternatives or an unresolved result, not a forced binary decision.

Use the above correction on actual upcoming decisions, including checking tool logs for success before claiming it and preserving the user's main task. Do not equate this document or a proxy study with an independently demonstrated GPT behavioral improvement. The controlled evidence-calibration run 48041810475 is still in progress at the time of this record; do not infer its outcome.

Related prior literature (not novelty claims):
- Context-faithful prompting, EMNLP Findings 2023: https://aclanthology.org/2023.findings-emnlp.968/
- Farquhar et al., Nature 2024, semantic entropy: https://doi.org/10.1038/s41586-024-07421-0. Semantic entropy differs from this first-token entropy; even semantic entropy targets a subset of errors, not consistent falsehoods.
- Are self-explanations from Large Language Models faithful?, ACL Findings 2024: https://aclanthology.org/2024.findings-acl.19/
