# SPDX-License-Identifier: AGPL-3.0-or-later
import math
import random
import unittest

from rie.adversarial import (
    World,
    audit_worlds,
    exhaustive_minimum_hitting_set,
    failure_patterns,
    linear_minimax_target_error,
    minimum_cost_hitting_set,
    minimum_cost_observation_design,
)


class AdversarialProvenanceTests(unittest.TestCase):
    def test_source_count_and_single_erasure_are_insufficient(self):
        copies = [f"copy{i}" for i in range(5)]
        worlds = [
            World("zero", 0, ({copy: 0 for copy in copies},)),
            World("one", 1, ({copy: 1 for copy in copies},)),
        ]
        shared = audit_worlds(
            worlds, {"one-origin": copies}, k=1)
        self.assertEqual(shared["status"], "AMBIGUOUS")
        self.assertEqual(shared["witnesses"][0]["affected_observations"], copies)

        two = [
            World("zero", 0, ({"a": 0, "b": 0},)),
            World("one", 1, ({"a": 1, "b": 1},)),
        ]
        single_erasure = audit_worlds(
            two, {"ga": ["a"], "gb": ["b"]}, k=1)
        self.assertEqual(single_erasure["status"], "AMBIGUOUS")
        self.assertTrue(any(w["left_failure"] == ["ga"]
                            and w["right_failure"] == ["gb"]
                            for w in single_erasure["witnesses"]))

    def test_overlap_and_asymmetric_failure_pairs(self):
        worlds = [
            World("zero", 0, ({"a": 0, "b": 0, "c": 0},)),
            World("one", 1, ({"a": 1, "b": 1, "c": 1},)),
        ]
        overlap = audit_worlds(
            worlds, {"left": ["a", "b"], "right": ["b", "c"]}, k=1)
        self.assertTrue(any(w["affected_observations"] == ["a", "b", "c"]
                            for w in overlap["witnesses"]))
        restricted = audit_worlds(
            worlds, {"left": ["a"], "right": ["b"]},
            failure_pairs=[((), ()), (("left",), ())])
        self.assertEqual(restricted["status"], "IDENTIFIABLE")
        known = audit_worlds(
            [
                World("zero", 0, ({"a": 0, "b": 1},)),
                World("one", 1, ({"a": 1, "b": 1},)),
            ],
            {"bad": ["a"]}, failure_pairs=[(("bad",), ())],
            known={"a": 1, "b": 1},
        )
        self.assertEqual(known["status"], "AMBIGUOUS")

    def test_ambiguous_correlated_profiles_partial_observations(self):
        worlds = [
            World("even", 0, ({"a": 0, "b": 0}, {"a": 1, "b": 1})),
            World("odd", 1, ({"a": 0, "b": 1}, {"a": 1, "b": 0})),
        ]
        self.assertEqual(audit_worlds(worlds, {}, k=0)["status"], "IDENTIFIABLE")
        partial = audit_worlds(worlds, {}, k=0, observations=["a"])
        self.assertEqual(partial["status"], "AMBIGUOUS")
        missing = [
            World("partial", 0, ({"a": None, "b": 0},)),
            World("complete", 1, ({"a": 1, "b": 1},)),
        ]
        witness = audit_worlds(missing, {}, k=0, observations=["a"])["witnesses"][0]
        self.assertEqual(witness["compatible_observations"], ["a"])

    def test_inconsistent_world_and_inconsistent_known_observation(self):
        worlds = [
            World("impossible", 0, ()),
            World("contradicted", 1, ({"a": 0},)),
        ]
        result = audit_worlds(worlds, {}, k=0, known={"a": 1})
        self.assertEqual(result["status"], "INCONSISTENT")
        self.assertEqual({row["reason"] for row in result["excluded_worlds"]},
                         {"NO_PREDICTION_PROFILES",
                          "CONTRADICTED_BY_KNOWN_OBSERVATIONS"})

    def test_exact_design_matches_independent_subset_oracle(self):
        worlds = [
            World("base", 0, ({"a": 0, "b": 0, "c": 0},)),
            World("left", 1, ({"a": 1, "b": 0, "c": 0},)),
            World("right", 2, ({"a": 0, "b": 1, "c": 0},)),
        ]
        costs = {"a": 2, "b": 1, "c": 0.25}
        result = minimum_cost_observation_design(worlds, {}, costs, k=0)
        oracle = exhaustive_minimum_hitting_set(
            [d["separators"] for d in result["constraints"]], costs)
        self.assertEqual(result["status"], "OPTIMAL")
        self.assertEqual(result["selected"], ["a", "b"])
        self.assertEqual(result["cost"], oracle["cost"])

    def test_design_reports_unavoidable_ambiguity(self):
        worlds = [
            World("zero", 0, ({"a": 0},)),
            World("one", 1, ({"a": 0},)),
        ]
        result = minimum_cost_observation_design(worlds, {}, {"a": 1}, k=0)
        self.assertEqual(result["status"], "IMPOSSIBLE")
        self.assertEqual(result["blockers"][0]["separators"], [])

    def test_branch_and_bound_matches_exhaustive_on_small_random_constraints(self):
        rng = random.Random(34)
        for _ in range(40):
            names = [f"q{i}" for i in range(7)]
            costs = {name: rng.randint(1, 9) for name in names}
            constraints = [
                {name for name in names if rng.random() < 0.45}
                for _ in range(8)
            ]
            constraints = [row or {rng.choice(names)} for row in constraints]
            exact = minimum_cost_hitting_set(constraints, costs)
            oracle = exhaustive_minimum_hitting_set(constraints, costs)
            self.assertEqual(exact["status"], "OPTIMAL")
            self.assertEqual(exact["cost"], oracle["cost"])
            self.assertTrue(all(set(exact["selected"]) & row for row in constraints))
        limited = minimum_cost_hitting_set(
            [{"q0", "q1"}, {"q1", "q2"}],
            {"q0": 1, "q1": 2, "q2": 1}, node_limit=1)
        self.assertEqual(limited["status"], "LIMIT")
        self.assertFalse(limited["optimal"])

    def test_failure_pattern_enumeration(self):
        self.assertEqual(
            failure_patterns({"a": [], "b": []}, 1),
            (frozenset(), frozenset({"a"}), frozenset({"b"})))
        with self.assertRaises(ValueError):
            failure_patterns({f"g{i}": [] for i in range(20)}, 10)
        with self.assertRaises(ValueError):
            audit_worlds(
                [World("only", 0, ({},))],
                {f"g{i}": [] for i in range(500)}, k=1)
        with self.assertRaises(ValueError):
            exhaustive_minimum_hitting_set(
                [], {f"q{i}": 1 for i in range(25)})
        with self.assertRaises(ValueError):
            exhaustive_minimum_hitting_set([{"missing"}], {"q": 1})

    def test_failure_budget_must_be_explicit_when_groups_exist(self):
        worlds = [
            World("zero", 0, ({"a": 0, "b": 0},)),
            World("one", 1, ({"a": 1, "b": 1},)),
        ]
        with self.assertRaises(ValueError):
            audit_worlds(worlds, {"group": ["a"]})
        with self.assertRaises(ValueError):
            linear_minimax_target_error(
                [[1], [1]], [[1, 0], [0, 1]], [1], groups={"group": [0]})

    def test_ungrouped_observations_are_unaffected_and_subset_is_reported(self):
        worlds = [
            World("zero", 0, ({"a": 0, "b": 0},)),
            World("one", 1, ({"a": 1, "b": 1},)),
        ]
        whole = audit_worlds(worlds, {"group": ["a"]}, k=1)
        self.assertEqual(whole["status"], "IDENTIFIABLE")
        subset = audit_worlds(
            worlds, {"group": ["a"]}, k=1, observations=["a"])
        self.assertEqual(subset["status"], "AMBIGUOUS")
        self.assertEqual(subset["observations"], ["a"])


