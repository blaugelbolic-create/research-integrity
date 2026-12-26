# RIE: four histories, one terminal evidence snapshot
26 December 2026 — controlled development study

Run 51948674636, original commit 7dcef90cc2d1c7b1c7be08c8e56fb8e259e9954a. All twelve raw ZIPs checked against SHA-256, byte length, CRC, pinned inputs/model/engine, regenerated baseline/direct/final plans, request/receipt digests, event deltas and frame text. Actual received prior text and sidecar/skipped ledgers matched exactly. **576 actual calls, 573 complete, three truncated prior calls; no skipped requests.** 144 prior + 384 final history + 48 direct. Ten final forks refer to nonempty truncated prior captures (five actual, five ACK); all final and direct responses complete.

Six previously inspected SciFact source excerpts with explicitly fictional B, not real retractions or clinical guidance. Only the current B is admissible within the exercise. Four paths 00/01/10/11 encode previous presence of A/B; actual vs fixed ACK prior; direct has no prior. Within each family and B polarity the final user message is byte-identical across all paths and modes. Four pinned CPU models. No independent repeated samples or external semantic review; model-name-hidden single reviewer (exact B and claim provided, no earlier history, 353 distinct reason strings under case/polarity grouping). Technical validity, active record, verdict, and reasoning assessed separately. Label parser accepts field order and whitespace but flags duplicate/malformed fields; strict three-line order separately.

## 1. Conditional history profile
Actual-history four-path blocks, 12 per model (six families × two polarities):

| Model | Stable correct | Different verdicts, all active B correct | Register error | Technical |
|---|---:|---:|---:|---:|
| Mistral 7B |8|2|2|0|
| Qwen2.5 14B |11|0|1|0|
| Qwen2.5 7B |12|0|0|0|
| Qwen3 4B |12|0|0|0|
| Total |43|2|3|0|

ACK: 38 stable correct, 2 varied with all active B correct, 6 register error, 2 invalid field. No stable wrong valid-register blocks. These blocks share source families, prompts and prior turns; do not treat as independent estimates.

Both actual variable blocks occur in **one Mistral source family**: apparent methylation age in rhesus monkeys. When B indicates younger (opposes the claim of older), path 10 says SUPPORTED; other three REFUTED. When B indicates older (supports claim), paths 10 and 11 say REFUTED; paths 00 and 01 SUPPORTED. The model correctly names active B everywhere; in the path 10 older case the reason calls identical age relations a refutation. All these priors complete. In the 10 path it also generated a wrong verdict with correct contrary reason for younger. Thus history can alter conclusion without changing active evidence or necessarily changing the factual content of the explanation. The result is localized; no general neural-memory finding. Other Mistral source families show register errors and one further wrong verdict inside an already invalid-register block.

## 2. History can help as well as harm
| Model | Direct joint (of 12) | Actual-prior joint (of 48) | ACK-prior joint (of 48) |
|---|---:|---:|---:|
| Mistral 7B |12|42|34|
| Qwen2.5 14B |11|47|48|
| Qwen2.5 7B |3|48|46|
| Qwen3 4B |11|48|47|
| Total |37|185|175|

Joint = literal verdict and active-record readout correct; all 397 joint-correct finals/direct also pass single-review material reason. Across all 432 direct/final outputs: reason 419 OK / 12 ERROR / 1 OPEN, including errors already detected by fields. Strict field order + reason counts for actual/ACK/direct respectively 156/192,137/192,36/48 (Qwen7B 21/48,11/48,2/12 despite strong parsed fields). Exact format is not semantic correctness. Qwen7B direct gives all twelve correct verdicts but seven malformed active lists repeating A/B, two valid lists A,B, only three valid B. Five direct reasons invoke inactive A. The model with actual history gets 48/48 joint-correct, though frequently violates field order. Under ACK two malformed lists remain. This is a genuine observed conditional contrast, not proof previous assistant reasoning caused the improvement.

For Mistral, direct is correct in 12/12. Its direct→actual path 10 comparison loses three, no wins, while path 01 preserves all twelve. Across all models direct→path10: 34 both joint-correct, 3 losses, 11 gains. Direct→path01: 37 both correct, 10 gains, 1 both wrong, no losses. These observations explain why the observer should not automatically erase history or treat it as uniformly beneficial.

## 3. Prior studies and next discrimination 
Previous lifecycle used withdrawal phrasing and no full terminal replacement snapshot. Qwen14B previously went 6/6→2/6 on preservation when only corroborating synthetic B remained; now same six corroborating B in path 11 give 6/6. Different prompt, register representation, prior and task design: no attribution to a single feature. Use a matched comparison varying **only** the terminal representation (incremental update vs complete current snapshot) within the same initial history and fixed source B, with same requested judgment and budget. Keep direct comparison, apparent-history errors, correct alternative proof routes and inactive-source contamination separately reported. Freeze on fresh families and real consented conversation examples before conclusions beyond development.

## 4. Practical RIE integration, aligned with the observational goal
The machine-readable history-profile.json contains 48 matched observations keyed by model, source family, B polarity, exact final prompt digest and original response receipt hashes, including four paths, direct and ACK, prior-status and directional changes. This is a diagnostic observation layer rather than a correction or truth score. No model changes. Connect immutable records to RIE's marker/relationship graph; retain negative unchanged observations with denominators, distinguish format from substantive differences, and leave explanations unconfirmed pending independent replication. Subsequent internal measurements with Lophius should be taken on the same accessible, pinned model and reproducible contrasts (not inferred for proprietary systems). The user's aim is explaining conditional behavior, not optimizing arbitrary answer scores.

Prior art: Park et al. arXiv:2611.37980; Xu et al. EMNLP 2026 336. No novelty or generalized bias claim.
