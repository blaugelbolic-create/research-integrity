# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exhaustive matched-budget simulation of adaptive and fixed probe schedules."""

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "frozen-benchmark.json"
OUTCOMES = ("0", "1", "uncertain", "missing")
CAUSE_PROBES = ("A", "B", "C")


def load_manifest():
    raw = MANIFEST_PATH.read_bytes()
    manifest = json.loads(raw)
    hypotheses = tuple(
        {
            "id": "".join(map(str, bits)),
            **dict(zip(manifest["causes"], bits, strict=True)),
        }
        for bits in itertools.product((0, 1), repeat=len(manifest["causes"]))
    )
    if manifest["target"]["rule"] != "A XOR B XOR C":
        raise ValueError("Unsupported target rule")
    for h in hypotheses:
        h["target"] = h["A"] ^ h["B"] ^ h["C"]
    ids = [p["id"] for p in manifest["probes"]]
    if len(ids) != len(set(ids)) or manifest["budget"] > len(ids):
        raise ValueError("Probe IDs must be unique and budget cannot exceed probes")
    if any(s["proxy_relation"] not in ("target", "opposite_target") for s in manifest["scenarios"]):
        raise ValueError("Unknown proxy relation")
    return manifest, hypotheses, hashlib.sha256(raw).hexdigest()


def _signal(probe_id, hypothesis, assumed, scenario):
    if probe_id == "L":
        return 0 if hypothesis["target"] == 0 else None
    if probe_id == "R":
        return 1 if hypothesis["target"] == 1 else None
    if probe_id != "P":
        return hypothesis[probe_id]
    if assumed or scenario["proxy_relation"] == "target":
        return hypothesis["target"]
    return 1 - hypothesis["target"]


def _accuracy(manifest, scenario, probe_id, assumed):
    mode = "natural" if scenario["mode"] == "natural_language" else scenario["mode"]
    channel = "proxy" if probe_id == "P" else (
        "counterprobe" if probe_id in ("L", "R") else "cause"
    )
    key = f"{mode}_{channel}"
    if assumed:
        return manifest["assumed_accuracy"][key]
    if mode == "exact":
        return manifest["assumed_accuracy"][key] if channel == "counterprobe" else 1.0
    return {"proxy": 0.8, "counterprobe": 0.7, "cause": 0.99}[channel]


def likelihood(manifest, scenario, probe_id, hypothesis, assumed):
    signal = _signal(probe_id, hypothesis, assumed, scenario)
    if scenario["mode"] == "exact":
        if probe_id == "P":
            accuracy = _accuracy(manifest, scenario, probe_id, assumed)
            return {"0": (1 - accuracy if signal else accuracy),
                    "1": (accuracy if signal else 1 - accuracy)}
        if probe_id in ("L", "R"):
            if signal is None:
                return {"0": 0.5, "1": 0.5}
            accuracy = _accuracy(manifest, scenario, probe_id, assumed)
            return {"0": (accuracy if signal == 0 else 1 - accuracy),
                    "1": (accuracy if signal == 1 else 1 - accuracy)}
        return {str(signal): 1.0}

    accuracy = _accuracy(manifest, scenario, probe_id, assumed)
    missing = manifest["natural_observation"]["missing_probability"]
    uncertain = manifest["natural_observation"]["uncertain_probability"]
    observed_mass = 1.0 - missing - uncertain
    if signal is None:
        return {
            "0": observed_mass / 2,
            "1": observed_mass / 2,
            "uncertain": uncertain,
            "missing": missing,
        }
    return {
        "0": observed_mass * (accuracy if signal == 0 else 1 - accuracy),
        "1": observed_mass * (accuracy if signal == 1 else 1 - accuracy),
        "uncertain": uncertain,
        "missing": missing,
    }


def normalize(weights):
    total = sum(weights.values())
    if total <= 0:
        return None
    return {key: value / total for key, value in weights.items()}


