# RIE — open, evidence-linked research cycle

An open research initiative originated by Oliver Tuma. This is a proposed integration of existing RIE research and diagnostic interfaces inspired by Philipp Emanuel Weidmann's work; it does not imply collaboration or endorsement by Weidmann or his collaborators.

## Why connect the components?

A fluent answer, a high model confidence, an internally consistent proof, and a claim supported by independent sources are different things. RIE brings these observations together without collapsing them into a single score. Its research question is whether a system can identify what is missing, choose the next most informative check, preserve valid previous results, and learn better research strategies from measured outcomes.

```mermaid
flowchart TD
    A["Question, scope, source versions and candidate explanations"] --> B["Evidence and provenance graph (RIE)"]
    A --> C["Actual model outputs and optional diagnostic readouts"]
    B --> D["Matched contrast: evidence, conclusion, alternatives"]
    C --> D
    D --> E["Countermodels and cost-bounded query planning"]
    E --> F["Acquire the next verified observation"]
    F --> G["Recompute support; regress earlier results"]
    G --> H["Independent review; record failures and limitations"]
    H --> I["Compare and revise research strategy"]
    I --> E
    H --> J["Versioned research receipt and replay"]
```

These arrows are information flow, not claims about causality inside a model.

## Component map and status

| Component | Available now | Next independently testable integration |
|---|---|---|
| Evidence and formal reasoning | [RIE core](rie/src/rie/core.py), [schema](rie/SCHEMA.md), signed Horn support, provenance, regression | Source-span interpretation calibrated against independent reviewers; distinguish known premises from candidate ones |
| Observation and diagnostics | [Lophius, original Heretic scorer, LLM-Beliefs adapters](rie/README.md#original-weidmann-tools), optional and separate | Accept pinned readouts alongside exact prompts and complete outputs; no invented internals or unsupported claims |
| Counterexamples and reverse learning | Finite countermodel plan, [falsification](rie/src/rie/falsify.py), [operating standard](feedback/RESEARCH_OPERATING_STANDARD.md) | Generate rival explanations, validate them, compare adaptive query selection to a matched-budget fixed plan |
| Evidence state and reproducibility | [State](rie/src/rie/state.py), [ledger](rie/src/rie/ledger.py), [Grimoire audit](feedback/2026-12-08-grimoire-reproduction.md) | Versioned receipts for source, code, model, observation and review; replay in distinct environments when possible |
| Evaluation | [Blinded comparison](rie/src/rie/evaluation.py), matched response analysis, [prior verified results](feedback/2026-12-08-weidmann-external-verifier.md) | Unseen real-model tasks, adjudicated full responses, uncertainty and error retention; no automatic weight changes |
| Robust reconstruction | [Exact-rational certificate proposal PR #21](https://github.com/blaugelbolic-create/research-integrity/pull/21) (not merged) | Separate source removal from unknown corrupt or dependent evidence groups; audit proof and scale limits |
| Public evidence lab | Separate product, not the public Python package | Local-first inspection and optional export, explicitly authorized data transfer only |

Every stage must preserve inputs, assumptions, alternatives, and the status of each result. A hash authenticates bytes relative to a trusted receipt, not the truth of the text. An observed model activation does not establish a causal reasoning mechanism. A finite countermodel set is not automatically exhaustive. Closed-source model internals are not available by assertion.

## Run the first complete, controlled evidence cycle

From the repository root:

```sh
python -m pip install ./rie
python rie/examples/research_cycle.py > research_cycle.json
python -m unittest discover -s rie/tests -p 'test_*.py'
```

No model download, API credential, internet request during execution, or private input is needed for the control. The example uses the existing RIE core, not a separately invented evaluator.

A synthetic source decides which of two other source observations is relevant to a target; a fourth observation is irrelevant (date). The actual decision labels for all sixteen worlds are derived by the signed Horn kernel and independently checked against the Boolean definition. The planner selects observations until the retained worlds agree **and** the actual admitted evidence supports that decision. Each round returns a packet digest, feasibility set, proof status and next-query choices. The report expressly leaves external diagnostic modules NOT_RUN.

The 29 existing unit-test methods also passed in a local snapshot of the pinned base.

**Observed local result on the base commit `5bc9ce70b95bce1bc7ffca3616a276191d19aae7` with the new example:**

| Control | Result |
|---|---:|
| Declared worlds | 16 |
| Adaptive plan: correctly settled with at most two queries | 16/16 |
| Best fixed set of two queries with same proof requirement | 8/16 |
| Date-invariant pairs | 8 |
| Constant positive synthetic label: correct / all | 8/16 |
| Constant label: correct invariance pairs / all | 4/8 |
| Proof-derived synthetic label: correct / all | 16/16 |

The two-query gain is for this explicitly constructed selector problem, not a performance result for an AI model or a novel general complexity theorem. The constant label control demonstrates why invariance alone does not establish correctness. The entire trace is printed with a machine-readable mode flag and no global closure assertion.

## Connect recorded model diagnostics to the same evidence receipt

The `rie.research_receipt` module is the first concrete interface between the existing Lophius capture format and a guarded RIE review. The module takes a local JSON bundle containing:

- `mode`: `SYNTHETIC_FIXTURE` or `DECLARED_RECORDED_OUTPUT`; neither is independent authentication.
- `capture`: the existing Lophius adapter output (`tool`, tool version, model ID, pinned revision and complete ordered rows).
- `annotations`: one entry per captured row, with the index, exact UTF-8 prompt/response SHA-256, canonical `rie.core.digest(row)`, a reference locator, a separate annotation locator, and an existing matched observation as defined in the [data contract](rie/SCHEMA.md). Labels are explicitly supplied by a reviewer; the module never invents them.
- `review`: one shared-scope evidence packet, optional source receipts, before/after comparison and countermodel plan; do not include a second observation list.

```sh
python -m rie.research_receipt rie/examples/research_receipt.json > receipt.json
```

This bundled demonstration is synthetic. It intentionally contains two answers that differ despite unchanged evidence, and returns one correct answer of two, a mismatch in the invariance pair, and conditional support for the proposition. Source-text review and conditional closure remain separate. The module checks all rows, refuses omissions, duplicates and mismatched prompt, response or diagnostic digests, and binds the full capture and checked labels to versioned receipts. It exposes `scorer_observations` for the existing optional Heretic and binary LLM-Beliefs replay adapters; those scorers remain explicitly NOT_RUN until a separate execution is actually performed. A joined receipt does not authenticate a local file or transform a supplied label into a verified judgment.

For an authorized local model, use the existing pinned Lophius adapter to obtain the capture, then annotate the **actual complete responses** using an independent reference. The module's `text_hash` and core `digest` functions produce the annotation binding fields. The original captured file must be retained for later byte/row verification. No inference, model-weight modification, network transfer or automatic publication is performed by either example. Keep raw prompts and source text local unless there is explicit permission to share them.

**Test evidence:** 29 previous unit-test methods and 10 new receipt-join tests passed on the pinned base snapshot; exact output of the selector control was unchanged. The example was also run through the module's CLI successfully. No actual model inference, scorer run or general-language improvement was measured in this integration.

## Next milestone: real observations with a held-out test

Do not optimize the demonstration itself. Extend it to a predeclared, reproducible test on public evidence with actual complete model responses.

1. **Freeze question families and sources.** Use public ProofWriter controlled-language cases with a distinct family/domain holdout, plus published source-based cases whose full responses are independently annotated. Keep development cases separate. Include competing admissible source interpretations, negative controls and unresolved cases; report all exclusions. Pin dataset revisions, excerpts and checksums; do not copy private conversations.
2. **Freeze the comparator.** Compare an unassisted model, fixed counterprobes at the same acquisition/inference budget, and RIE-selected counterprobes. Keep permitted tools, models, seeds, token budget, context and evaluators comparable. Never confuse evidence supplied to the system with ground-truth labels. No poisoning or attempts to defeat model safeguards.
3. **Observe, do not assume.** Capture actual Lophius readouts only where a model is accessible; original Heretic scorer and LLM-Beliefs can evaluate recorded outputs. Report missing readouts explicitly. Compare complete response, relation, source attribution and error type. Avoid optimizing a refusal or compliance score.
4. **Select and discriminate.** Competing explanations must predict different controlled outcomes. A relevant omission, unsupported inference, irrelevant context sensitivity and unresolved source conflict require different tests.
5. **Measure and revise.** Primary outcomes: independently verified correction count, new errors introduced, changed correct answers retained, calibrated abstentions, and cost per correct resolution. Report matched denominators, clustering and confidence intervals, missing runs and counterexamples. A threshold selected on development cases must be frozen before held-out evaluation.
6. **Independent reproduction.** Publish a small fixture and code with applicable licenses, raw public or synthetic observations, version receipts and independent review. Store only authorized public inputs. Negative or ambiguous results are welcome; review the original source rather than relying on summaries.

Success requires an observed improvement under the controlled test and retention of already-correct judgments. The diagnostic layers and receipt-join interface are available; the complete live loop and generalization to real scientific texts remain open research. No automatic self-modification or publication is implemented.

## Join the research

Choose a concrete contribution. A reviewer does not have to adopt all our assumptions to participate.

- **Replicators:** reproduce the selector control and design one that defeats it when alternatives are omitted.
- **Model experimenters:** produce matched full responses from authorized local models and pinned diagnostic artifacts under a fixed budget.
- **Formal-method researchers:** validate provenance and exact query/rank certificates; supply counterexamples.
- **Linguists and domain experts:** independently annotate source claims, qualification, scope, and omissions; document disagreement.
- **Software maintainers:** connect the adapters to the same receipt and replay interface, improve tests, and preserve backward compatibility.

Start with [the open roadmap](RESEARCH_ROADMAP.md), [contribution guidance](CONTRIBUTING.md) and [the existing issue list](https://github.com/blaugelbolic-create/research-integrity/issues). Propose a focused issue or pull request with a falsification criterion, exact input versions, a regression, and clear limitations. [Licenses](LICENSE) and [RIE license](rie/LICENSE) remain unchanged. No obligation to share private data or to transfer contributor rights.

## Earlier measurements to preserve

- [External verifier audit](feedback/2026-12-08-weidmann-external-verifier.md): 115/115 covered held-out controlled-language cases correct; 35 of 150 total outside scope, including 30 paraphrases. Same generator/vocabulary, not general-language validation.
- [Negative activation result](feedback/2026-12-08-grimoire-activation-negative-result.md): changing logits did not demonstrate improved decisions; baseline failed to discriminate proofs.
- [Semantic readout](feedback/2026-12-08-semantic-readout-decoupling.md): answer-code and position effects can invalidate apparent confidence; label rotation alone is insufficient.
- [Grimoire reproduction audit](feedback/2026-12-08-grimoire-reproduction.md): byte identity, actual replay and fresh independent inference must be distinguished.

Do not erase these results when integrating the components. New work should directly answer a limitation, not rename an old result as a new discovery.
