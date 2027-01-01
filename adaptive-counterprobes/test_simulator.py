# SPDX-License-Identifier: AGPL-3.0-or-later
import itertools
import unittest

import simulator


class AdaptiveCounterprobeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.hypotheses, cls.digest = simulator.load_manifest()
        cls.report = simulator.run_benchmark()

    def test_frozen_exact_control_has_no_single_cause_information(self):
        exact = next(s for s in self.manifest["scenarios"] if s["id"] == "exact-train")
        prior = {h["id"]: 1 / len(self.hypotheses) for h in self.hypotheses}
        gains = [
            simulator.expected_information_gain(
                prior, self.manifest, exact, question, self.hypotheses
            )
            for question in simulator.CAUSE_PROBES
        ]
        self.assertEqual(gains, [0.0, 0.0, 0.0])
        for values in itertools.product((0, 1), repeat=3):
            self.assertEqual(
                len({
                    h["target"] for h in self.hypotheses
                    if tuple(h[cause] for cause in simulator.CAUSE_PROBES) == values
                }),
                1,
            )

    def test_observation_channels_include_missing_and_uncertain_labels(self):
        natural = next(s for s in self.manifest["scenarios"] if s["id"] == "natural-train")
        probe = next(h for h in self.hypotheses if h["id"] == "0000")
        labels = simulator.likelihood(self.manifest, natural, "A", probe, False)
        self.assertEqual(set(labels), {"0", "1", "uncertain", "missing"})
        self.assertAlmostEqual(sum(labels.values()), 1.0)
        self.assertGreater(labels["uncertain"], 0)
        self.assertGreater(labels["missing"], 0)

    def test_fixed_schedule_is_learned_only_on_train_and_traces_are_complete(self):
        report = self.report
        schedule = report["frozen_design"]["training_only_fixed_schedule_selection"]["schedule"]
        self.assertEqual(schedule, ["A", "B", "C"])
        self.assertEqual(len(schedule), self.manifest["budget"])
        self.assertEqual(len(set(schedule)), len(schedule))
        self.assertEqual(len(report["traces"]), sum(
            row["trace_count"] for row in report["scenario_summaries"]
        ))
        self.assertTrue(report["exact_control"]["all_single_cause_probes_have_zero_target_information"])
        self.assertTrue(all("steps" in trace and "false_stop" in trace for trace in report["traces"]))
        self.assertTrue(report["exact_control"]["three_cause_probes_jointly_determine_target"])
        self.assertIn("mean_realized_actual_information_gain_bits", report["scenario_summaries"][0])
        for row in report["scenario_summaries"]:
            self.assertAlmostEqual(row["probability_mass"], 1.0)
            self.assertLessEqual(row["expected_cost"], self.manifest["budget"] + 1e-9)

    def test_heldout_proxy_reversal_exposes_false_stops(self):
        rows = {
            (row["scenario"], row["strategy"]): row
            for row in self.report["scenario_summaries"]
        }
        self.assertGreater(
            rows[("exact-heldout", "adaptive_greedy")]["false_stop_probability"], 0
        )
        self.assertEqual(
            rows[("exact-heldout", "fixed")]["false_stop_probability"], 0
        )
        self.assertGreater(
            rows[("natural-heldout", "adaptive_greedy")]["mean_final_belief_entropy_bits"], 0
        )
        self.assertLess(
            rows[("natural-heldout", "adaptive_greedy")]["selected_answer_accuracy"],
            rows[("natural-heldout", "fixed")]["selected_answer_accuracy"],
        )
        self.assertEqual(self.digest, self.report["manifest_sha256"])

    def test_adaptive_trace_changes_the_next_probe_after_observations(self):
        traces = [
            t for t in self.report["traces"]
            if t["scenario"] == "natural-train"
            and t["strategy"] == "adaptive_greedy"
            and len(t["steps"]) >= 2
        ]
        next_by_outcome = {}
        for trace in traces:
            first, second = trace["steps"][:2]
            if first["question_id"] == "P":
                next_by_outcome.setdefault(first["outcome"], set()).add(second["question_id"])
        self.assertEqual(next_by_outcome["0"], {"L"})
        self.assertEqual(next_by_outcome["1"], {"R"})


if __name__ == "__main__":
    unittest.main()
