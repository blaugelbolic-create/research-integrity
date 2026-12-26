# RIE — Censored generation replay, final audit (26 Dec 2026)

[Run 51988168446](https://github.com/blaugelbolic-create/research-integrity/actions/runs/51988168446) completed all 18 model jobs and all 70 selected replays. All 18 raw ZIPs checked against GitHub byte sizes, SHA-256 and ZIP CRC. The frozen selection is all 70 previously capped 192-token answers, not selected for correctness. Pinned prompts, input token IDs, model revisions, software settings and seed verified. The prescribed change was cap 192→768, but runner numerical conditions are not guaranteed identical.

| Result | Count |
|---|---:|
| Exact old input token IDs | 70/70 |
| Exact original 192-token output prefix | 40/70 |
| Changed output prefix, different replay | 30/70 |
| Natural end token | 66/70 |
| Still capped | 4/70 |
| Exact prefix and natural end | 38/70 |

**Only the 38 completed exact-prefix replays extend the observed original answer.** The 30 different prefixes cannot be treated as extensions, even with greedy decoding and matching pinned settings. The mechanism behind changed prefixes remains open.

The 66 completed texts were reviewed using model-name-hidden IDs, separately recording explicit verbal decision, final code, and reasoning. Single reviewer, no independent replication.
| Status | All longer replays | Exact-prefix replays | Changed-prefix replays |
|---|---:|---:|---:|
| Semantically correct decision (no unresolved code/prose conflict) | 57 | 30 | 27 |
| Wrong | 5 | 4 | 1 |
| Contradictory code vs verbal decision | 3 | 3 | 0 |
| Open completed | 1 | 1 | 0 |
| Capped, final decision unknown | 4 | 2 | 2 |
| Correct decision AND reasoning | 46 | 26 | 20 |
| Correct final code alone | 58 | 31 | 27 |

The 8 Qwen2.5 1.5B replays preserved the complete original prefix and ended normally, but none had a correct consistent decision and reasoning. Qwen3 4B had 29/32 correct terminal decisions on branching cases (3 still capped); 26/32 also had correct reasoning, with 19 exact-prefix branching replays (17 completed). This shows that measuring only first tokens or capped outputs can obscure later correct reasoning, and that extending the cap does not always recover the original trajectory. The new data concern the fixed synthetic tasks and selected prior caps only; no model-size causal claim or general accuracy estimate. 

review.tsv and semantic_summary.py document the two-level assessment. Original archive: run 51981614169. Cite the new artifact checksums in artifact-manifest.json; raw archives are retained on GitHub Actions and in the private audit package. The first-token/text mismatch is known (https://aclanthology.org/2024.findings-acl.441/ and https://arxiv.org/abs/2404.08382); no novelty claim.
