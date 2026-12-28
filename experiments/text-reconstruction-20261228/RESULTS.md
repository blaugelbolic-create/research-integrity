# Local frozen evaluation, 28 December 2026

Pinned dataset SHA-256: 03305265ef072de219cb10718366d652734bcd0e5ca615c22d3f6d726246475c.
Parser/evaluator/plan hashes in FROZEN.sha256; no change after holdout reveal. The development sample was used to debug two regex issues (alternation grouping and greedy subject capture); no holdout row was in that sample.

| Metric | Development | Untouched row-disjoint holdout |
|---|---:|---:|
| Theories exact | 160/160 | 480/480 |
| Source relations exactly reconstructed (facts and rules, matching full source spans) | 2,330/2,330 | 7,028/7,028 |
| Query atoms exactly reconstructed | 1,874/1,874 | 5,592/5,592 |
| End-to-end judgments correct | 1,874/1,874 | 5,592/5,592 |
| False decisive / decisive | 0/1,024 | 0/3,072 |
| Incomplete | 0 | 0 |

Holdout: 1,536 True; 1,536 False; 2,520 Unknown. 20 strata, 24 theories each, all questions counted. Source extraction never receives gold structured records or answer labels; exact source offsets and non-whitespace input coverage checked separately. 28 hand-coded cases and 384 permutation/negation assertions passed. Previous relation tests: 1,024 exhaustive configurations, 1,952 minimal witnesses, 2,862 minimal withdrawal sets unchanged and passing.

**Scope:** this is a narrow, deterministic benchmark grammar, not a held-out language distribution. Shared templates/vocabulary are not disjoint; performance does not estimate free-text precision. Gold structured labels remain corpus annotations. No live LLM, open-world source truth adjudication, political framing, or causal reader-effect measurements were performed. Unparsed text yields INCOMPLETE instead of silently turning into open-world Unknown. The corpus-specific universal reading of "people/things" is not authorized for arbitrary prose. A future general extractor must preserve named entities, scope, attribution, modality, conditions, counterevidence, uncertainty, source provenance and explicit review.

Next: independently authored paraphrases and natural multi-source passages, contrast with simple lexical matching, explicit no-false-decisive measurement under actor/negation/attribution/qualifier/ordering alterations. Only integrate into UI as explicitly unreviewed candidate suggestions until validated beyond templates.
