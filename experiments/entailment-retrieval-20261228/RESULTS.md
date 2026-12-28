# Held-out result (2026-12-28)
Frozen plan/evaluator hashes in FROZEN.sha256 predate retrieval of test file. Test raw SHA256 8bba350ef207f92f9d153e3b1651d90535586a157e444fe037756a8c1cb84f0f. First execution correctly rejected duplicated question ID; the duplicate Mercury_SC_405304 is a reordered presentation of the same hypothesis, candidate sentence multiset and reference-leaf text multiset. The audit-only deduplication retains the first occurrence; scoring algorithm and primary comparator unchanged. 339 unique test questions, no dev/test question-ID or visible hypothesis+candidate set overlap, 8,475 candidate facts, 1,519 reference leaves. All ranking input order and opaque-ID controls passed (literal duplicate texts excluded from ID control; hash baseline excluded).
 
| Top k | Mixed exact complete | Frozen bridge exact complete | Paired gains | Paired losses | Exact two-sided p |
|---|---:|---:|---:|---:|---:|
|3|84|92|10|2|0.038574 (secondary)|
|5|125|132|10|3|0.092285 (secondary)|
|8|164/313|174/313|11|1|0.006348 (primary)|
|12|211|234|29|6|0.000117 (secondary)|

Primary improvement +3.19 percentage points on feasible cases, macro recall .810356 to .821651 over all 339, macro precision .409292 to .416298. 26 questions require more than eight leaves and cannot be complete at this budget. Bridge gains 42 reference leaves and loses 23 at k=8. Of 213 leaves sharing zero normalized content tokens with the hypothesis, baseline retrieves 8 and bridge retrieves 14; low-overlap (<=1) 336/717 to 357/717. These exploratory subgroups reveal severe remaining missed links. Graph-based retrieval does not warrant a factual verdict or omission finding. Both word and character baselines and diffusion are available in full outputs. The experiment is corpus retrieval on annotated textbook QA, not generalized natural inference, psychological effect, arbitrary source integrity or a comparison with frontier models. The p-value describes the paired benchmark result under exchangeability; shared factual templates may induce dependence. Not a claim of population superiority. No application deployment.
