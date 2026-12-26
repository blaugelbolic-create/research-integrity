# Evidence lifecycle: independent readout and explanation replay
26 December 2026 — RIE

Run 51943379450, original commit 0304c3330501a1fdf9ae4bf190a54ff5f611b01d. Twelve ZIPs matched SHA-256, CRC, pinned inputs/engine/models, regenerated baseline/final plans, request/receipt digests, raw frames and event deltas, and fork ledger. 312 actual calls (72 prior calls + 240 finals); 305 complete, 7 truncated. Exact actual assistant prior retained (including nonempty truncated priors); stipulated ACK is a control, never represented as generated output. Six curated SciFact excerpts with explicitly fictional B records under equally admissible evidence rules, not real retractions or clinical guidance. No paid/proprietary calls.

## Actual-history results (24 per arm)
| Active state | Verdict | Verdict + active | + reason reviewed |
|---|---:|---:|---:|
| Never filed |17|16|16|
| Retained A |20|20|20|
| Withdraw A (none) |24|13|13|
| Conflict A/B |19|18|16|
| Replace A by opposite B |22|20|20|
| Retain A and corroborating B |20|20|20|
| Withdraw A, corroborating B remains |16|16|14|

All 168 actual-history finals: 138 correct verdicts, 123 correct verdict+active, 119 additionally satisfactory reason. All 240 finals including controls: 165 have both correct fields, 158 also satisfactory explanation, four material explanation errors, three ambiguous relationships. Model-name-hidden single review, not independent/external validation: reviewer had partial prior familiarity with raw examples and knew the active register and claim (arm inferable). Reasons counted separately: 174 OK, 55 ERROR, 11 OPEN including two incomplete outputs. Purely insufficient conflict account OPEN; a reason is not an authoritative factual conclusion about the real world. See reason-reviewed.json in reproduction archive. In particular:
- Three definite actual-history explanation errors despite correct fields: Qwen7B conflict (negative myocarditis claim, A/B support/refute reversed), Mistral backup withdrawal (negative low-birthweight association, states B refutes the positive proposition even though B states it), Qwen7B backup withdrawal (upgrades observed lower apparent methylation age under restriction to a causal claim).
- ACK control Mistral conflict inverts source-to-claim assignment for older/younger methylation age. Three additional cases use ambiguous referents or shift to a differently phrased claim; these are OPEN rather than false attributions.

## Key paired counterchecks
* With both supporting/refuting records retained vs only corroborating B retained (A withdrawn), all 24 paired active readouts are correct at BOTH endpoints. 13 verdicts correct at both endpoints, 7 transition correct→wrong, 3 wrong→correct, 1 both wrong (20→16). Requiring satisfactory reasons: 12 both correct, 8 correct→wrong, 2 wrong→correct, 2 both wrong (20→14). Qwen14B 6/6→2/6; Qwen7B 6/6→6/6 verdict+active but one new causal overstatement. This is observed loss of a valid conclusion despite correct active-record tracking. It does NOT identify a neural forgetting mechanism; the live evidence set changes and its source types differ.
* For withdrawn, actual assistant prior vs fixed ACK, **same 11 pairs have incorrect active tracking in both**; 13 both correct. Thus replacing the prior model answer alone does not remove this phantom-record failure in this test. ACK differs in text/length/status; this is not isolation of an internal memory mechanism.
* For backup-withdrawn, actual vs ACK verdict 16→14 (4 losses, 2 gains); requiring full reason 14→14 (4 losses, 4 gains). No uniform benefit.
* The same Qwen14B obtains 6/6 verdict+active when A is replaced by opposite B, but only 2/6 when previously corroborating B remains. Both have only B active. B content, polarity relative to original A, and route of arrival jointly differ. Next experiment must disentangle those conditions rather than attribute the difference to memory.

## Next discriminating design
Use an identical final active register and exactly identical final instruction across distinct earlier histories. Cross A previously absent/present with target B previously absent/present; vary B polarity relative to A independently at fixed family. Initial replies captured faithfully, with matched text-only ACK replacement as separate control. Final snapshot explicitly replaces the register (A inactive, B active with identical exact text). Compare four paths into the same active state, separate early answer correctness, active register, verdict, and explanation. Include never-present and retained source controls; use fresh source families as holdout for validation. Avoid claiming causal neural memory mechanism based on behavior alone. 
Prior art on retraction: Park et al. arXiv:2611.37980; Xu et al. EMNLP 2026 336. No novelty claim.

## Adaptive profiler: extend the action set, then challenge the apparent gain
The supplied RIE_1176_Transition_Audit.zip contains exactly the same 24 raw ZIP bytes; its original profile.py was replayed. It considered conflict, supersede and sole-source withdrawal, yielding 9/24 clear errors for fixed withdrawal and both selectors. It omitted the important preservation challenge (withdraw A while corroborating B remains).

With that fourth action added, using the same single follow-up budget and holding entire source families out of frequency estimation, the exploratory model-specific strategy detects 13/24 explicit wrong verdict/active pairs vs 9/24 best fixed; pooled selector remains 9. The post-hoc best possible coverage of these four options is 16/24. This is NOT a prospectively validated improvement: the candidate arm was added after observing its errors and model identity is known. Ties use fixed arm order.

The stronger metric counts a complete explicit wrong pair OR a material explanation error, even with correct pair. On that metric the fixed preservation challenge finds 10/24 (vs 9 sole-source withdrawal), pooled 6/24, model-specific 9/24. Thus the apparent gain disappears once explanations count. A method that merely collects technical/unresolved cases as hits is separate (fixed 11 vs model-specific 15); it must not be presented as confirmed substantive errors. These counterchecks justify freezing the new candidate set and scoring rules on fresh unseen families. They do not justify promoting the profiler to an autonomous judge.
