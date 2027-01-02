# SPDX-License-Identifier: AGPL-3.0-or-later
import copy
import itertools
import json
import os
import random
import subprocess
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

from rie.exact_recovery import certify, verify


def oracle(a, ell, retained):
    """Independent 2-dimensional Gram formula for identity covariance."""
    g00 = sum(a[i][0] ** 2 for i in retained)
    g01 = sum(a[i][0] * a[i][1] for i in retained)
    g11 = sum(a[i][1] ** 2 for i in retained)
    x, y = ell
    det = g00 * g11 - g01 * g01
    if det:
        return F(g11 * x * x - 2 * g01 * x * y + g00 * y * y, det)
    if not (x or y):
        return F(0)
    if g00 and g00 * y == g01 * x:
        return F(x * x, g00)
    if g11 and g11 * x == g01 * y:
        return F(y * y, g11)
    return None


class ExactRecoveryTests(unittest.TestCase):
    def check_result(self, data, expected, scope="minimax"):
        result = certify(data)
        self.assertTrue(verify(data, result))
        self.assertEqual(result["scope"], scope)
        if expected is None:
            self.assertEqual(result["status"], "NONIDENTIFIABLE")
            self.assertIsNone(result["radius2"])
        else:
            self.assertEqual(result["status"], "FINITE")
            self.assertEqual(F(result["radius2"]), expected)
        return result

    def test_prior_linear_examples(self):
        self.check_result({"A": [[1, 0], [0, 1]], "C": [[1, "9/10"], ["9/10", 1]],
                           "ell": [1, 0], "groups": {"bad": [1]},
                           "patterns": [["bad"]]}, F(1))
        self.check_result({"A": [[1, 1], [2, 2]], "C": [[1, 0], [0, 1]],
                           "ell": [1, 1]}, F(1, 5))
        self.check_result({"A": [[1, 1]], "C": [[1]], "ell": [1, 0]}, None)
        self.check_result({"A": [[1, 0], [0, "1/1000000"]], "C": [[1, 0], [0, 1]],
                           "ell": [0, 1]}, F(10**12))
        base = {"A": [[1], [1], [1]], "C": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                "ell": [1], "groups": {"g0": [0], "g1": [1], "g2": [2]}}
        self.check_result({**base, "k": 1}, F(1))
        self.check_result({**base, "patterns": [["g0"]]}, F(1, 2))
        self.check_result({**base, "groups": {"left": [0, 1], "right": [1, 2]},
                           "k": 1}, None)

    def test_near_rank_and_zero_cases(self):
        base = {"A": [[1, 1]], "C": [[1]], "ell": [1, "4398046511105/4398046511104"]}
        result = self.check_result(base, None)
        self.assertEqual(result["cases"][0]["v"], ["-4398046511104", "4398046511104"])
        self.check_result({**base, "epsilon": 0}, None)
        self.check_result({**base, "ell": [0, 0], "epsilon": 0}, F(0))
        self.check_result({"A": [], "C": [], "ell": [0]}, F(0))
        self.check_result({"A": [], "C": [], "ell": [1], "epsilon": 0}, None)
        self.check_result({"A": [[1]], "C": [[1]], "ell": [1], "epsilon": 0}, F(0))

    def test_pairs_and_repeated_overlapping_groups(self):
        data = {"A": [[1], [1], [1]], "C": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                "ell": [1], "groups": {"a": [0, 1, 1], "same": [0, 1], "b": [1, 2]}}
        restricted = {**data, "pairs": [[["a"], ["a"]]]}
        self.check_result(restricted, F(1), "restricted_pair_comparison")
        self.check_result({**data, "k": 1}, None)
        self.assertEqual(certify({**data, "k": 100}), certify({**data, "k": 3}))

    def test_exhaustive_small_designs_and_independent_pair_enumeration(self):
        rows = list(itertools.product((-1, 0, 1), repeat=2))
        groups = {"a": [0, 1], "b": [1, 2], "c": [2, 3]}
        patterns = [(), ("a",), ("b",), ("c",)]
        for a in itertools.product(rows, repeat=2):
            for ell in rows:
                data = {"A": [list(r) for r in a], "C": [[1, 0], [0, 1]],
                        "ell": list(ell)}
                self.check_result(data, oracle(a, ell, [0, 1]))
        rng = random.Random(574)
        for _ in range(120):
            a = [rng.choice(rows) for _ in range(4)]
            ell = rng.choice(rows)
            outcomes = []
            for left, right in itertools.product(patterns, repeat=2):
                deleted = {i for name in left + right for i in groups[name]}
                outcomes.append(oracle(a, ell, [i for i in range(4) if i not in deleted]))
            expected = None if None in outcomes else max(outcomes)
            data = {"A": [list(r) for r in a],
                    "C": [[int(i == j) for j in range(4)] for i in range(4)],
                    "ell": list(ell), "groups": groups, "k": 1}
            self.check_result(data, expected)

    def test_explicit_indistinguishable_states(self):
        # Three copies, two different failed groups: y=(1,-1,0) in both states.
        data = {"A": [[1], [1], [1]], "C": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                "ell": [1], "groups": {"a": [0], "b": [1], "c": [2]}, "k": 1}
        self.check_result(data, F(1))
        x1, e1, u1 = 1, [0, 0, -1], [0, -2, 0]
        x2, e2, u2 = -1, [0, 0, 1], [2, 0, 0]
        self.assertEqual([x1 + e + u for e, u in zip(e1, u1)],
                         [x2 + e + u for e, u in zip(e2, u2)])
        self.assertEqual(sum(e * e for e in e1), 1)
        self.assertEqual(sum(e * e for e in e2), 1)
        self.assertEqual(abs(x1 - x2), 2)

    def test_random_correlated_marginal_against_closed_form(self):
        rng = random.Random(875)
        for _ in range(120):
            c00, c11 = rng.randint(1, 8), rng.randint(1, 8)
            c01 = rng.randint(-2, 2)
            if c00 * c11 <= c01 * c01:
                continue
            a0, a1, ell = (rng.randint(-2, 2) for _ in range(3))
            information_numerator = c11*a0*a0 - 2*c01*a0*a1 + c00*a1*a1
            expected = (F(ell*ell*(c00*c11-c01*c01), information_numerator)
                        if information_numerator else (F(0) if not ell else None))
            data = {"A": [[a0], [a1]], "C": [[c00, c01], [c01, c11]], "ell": [ell]}
            self.check_result(data, expected)

    def test_certificate_tampering(self):
        data = {"A": [[1], [1]], "C": [[1, 0], [0, 1]], "ell": [1]}
        original = certify(data)
        for field, value in (("w", ["0", "0"]), ("v", ["2"]), ("q2", "7")):
            result = copy.deepcopy(original)
            result["cases"][0][field] = value
            self.assertFalse(verify(data, result))
        result = copy.deepcopy(original)
        result["cases"] = []
        self.assertFalse(verify(data, result))
        result = copy.deepcopy(original)
        result["radius2"] = "0"
        self.assertFalse(verify(data, result))
        data = {"A": [[1], [1], [1]], "C": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                "ell": [1], "groups": {"a": [0], "b": [1], "c": [2]}, "k": 1}
        result = certify(data)
        result["cases"].pop()
        self.assertFalse(verify(data, result))
        data = {"A": [[1, 1]], "C": [[1]], "ell": [1, 0]}
        result = certify(data)
        result["cases"][0]["v"] = ["0", "0"]
        self.assertFalse(verify(data, result))

    def test_reject_uncertain_or_unbounded_inputs(self):
        data = {"A": [[1]], "C": [[1]], "ell": [1]}
        for invalid in (
            {**data, "A": [[1.0]]},
            {**data, "ell": ["0.5"]},
            {**data, "ell": [True]},
            {**data, "C": [[0]]},
            {**data, "C": [[-1]]},
            {"A": [[1], [1]], "C": [[1, 2], [2, 1]], "ell": [1]},
            {"A": [[1], [1]], "C": [[1, 0], [1, 1]], "ell": [1]},
            {**data, "epsilon": -1},
            {**data, "groups": {"g": [0]}},
            {**data, "groups": {"g": [1]}, "k": 1},
            {**data, "ell": [2**256]},
            {**data, "groups": {str(i): [] for i in range(9)}, "k": 1},
        ):
            with self.assertRaises((ValueError, KeyError)):
                certify(invalid)
        large = {**data, "A": [[str(2**255)]], "C": [[str(2**255 - 1)]]}
        self.check_result(large, F(2**255 - 1, 2**510))

    def test_cli_generate_verify_and_failure(self):
        root = Path(__file__).resolve().parents[1]
        env = {**os.environ, "PYTHONPATH": str(root / "src")}

        def run(data):
            return subprocess.run([sys.executable, "-m", "rie.exact_recovery"],
                                  input=json.dumps(data), text=True, capture_output=True, env=env)

        data = {"A": [[1]], "C": [[1]], "ell": [1]}
        result = run(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        verified = run({"instance": data, "certificate": json.loads(result.stdout)})
        self.assertEqual(json.loads(verified.stdout), {"valid": True})
        invalid = run({**data, "ell": [1.0]})
        self.assertEqual(invalid.returncode, 2)


if __name__ == "__main__":
    unittest.main()