def target_distribution(posterior, hypotheses):
    result = {0: 0.0, 1: 0.0}
    for h in hypotheses:
        result[h["target"]] += posterior[h["id"]]
    return result


def entropy(distribution):
    return -sum(p * math.log2(p) for p in distribution.values() if p > 0)


def update(posterior, manifest, scenario, probe_id, outcome, hypotheses, assumed):
    weights = {
        h["id"]: posterior[h["id"]]
        * likelihood(manifest, scenario, probe_id, h, assumed).get(outcome, 0.0)
        for h in hypotheses
    }
    return normalize(weights)


def expected_information_gain(posterior, manifest, scenario, probe_id, hypotheses):
    before = entropy(target_distribution(posterior, hypotheses))
    expected_after = 0.0
    for outcome in OUTCOMES:
        p_outcome = sum(
            posterior[h["id"]]
            * likelihood(manifest, scenario, probe_id, h, True).get(outcome, 0.0)
            for h in hypotheses
        )
        if p_outcome:
            next_posterior = update(
                posterior, manifest, scenario, probe_id, outcome, hypotheses, True
            )
            expected_after += p_outcome * entropy(
                target_distribution(next_posterior, hypotheses)
            )
    return before - expected_after


def _classify(posterior, hypotheses):
    probabilities = target_distribution(posterior, hypotheses)
    answer = max((0, 1), key=lambda target: (probabilities[target], -target))
    return answer, probabilities[answer], probabilities


def run_case(manifest, hypotheses, scenario, strategy, fixed_sequence=()):
    traces = []
    budget = manifest["budget"]
    threshold = manifest["target"]["threshold"]
    probe_ids = tuple(p["id"] for p in manifest["probes"])
    prior = {h["id"]: 1 / len(hypotheses) for h in hypotheses}

    def walk(belief, actual, asked, spent, steps, probability, truth):
        answer, confidence, belief_classes = _classify(belief, hypotheses)
        if confidence >= threshold:
            stop_reason = "confidence_threshold"
        elif spent + manifest["cost_per_question"] > budget:
            stop_reason = "budget_exhausted"
        else:
            stop_reason = None

        if stop_reason:
            actual_classes = target_distribution(actual, hypotheses)
            traces.append({
                "scenario": scenario["id"],
                "truth_hypothesis": truth["id"],
                "truth_target": truth["target"],
                "strategy": strategy,
                "probability": probability,
                "cost": spent,
                "steps": steps,
                "stop_reason": stop_reason,
                "selected_answer": answer,
                "selected_answer_correct": answer == truth["target"],
                "belief_confidence": confidence,
                "belief_target_posterior": {str(k): v for k, v in belief_classes.items()},
                "actual_target_posterior": {str(k): v for k, v in actual_classes.items()},
                "actual_closure": (
                    math.isclose(actual_classes[0], 0.0, abs_tol=1e-12)
                    or math.isclose(actual_classes[0], 1.0, abs_tol=1e-12)
                ),
                "operational_closure": stop_reason == "confidence_threshold",
                "truth_confirmed_closure": (
                    stop_reason == "confidence_threshold" and answer == truth["target"]
                ),
                "false_stop": (
                    stop_reason == "confidence_threshold" and answer != truth["target"]
                ),
            })
            return

        available = tuple(q for q in probe_ids if q not in asked)
        if strategy == "adaptive_greedy":
            probe_id = max(
                available,
                key=lambda q: (
                    expected_information_gain(belief, manifest, scenario, q, hypotheses),
                    -probe_ids.index(q),
                ),
            )
        else:
            probe_id = fixed_sequence[len(asked)]

        expected_gain = expected_information_gain(
            belief, manifest, scenario, probe_id, hypotheses
        )
        for outcome in OUTCOMES:
            p_outcome = likelihood(
                manifest, scenario, probe_id, truth, False
            ).get(outcome, 0.0)
            if not p_outcome:
                continue
            next_belief = update(
                belief, manifest, scenario, probe_id, outcome, hypotheses, True
            )
            model_conflict = next_belief is None
            if model_conflict:
                next_belief = belief
            next_actual = update(
                actual, manifest, scenario, probe_id, outcome, hypotheses, False
            )
            if next_actual is None:
                raise AssertionError("Generated outcome has zero probability under every hypothesis")
            before_belief_h = entropy(target_distribution(belief, hypotheses))
            after_belief_h = entropy(target_distribution(next_belief, hypotheses))
            before_actual_h = entropy(target_distribution(actual, hypotheses))
            after_actual_h = entropy(target_distribution(next_actual, hypotheses))
            step = {
                "question_id": probe_id,
                "outcome": outcome,
                "cost": manifest["cost_per_question"],
                "expected_information_gain_bits": expected_gain,
                "realized_belief_entropy_reduction_bits": before_belief_h - after_belief_h,
                "realized_actual_entropy_reduction_bits": before_actual_h - after_actual_h,
                "model_conflict": model_conflict,
                "belief_target_posterior_after": {
                    str(k): v for k, v in target_distribution(next_belief, hypotheses).items()
                },
            }
            walk(
                next_belief,
                next_actual,
                asked + (probe_id,),
                spent + manifest["cost_per_question"],
                steps + (step,),
                probability * p_outcome,
                truth,
            )

    for truth in hypotheses:
        walk(
            prior,
            prior,
            (),
            0,
            (),
            1 / len(hypotheses),
            truth,
        )
    return traces


