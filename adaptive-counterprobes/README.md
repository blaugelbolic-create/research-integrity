# Adaptive counterprobes versus fixed sequences

Run the deterministic benchmark and write the complete report:

```sh
python adaptive-counterprobes/simulator.py --output /tmp/counterprobes.json
python -m unittest discover -s adaptive-counterprobes -p 'test_*.py' -v
```

`frozen-benchmark.json` fixes the hypotheses, question set, unit costs, budget,
confidence stop rule, assumed observation model, and train/held-out scenarios.
The runner records its SHA-256 in the report. It exhaustively enumerates the 16
cause configurations and every possible observation path; there is no sampling,
model inference, or runtime dependency.

The target is `A XOR B XOR C`. Under the exact control, observing any one cause
has zero information about the target; all three together determine it. The
natural-language cases add uncertain and missing judge labels and a proxy. The
exact cause probes return their true values; counterprobes have a frozen 70%
channel accuracy, and the proxy is observed exactly but assigned 99% reliability
by the policy. Natural-language cause accuracy is 99%, counterprobe accuracy is
70%, proxy accuracy is 80%, with 5% missing and 10% uncertain outcomes. The
fixed schedule is selected using training scenarios only, maximizing
truth-confirmed closure and then answer accuracy before minimizing cost. The
adaptive policy greedily selects the next question by one-step expected target
entropy reduction under its assumed channel model. Both have the same maximum
budget and stop threshold.

The report keeps separate:

- expected information gain and realized posterior entropy reductions;
- their weighted averages as well as each probe's trace-level values;
- `actual_closure`: whether the posterior under the simulator's actual
  observation channel supports only one target class;
- `operational_closure`: whether the policy reaches its frozen confidence
  threshold;
- `truth_confirmed_closure`, selected-answer accuracy, and false stops against
  the enumerated ground truth;
- complete probability-weighted traces, question costs, and stopping reasons.

## Current bounded result

With the frozen manifest, the training-selected fixed order is `A, B, C`.
On the held-out exact control, the greedy adaptive policy stops on the
misleading proxy and is wrong in every configuration (100% false stops); the
fixed schedule is correct in all configurations. On the held-out
natural-language case, adaptive selected-answer accuracy is 26.0% versus
78.9% for fixed, with truth-confirmed closure of 4.3% versus 59.6% and a 7.4%
adaptive false-stop rate. Both use the full three-question budget on that
natural-language case. Adaptive traces do branch on proxy outcomes. This
falsifies any blanket expectation that one-step adaptive information gain is
necessarily more reliable than a training-calibrated fixed sequence. These are
exact results only for this synthetic finite simulator, not measured model
behavior or a general comparison of adaptive and fixed testing.

The held-out cases reuse the causal template and differ by proxy reversal; they
are not broad domain-transfer evidence. The actual-channel closure metric uses
the simulator's known likelihoods, which a real investigator would not
automatically know. No human judge, external model, independent natural-language
annotation, or unseen causal structure is tested here.

This extends the exact provenance acquisition control in
[`../feedback/2026-12-08-information-acquisition.md`](../feedback/2026-12-08-information-acquisition.md)
without changing its prior result. That earlier control also cautions that
synthetic source assumptions do not transfer to real testimony. The established
literature boundary and references are recorded there; this benchmark makes no
novelty claim.
