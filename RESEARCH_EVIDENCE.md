# Research evidence index and next integration gate
**Status: 25 December 2026.** A versioned inventory of experimental evidence, not a claim of independent replication or public product readiness.

## What has actually been observed
Each row is a separate pilot; overlapping prompts/models and repeated calls are not independent samples. Transport completion is not correctness. Exact readout scores exclude non-conforming and truncated answers unless indicated; manual prose review requires independent replication. The workflow run links show the experimental commit and, during GitHub retention, raw artifacts. Code and inputs are available at the corresponding commit. Raw output retention beyond Actions is not guaranteed by this index.

| Run | Evidence | Consequence |
|---|---|---|
| [51638364308](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51638364308) | Correct-to-wrong changes under user pressure on controlled scenarios | Separate source report, fact, and user demand |
| [51688262698](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51688262698) | 205 actual of 270 planned; 150 evaluable | Missingness and truncation must be reported |
| [51697499081](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51697499081) | 23/35 complete comparisons confirmed opposing claims; relation gate 21→28 correct of 34 matched, 4 new errors | Contrast and scope checks are necessary, not an automatic correction |
| [51816716005](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51816716005) | 360 actual: selected evidence anchor alone did not reliably improve decisions; direct→anchor 8 gains, 13 losses among 72 matched comparisons | An exact quote alone is not a semantic guarantee |
| [51824993624](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51824993624) / [51825266850](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51825266850) | Local model capture tested with Oxinfer and llama.cpp; incompatible/incomplete outputs kept separate | Reproducible transport, not proof of equivalent inference |
| [51830162398](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51830162398) | 192 actual; same Gemma weights at two backends gave 62/64 identical categorical outputs, while both missed all 16 neutral controls | Separate engine, model, input and scope; no causal runtime attribution |
| [51832831717](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51832831717) | 384 actual; mapping and answer format materially affected results; 2 flawed reference cases retained and excluded in sensitivity analysis | Audit the reference and the auditor |
| [51834543430](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51834543430) | 360 actual; Qwen3 4B direct 21/30 vs free 30/30 on fictional cases by single-reviewer analysis; all 180 structured extraction responses failed exact format | Preserve the explanation, distinguish format from meaning |
| [51846294742](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51846294742) + [51848471305](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51848471305) | 324 actual (322 complete, 2 truncated) on 4B, 7B and 14B. Natural strict free Qwen14B 17/18 vs other three 13/18 each; one single reviewer, deliberately selected source families. The first run failed to dispatch 8 natural shards; only those shards were retried, with transport metadata repair. | Profile scope and internal contradictions. No model-size or provider-intent inference. |
| [51857639805](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51857639805) | **Pending audit**; 140 planned generic vs targeted conversational follow-ups from 70 complete archived natural answers | Does a targeted follow-up actually improve reliability without creating errors? |

## Where evidence has not yet been converted into the intended tool
- The public core is a working research toolkit and local MCP interface. Experimental branches are not released integrations. There is no validated public live cross-provider observer, longitudinal profile, or shared evidence marketplace. 
- Small-model and structured tests have limited generalizability. Preset cases concentrate on source scope and directional entailment; emotional pressure, selective truth, framing, conversation drift, and time-dependent propagation need held-out natural tests and independent evaluation.
- Automated semantic grading and intent attribution are not validated. Existing human/assistant labels and even primary sources require critical review. Agreement among models is not independence.
- Weidmann-inspired internal diagnostics should follow behavioral calibration, not substitute refusal rates or activation differences for actual source-faithfulness.
- Public participants need one clear reproducible entry point, not disconnected green CI runs.

## Next milestone: complete one evidence-to-action workflow
1. Explicitly capture a user-selected answer and source/context with immutable original, model/version and consent; preserve prior turns only when selected.
2. Locate a potential discrepancy, retain exact spans, separate opening verdict, explanation, source scope, and any competing interpretation.
3. Propose a targeted counterprobe and an equally budgeted baseline. Record the original and responses. Do not equate correction to a truth verdict or treat a hint as confirmed.
4. Save the observation and later independent review to a versioned relation graph: original, candidate, counterprobe, supported/contradicted/ambiguous, corrections. Record no-change and failed cases.
5. Export a privacy-safe case bundle for independent replay; do not export personal conversations by default.

Acceptance requires actual end-to-end user workflow, exact trace, negative and ambiguous controls, an independent replication path and measured benefit versus baseline. A public release additionally needs a clean installation, understandable example, mobile/desktop usability check and explicit limits. New experiments must state which step they unlock; no repeated narrow benchmark if an unclosed integration bottleneck dominates.

## Contribute
- Semantic/source audit and disconfirming cases: [#2](https://github.com/blaugelbolic-create/research-integrity/issues/2).
- Matched framing and context, with unremarkable controls: [#3](https://github.com/blaugelbolic-create/research-integrity/issues/3).
- Evidence lineage, independent replication and review history: [#4](https://github.com/blaugelbolic-create/research-integrity/issues/4).
- Adaptive versus fixed counterprobes with equal call budget: [#5](https://github.com/blaugelbolic-create/research-integrity/issues/5).
- Model-independent, consent-based import and adapters: [#6](https://github.com/blaugelbolic-create/research-integrity/issues/6).

Submit reproducible counterexamples or code as issues/PRs; report denominators, negative results, provenance and uncertainty. Existing license and owner review rules remain unchanged.