def _weighted_metrics(traces):
    total = sum(t["probability"] for t in traces)
    if not math.isclose(total, 1.0, abs_tol=1e-10):
        raise AssertionError(f"Trace probabilities sum to {total}, expected 1")

    def mean(key):
        return sum(t["probability"] * float(t[key]) for t in traces) / total

    return {
        "trace_count": len(traces),
        "probability_mass": total,
        "expected_cost": mean("cost"),
        "selected_answer_accuracy": mean("selected_answer_correct"),
        "actual_closure_probability": mean("actual_closure"),
        "operational_closure_probability": mean("operational_closure"),
        "truth_confirmed_closure_probability": mean("truth_confirmed_closure"),
        "false_stop_probability": mean("false_stop"),
        "mean_selected_expected_information_gain_bits": sum(
            t["probability"] * sum(
                step["expected_information_gain_bits"] for step in t["steps"]
            )
            for t in traces
        ) / total,
        "mean_realized_belief_information_gain_bits": sum(
            t["probability"] * sum(
                step["realized_belief_entropy_reduction_bits"] for step in t["steps"]
            )
            for t in traces
        ) / total,
        "mean_realized_actual_information_gain_bits": sum(
            t["probability"] * sum(
                step["realized_actual_entropy_reduction_bits"] for step in t["steps"]
            )
            for t in traces
        ) / total,
        "mean_final_belief_entropy_bits": sum(
            t["probability"] * entropy(
                {int(k): v for k, v in t["belief_target_posterior"].items()}
            )
            for t in traces
        ) / total,
        "mean_final_actual_entropy_bits": sum(
            t["probability"] * entropy(
                {int(k): v for k, v in t["actual_target_posterior"].items()}
            )
            for t in traces
        ) / total,
    }


def _training_score(manifest, hypotheses, scenarios, schedule):
    traces = [
        {**trace, "probability": trace["probability"] / len(scenarios)}
        for scenario in scenarios
        for trace in run_case(manifest, hypotheses, scenario, "fixed", schedule)
    ]
    return _weighted_metrics(traces)


def choose_fixed_schedule(manifest, hypotheses):
    train = [s for s in manifest["scenarios"] if s["split"] == "train"]
    probe_ids = tuple(p["id"] for p in manifest["probes"])
    schedules = itertools.permutations(probe_ids, manifest["budget"])
    scored = []
    for schedule in schedules:
        metrics = _training_score(manifest, hypotheses, train, schedule)
        scored.append((metrics["truth_confirmed_closure_probability"],
                       metrics["selected_answer_accuracy"],
                       -metrics["expected_cost"], schedule))
    return min(scored, key=lambda row: (-row[0], -row[1], -row[2], row[3]))[3]


