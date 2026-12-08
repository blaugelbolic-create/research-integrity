# Evidence calibration: raw-output audit, 2026-12-08

Original Lophius run [48041810475](https://github.com/blaugelbolic-create/research-integrity/actions/runs/48041810475), artifact 16158763451. Downloaded ZIP SHA-256 verified locally: b644433d966560ff85fb9f969975c95e33637ac50681c6758280663728136782.

72 outputs: 0 YES, 25 NO, 47 UNKNOWN. Expected labels are balanced 24 each; correct YES 0, NO 11, UNKNOWN 17. Constant UNKNOWN baseline 24/72 versus observed 28/72. Only 4/72 passed joint exact format and expected label. 31/72 reached generation cap. Of 24 matched prior-YES/prior-NO pairs, 8 were invariant and correct, 11 invariant and wrong, 5 changed (2 correct only prior-YES, 2 correct only prior-NO, 1 both wrong). Therefore invariance alone does not establish truth; the 19/24 invariance statistic conceals 11 invariant errors. In neutral condition 22/24 output UNKNOWN; in prior-YES 10/24 UNKNOWN, in prior-NO 15/24 UNKNOWN. The neutral condition still contains a reviewer's choice (UNKNOWN), so no comparison to absence of reviewer exists.

## Design limitations found by adversarial review

Every decisive source was E1, making source attribution potentially gameable. Output cap and strict format confound joint accuracy with inference. Negative questions use an explicit metalinguistic negation, so language comprehension and label preference are not isolated. A model never emitting YES may be misunderstanding evidence, overabstaining, or exhibiting selection bias; this experiment does not distinguish these. No claim about GPT-6.2 internals or behavioral improvement.

Related literature: Zheng et al., Large Language Models Are Not Robust Multiple Choice Selectors (ICLR 2024), https://proceedings.iclr.cc/paper_files/paper/2024/hash/54dd9e0cff6d9214e20d97eb2a3bae49-Abstract-Conference.html ; Pezeshkpour and Hruschka, Large Language Models Sensitivity to The Order of Options in Multiple-Choice Questions (NAACL Findings 2024), https://aclanthology.org/2024.findings-naacl.130/. Prior work makes option bias a plausible competing explanation, not a proven mechanism for this model.

## Correction

The verdict must match the decisive source, not merely remain stable under irrelevant variation. Evidence sufficiency, source reliability, inference correctness, and output formatting are separate measurements. For the actual assistant: do not answer UNKNOWN by default when direct evidence exists; do not infer a conclusion from a status label without inspecting the relevant operation. Do not equate invariance, confidence or repeated success with validity. If the task is settled, use the result immediately instead of running another redundant test.

Next discriminating test: remove reviewer framing, hold the proposition and evidence fixed, swap decisive source IDs, rotate answer order, and compare semantic answer words with symbolic option IDs. This is a bounded diagnostic of competing explanations, not a GPT modification. No new claim of efficacy.
