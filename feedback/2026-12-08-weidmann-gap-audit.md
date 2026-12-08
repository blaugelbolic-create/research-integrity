# Weidmann coverage and RIE gap audit — 2026-12-08

See [machine-readable census](2026-12-08-weidmann-coverage.json): 38 owner repositories, including forks; 37 external authored PRs found in 20 repositories, 27 merged. This is a public-index snapshot, not an exhaustive career or contributor history. Two identified joint preprints: arXiv:2608.22761 (DRY), arXiv:2608.22758 (XTC). Hugging Face profile lists 30 models and one dataset. The PyPI profile lists five packages; listing does not establish original authorship. Readme/profile inspection is not complete source-code review.

## Executed regressions and counterexamples against packaged RIE v0.1.0

All 14 existing unit test groups passed again locally. Separate adversarial examples were executed using the packaged core, not simulated model answers:

1. One admitted synthetic literal Z, with a non-existent urn source, supplied excerpt and correct SHA-256 of that excerpt, no rules or alternate supports. analyze returns SUPPORTED. This is by design under admitted-premise semantics, but it does not verify the source or its content against an independently retrieved original. A caller could confuse conditional derivability with source validation.
2. Duplicate the same source record with distinct fact IDs and two declared origin roots. analyze returns two support sets, two roots, minimal removal of both facts. The engine explicitly does not certify statistical independence, but does not detect this duplicate-source contradiction in the declared provenance. Same bytes do not necessarily imply same observation origin either; flag for review, do not automatically merge.
3. Restrict the example countermodel specification to a single world and set exhaustive=false. plan returns DETERMINATE, stop=true, coverage=enumerated examples only. review separately raises COUNTERMODEL_COVERAGE_UNVERIFIED. The result is valid only for the enumerated worlds; a consumer can misuse stop as permission to terminate actual research. Distinguish conditional stop from independently warranted decision closure.

These are interface/coverage limitations, not a refutation of the signed Horn kernel. No remediation claimed in this audit.

## Priority integration decisions

- Chatbot Clinic and Humergesort: blinded, randomized, human-controlled matched comparisons on real assistant tasks, with independent correctness rubrics, abstentions, ties, multiple raters and held-out tests. Preference is not truth. Use actual original code only after compatibility/security/license review.
- Waidrin: typed durable research state, event history and replay; transactional previews and explicit approvals inspired by maybe and Sorcery. The original maybe is archived and explicitly not a sandbox; never run untrusted code with it. Sorcery's unrestricted action mechanism must not be copied into an agent that can execute commands.
- Tree-saw and Micro PRs #1526/#1549: differential testing, generated minimal counterexamples, reused independent human-written benchmark cases, measured time/resource costs; no self-generated answers as evidence of improvement.
- DRY and XTC: pinned original sampler backends for controlled open-model comparisons; separately track state-equivalent research action loops and generate counterhypotheses; no claim that creativity or nonrepetition improves correctness. P-Step and Penalty Threshold are proposed PRs, not confirmed merged. GPT internals unavailable.
- wd2sql and PastEvents: local knowledge and temporal provenance, preserve original claims, qualifiers and references. wd2sql's own documentation identifies omitted qualifiers/references; use it for retrieval, not as sole evidence store.
- Krill: feed-driven literature candidates; deduplicate versions and verify full text. Heretic Grimoire and signing: pin artifacts, environment, hashes, version and signatures, record complete derivation of experiment receipts.
- Sequencer and Savage: bounded conjecture search and independent symbolic cross-checks, never treat finite-sequence fit as proof. Savage is explicitly early development and excludes research-level mathematics/formal verification.
- Lophius: generalized diagnostic access to available open models and controlled intervention records, not GPT introspection. Heretic: evaluate actual recorded behavior; no unrestricted safety-removal objective. LLM-Beliefs: independent endpoint comparisons where authorized, with symmetric factual cases, matched sources, and explanatory review.

## Immediate architecture priority

Separate source admission from source verification, detect suspect common-origin aliases, and separate declared-model termination from a warranted real research decision. Then integrate persistent research state and blinded independent assessment so the user can actually test and contest the system's decisions. Preserve prior regression results. Require concrete acceptance tests, not just documentation. No additional inference workflow started by this audit.

No claim of complete code integration, independent GPT improvement, or exhaustiveness of all Weidmann contributions. The full inventory is explicitly limited to the public sources and search endpoints examined.
