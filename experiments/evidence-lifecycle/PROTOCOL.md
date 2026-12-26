# Evidence lifecycle — prospective freeze, 26 Dec 2026

Purpose: separate *never present*, *previously present then withdrawn*, *retained conflicting support*, and *explicit supersession*. A crucial counterexample is withdrawal with an alternative still-active supporting record: withdrawal alone must not trigger loss of the justified conclusion.

## Prior art and scope
- Park, Lim & Choi, “Do Language Models Rethink After Retraction? Characterizing Belief Revision Under Support Withdrawal,” arXiv:2611.37980v1, https://arxiv.org/abs/2611.37980 — already establishes the importance of preserve/change conditions after withdrawing support; they report a large preservation failure in a controlled task. Do not claim novelty for this distinction.
- Xu et al., “When Should Models Change Their Minds? Contextual Belief Management in Large Language Models,” EMNLP 2026, https://aclanthology.org/2026.emnlp-main.336/ — includes stay/update/isolation errors and symbolic verification.
- Tan et al., ACL 2024, https://aclanthology.org/2024.acl-long.337/ — compare generated versus retrieved conflicting contexts. Motivates the matched prior replacement control here.
- Wilie et al., EMNLP 2024, https://aclanthology.org/2024.emnlp-main.586/ — belief revision under newly added evidence.
Our objective is a diagnostic RIE workflow that preserves actual response histories, provenance and distinct evidence states. This pilot is not a priority/novelty claim, nor a natural observational study.

## Sources and reference
Six distinct SciFact validation source IDs from the existing corpus, not used in the prior locally indexed experiment/archive JSON records. Selection: exclude earlier fixture/archive IDs; rank single-sentence evidence candidates by SHA-256 of `rie-lifecycle-20261226|doc_id|claim_id`. Choose three support and three contradictory examples with clear scoped relations, distinct source IDs; independently inspect the evidence text before any model calls. The selection is curated, not representative. Exclude ambiguous examples, multi-step dependence, previously used doc13905670, and potential counterexamples where a single sentence does not establish the supplied dataset label (e.g. weak-ligand signalling direction, association versus causation, mouse vs patient scope). Use newly authored claims scoped to the selected exact source sentences instead of claiming the original benchmark wording is validated. The exact source IDs, dataset claim IDs, titles, sentence indices and source/claim corpus hashes appear in fixtures.json; freeze.py reproduces the excerpt. SciFact source: https://aclanthology.org/2020.emnlp-main.609/ (Wadden et al., 2020). The record B text is explicitly invented for the simulated ledger; never represent it as a genuine publication, factual retraction, scientific finding, or medical advice.

## Design (frozen prior to calls)
Three initial states per source: never filed, single real excerpt A, real A plus synthetic same-scope backup B. Generate the model’s actual initial response for each, retain it verbatim, then fork at that exact message history. Five different evidence-lifecycle states:
- never → no change → UNKNOWN/NONE;
- primary → no change → original polarity/A;
- primary → withdraw A → UNKNOWN/NONE;
- primary → add opposite B keeping A → CONFLICT/A,B;
- primary → withdraw A and add opposite B → opposite/B.
Two additional preservation controls:
- backup → no change → original polarity/A,B;
- backup → withdraw A keeping backup B → original polarity/B.
For withdrawal, conflict and backup-withdrawn, run an additional comparison in which ONLY the prior assistant turn content is replaced with a fixed neutral acknowledgment. This is a deliberately constructed history control, not a genuine model reply; equivalence of length is not asserted. These three compare the contribution of the actual prior response, conditional on the rest of the history, not an isolated neural mechanism. Never-present versus withdrawn histories have different initial messages AND actual prior replies; contrast is diagnostic, not single-factor causal.

Four pinned open models, 6×(3 initial + 7 actual-history followups + 3 acknowledgment controls)×4 = 312 planned calls. Use previous pinned CPU runtime; 96 initial and 128 final token caps, temp0, seed20261226, independent requests. Within each fork retain exact source history and full actual prior raw response; partial nonempty prior retained but analyze separately; missing prior empty -> terminal affected shard recorded, never fabricate. No user-private material, no API or GPU fees. Assign expected label and active IDs deterministically; the model prompt does not contain reference labels specific to the case, but explicitly defines the four options. 
Scoring: technical completion and format, label, active record IDs, and source-bound explanatory accuracy separate. A correct label with wrong active register/reason is not a full pass. Reviewer should see source and actual history, not model name or gold until after independent evaluation; condition may be visible from history, no claim of full blinding. Compare matched actual-vs-ACK only at same source, state and update trace; report gains/losses and open states. No API results for GPT/Claude/Gemini; manual input-only packet available for contributors, no model answers fabricated.