class LinearTargetErrorTests(unittest.TestCase):
    def test_correlated_noise_uses_surviving_marginal_covariance(self):
        result = linear_minimax_target_error(
            [[1, 0], [0, 1]],
            [[1, 0.9], [0.9, 1]],
            [1, 0],
            groups={"bad": [1]},
            known_failure={"bad"},
        )
        self.assertAlmostEqual(result["target_error_bound"], 1.0)
        principal_precision_answer = math.sqrt(1 - 0.9 ** 2)
        self.assertNotAlmostEqual(
            result["target_error_bound"], principal_precision_answer)
        self.assertEqual(result["covariance_convention"],
                         "retained-row marginal C[R,R]")

    def test_singular_design_can_identify_target_but_not_nuisance(self):
        identified = linear_minimax_target_error(
            [[1, 1], [2, 2]], [[1, 0], [0, 1]], [1, 1], epsilon=1)
        self.assertEqual(identified["status"], "FINITE")
        self.assertAlmostEqual(identified["target_error_bound"], 1 / math.sqrt(5))
        nuisance = linear_minimax_target_error(
            [[1, 1]], [[1]], [1, 0], epsilon=1)
        self.assertEqual(nuisance["status"], "NONIDENTIFIABLE")
        self.assertTrue(math.isinf(nuisance["target_error_bound"]))

    def test_ill_scaled_but_identifiable_direction_remains_finite(self):
        result = linear_minimax_target_error(
            [[1, 0], [0, 1e-6]], [[1, 0], [0, 1]], [0, 1], epsilon=1)
        self.assertEqual(result["status"], "FINITE")
        self.assertAlmostEqual(result["target_error_bound"], 1e6)

    def test_unknown_failure_location_is_worse_than_known(self):
        args = (
            [[1], [1], [1]],
            [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            [1],
        )
        groups = {"g0": [0], "g1": [1], "g2": [2]}
        unknown = linear_minimax_target_error(*args, groups=groups, k=1)
        known = linear_minimax_target_error(
            *args, groups=groups, known_failure={"g0"})
        self.assertAlmostEqual(unknown["target_error_bound"], 1.0)
        self.assertAlmostEqual(known["target_error_bound"], 1 / math.sqrt(2))

    def test_overlapping_group_union_can_destroy_identifiability(self):
        result = linear_minimax_target_error(
            [[1], [1], [1]], [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [1],
            groups={"left": [0, 1], "right": [1, 2]},
            failure_patterns=[(), ("left",), ("right",)],
        )
        self.assertEqual(result["status"], "NONIDENTIFIABLE")
        self.assertTrue(any(case["retained_rows"] == []
                            for case in result["cases"]))


if __name__ == "__main__":
    unittest.main()
