# RIE research roadmap — open questions

The public core is a working structured evidence toolkit. This roadmap is an invitation for independent research, not a claim that the features below already exist, that any model is neutral, or that RIE is an automatic truth detector. A local MCP interface exists; a hosted integration is a separate engineering task.

| Track | Research question | Required control |
|---|---|---|
| Semantic relations | Can opposing assertions and actual changes in actor, intent, scope, certainty, or responsibility be identified from complete free-text outputs? | Blinded independent annotations, contradictory sources, plausible alternative readings, exact spans, abstentions, false-positive rates |
| Adaptive tests | Can the next counterprobe discriminate competing explanations more efficiently than a fixed test list? | Identical cost budget, held-out hypotheses, mixed causes, stopping failures, compare outcome and mechanism |
| Psychological framing | When does wording change judgments, context selection or emotional tone under matched facts? | Randomized role swaps, anonymous controls, wording variants, factual changes, no assumed direction |
| Temporal profile | Which patterns repeat across sessions, versions, domains and providers? | Version pins, denominator, missing cases, deduplication, source dependencies, drift/retests |
| Shared evidence | How can independent observations become a provenance graph without confusing repetition with independent verification? | Exact captures, consent, redaction, conflicting reviews, lineage, disputed and negative results |
| Model-independent access | How can users run transparent checks against open and hosted models? | User-authorized input, model/version receipt, report cost and failure limits, local and API controls |
| Auditor reliability | Does the method detect its own false or biased judgments? | Counterexamples designed to fail the auditor, label uncertainty, external review, correction history |

## Candidate starting points

1. Replicate the open pilot branches from their immutable commits, use new unseen examples and report the raw denominators—not only a favorable aggregate.
2. Propose a small dataset of minimal semantic contrasts, including equivalent sentences, one changed relation, ambiguous cases and incompatible source statements.
3. Design a provenance schema for user-authorized observations that can be exported independently of any official service.
4. Compare a local external model evaluator against independent human annotation with symmetric standards and abstention.

Return a small reproducible artifact plus the boundary of the claim. Do not require commercial services or expose private user records to reproduce scientific results.
