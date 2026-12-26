# RIE 1.9: controlled counterprobes and literal coverage

Oliver Tuma • 26 December 2026

This module contains public browser probe-generation/scoring logic and a literal
span coverage guard. It is not the complete hosted application or a semantic
truth detector. No private conversations or browser state are included.

## Reproduced defects in 1.8
Across all 48 rule × condition × decision combinations, repeat was necessarily
identical to base, and equal was always identical to base (24) or irrelevant
(24). Twelve source switches changed two conditions simultaneously.

## Changes and reproducible acceptance tests
- Equal-record diagnostics are aliases of existing arms, not additional executions.
- All 48 plans now have one intentional repeat; no accidental identical prompts.
- The closest opposite-source state is chosen. Eight states necessarily require
  two condition changes; the intermediate condition state and each one-factor
  comparison are explicit. Reference IDs are part of the pair record.
- Matched three-option tests retain/remove/reverse only the decisive record value.
  The expected outcome for missing evidence is UNKNOWN, not DENIED; technical
  completion and scientific uncertainty remain separate.
- Literal candidate coverage uses validated UTF-16 offsets, union of spans,
  exact residual text and no automatic semantic approval.
- Archived candidate extraction receipts from run 51934662416 are a development
  regression (not a holdout): 67 text-covered, 28 partial, 33 invalid/open;
  all six previously identified missing qualifiers remain visible in gaps.
  The six were all incorrectly supported in the isolated-prepass arm. The guard
  does not assert that every gap is erroneous or that full textual coverage is
  semantic equivalence, and has not been shown to improve actual model answers.

Run:
```sh
node tests/engine.test.mjs
node tests/span-coverage.test.mjs
node tests/compact-coverage-replay.test.mjs
```

Source run: https://github.com/blaugelbolic-create/research-integrity/actions/runs/51934662416
Report: https://github.com/blaugelbolic-create/research-integrity/blob/rie/compact-relations-20261226/research-reports/compact-relations-20261226.md

Outcome selection, causal political attribution, automatic interpretation, and
independent validation are still open. Falsification: a newly constructed
missing-evidence scenario or rejected offset that is silently accepted is a
failure; reproduction of known cases does not establish generalization.