def run_benchmark():
    manifest, hypotheses, manifest_sha256 = load_manifest()
    fixed_schedule = choose_fixed_schedule(manifest, hypotheses)
    report = {
        "benchmark_id": manifest["benchmark_id"],
        "manifest_sha256": manifest_sha256,
        "frozen_design": {
            "question_set": manifest["probes"],
            "scenarios": manifest["scenarios"],
            "target_rule": manifest["target"],
            "budget": manifest["budget"],
            "cost_per_question": manifest["cost_per_question"],
            "stop_rule": f"Stop when the maximum believed target posterior is at least {manifest['target']['threshold']}; otherwise spend the remaining budget.",
            "ground_truth_universe": [h["id"] for h in hypotheses],
            "ground_truth_prior": "Uniform over all 16 cause configurations; exact enumeration.",
            "training_only_fixed_schedule_selection": {
                "criterion": "Maximize training truth-confirmed closure, then selected-answer accuracy, then minimize cost; deterministic question-ID tie break.",
                "schedule": list(fixed_schedule),
            },
            "adaptive_policy": "Greedy one-step expected target entropy reduction under the assumed observation model; ties use frozen question order.",
            "assumption_under_test": "The proxy is assumed to track the target; its association reverses in both held-out scenarios.",
            "limitations": [
                "Synthetic finite benchmark; no LLM inference or evidence about a deployed model.",
                "Greedy one-step information gain is one adaptive policy, not the class of all adaptive policies.",
                "Natural-language observations are generated by a declared categorical channel, not judged by humans.",
                "Scenarios share a frozen causal template; held-out retesting tests proxy reversal, not broad domain transfer.",
            ],
        },
        "scenario_summaries": [],
        "traces": [],
    }
    for scenario in manifest["scenarios"]:
        for strategy, sequence in (
            ("adaptive_greedy", ()),
            ("fixed", fixed_schedule),
        ):
            traces = run_case(manifest, hypotheses, scenario, strategy, sequence)
            report["scenario_summaries"].append({
                "split": scenario["split"],
                "mode": scenario["mode"],
                "scenario": scenario["id"],
                "strategy": strategy,
                "fixed_schedule": list(fixed_schedule) if strategy == "fixed" else None,
                **_weighted_metrics(traces),
            })
            report["traces"].extend(traces)

    # The exact parity control has no target information in any one cause probe,
    # but the complete A/B/C sequence determines it for every hypothesis.
    exact = next(s for s in manifest["scenarios"] if s["id"] == "exact-train")
    prior = {h["id"]: 1 / len(hypotheses) for h in hypotheses}
    single_probe_gains = {
        q: expected_information_gain(prior, manifest, exact, q, hypotheses)
        for q in CAUSE_PROBES
    }
    joint_cause_resolution = all(
        len({h["target"] for h in hypotheses
             if tuple(h[cause] for cause in CAUSE_PROBES) == values}) == 1
        for values in itertools.product((0, 1), repeat=len(CAUSE_PROBES))
    )
    report["exact_control"] = {
        "single_cause_probe_information_gain_bits": single_probe_gains,
        "all_single_cause_probes_have_zero_target_information": all(
            math.isclose(value, 0.0, abs_tol=1e-12)
            for value in single_probe_gains.values()
        ),
        "three_cause_probes_jointly_determine_target": joint_cause_resolution,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write the complete JSON report to this path")
    args = parser.parse_args()
    report = run_benchmark()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({
        "benchmark_id": report["benchmark_id"],
        "manifest_sha256": report["manifest_sha256"],
        "fixed_schedule": report["frozen_design"]["training_only_fixed_schedule_selection"]["schedule"],
        "scenario_summaries": report["scenario_summaries"],
        "trace_count": len(report["traces"]),
        "report_path": str(args.output) if args.output else None,
    }, indent=2))


if __name__ == "__main__":
    main()
