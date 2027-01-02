import itertools
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from certificates import Model


def oracle(data, robust):
    """Enumerate subsets and worlds directly, without using the cover reduction."""
    worlds = set(data["worlds"])
    target = set(data["target"])
    items = sorted(data["items"], key=lambda item: item["id"])
    groups = sorted({g for item in items for g in item["groups"]})
    for size in range(len(items) + 1):
        for selected in itertools.combinations(items, size):
            def valid(group):
                survivors = set(worlds)
                for item in selected:
                    if group is None or group not in item["groups"]:
                        survivors &= set(item["support"])
                return bool(survivors) and survivors <= target

            if valid(None) and (not robust or all(valid(g) for g in groups)):
                return tuple(item["id"] for item in selected)
    return None


def item(name, support, *groups):
    return {"id": name, "support": support, "groups": list(groups)}


class CertificatesTest(unittest.TestCase):
    def test_inconsistent_core_and_insufficient_counterexample(self):
        data = {"worlds": ["t", "f"], "target": ["t"], "items": [
            item("a", ["t"], "A"), item("b", ["f"], "B"), item("c", ["t", "f"], "C")]}
        model = Model(data)
        self.assertEqual(model.classify(["a", "b", "c"]), {
            "status": "inconsistent", "witness": None, "counterexample": None,
            "inconsistent_core": ["a", "b"]})
        self.assertEqual(model.classify([]), {
            "status": "insufficient", "witness": "t", "counterexample": "f"})
        self.assertEqual(model.minimum(), ("a",))
        self.assertIsNone(model.minimum(True))

    def test_syndication_overlap_and_indispensable_deletion(self):
        data = {"worlds": ["t", "f"], "target": ["t"], "items": [
            item("a", ["t"], "wire"), item("b", ["t"], "wire"),
            item("c", ["t"], "other"), item("d", ["t"], "wire", "other")]}
        model = Model(data)
        self.assertTrue(model.audit(["a", "b"])["baseline"]["status"] == "valid")
        self.assertFalse(model.audit(["a", "b"])["robust"])
        self.assertFalse(model.audit(["a", "d"])["robust"])
        self.assertEqual(model.minimum(), ("a",))
        self.assertEqual(model.minimum(True), ("a", "c"))
        proof = model.solution(True)["removal_counterexamples"]
        self.assertEqual(proof["a"]["deleted_group"], "other")
        self.assertEqual(proof["a"]["counterexample"], "f")
        self.assertEqual(proof["c"]["deleted_group"], "wire")

    def test_different_witnesses_cannot_be_combined(self):
        data = {"worlds": ["t1", "t2", "f1", "f2"], "target": ["t1", "t2"], "items": [
            item("a", ["t1", "f2"], "A"), item("b", ["t2", "f1"], "B")]}
        model = Model(data)
        self.assertEqual(model.classify(["a", "b"])["status"], "inconsistent")
        self.assertIsNone(model.minimum())
        self.assertIsNone(model.minimum(True))

    def test_group_count_is_not_coverage(self):
        data = {"worlds": ["t", "f1", "f2"], "target": ["t"], "items": [
            item("a", ["t", "f2"], "A"), item("b", ["t", "f1"], "B")]}
        model = Model(data)
        self.assertEqual(model.classify(["a", "b"])["status"], "valid")
        self.assertFalse(model.audit(["a", "b"])["robust"])
        self.assertEqual(model.audit(["a", "b"])["deleted_groups"]["A"]["counterexample"], "f1")
        self.assertIsNone(model.minimum(True))

    def test_empty_and_incomplete_models(self):
        for data, expected in [
            ({"worlds": [], "target": [], "items": []}, None),
            ({"worlds": ["t"], "target": ["t"], "items": []}, ()),
            ({"worlds": ["t", "unknown"], "target": ["t"], "items": []}, None),
            ({"worlds": ["f"], "target": [], "items": []}, None),
        ]:
            for robust in (False, True):
                self.assertEqual(Model(data).minimum(robust), expected)
        with self.assertRaises(ValueError):
            Model({"worlds": ["t"], "target": ["t"], "items": [item("a", ["t"])]})
        with self.assertRaises(ValueError):
            Model({"worlds": ["t"], "target": ["t"], "items": [item("a", ["unknown"], "A")]})

    def test_literal_only_two_propositions(self):
        worlds = ["00", "01", "10", "11"]
        for excluded in worlds:
            literals = [item(f"{pos}{value}", [w for w in worlds if w[pos] == value], f"g{pos}{value}")
                        for pos in range(2) for value in "01"]
            data = {"worlds": worlds, "target": [w for w in worlds if w != excluded], "items": literals}
            for mask in range(1 << len(literals)):
                data["items"] = [x for i, x in enumerate(literals) if mask & (1 << i)]
                result = Model(data).minimum()
                self.assertEqual(result, oracle(data, False))
                if result is not None:
                    self.assertEqual(len(result), 1)

    def test_random_models_against_independent_oracle(self):
        rng = random.Random(160116)
        for case in range(500):
            worlds = [f"w{i}" for i in range(rng.randrange(6))]
            groups = ["A", "B", "C"]
            data = {
                "worlds": worlds,
                "target": [w for w in worlds if rng.randrange(2)],
                "items": [item(f"i{i}", [w for w in worlds if rng.randrange(2)],
                               *(g for g in groups if rng.randrange(2)))
                          for i in range(rng.randrange(8))],
            }
            for entry in data["items"]:
                if not entry["groups"]:
                    entry["groups"] = [rng.choice(groups)]
            model = Model(data)
            for mask in range(1 << len(data["items"])):
                selected = [entry for i, entry in enumerate(data["items"]) if mask & (1 << i)]
                audit = model.audit([entry["id"] for entry in selected])
                survivors = set(worlds)
                for entry in selected:
                    survivors &= set(entry["support"])
                baseline = bool(survivors) and survivors <= set(data["target"])
                if baseline:
                    fragile = any(
                        all(w in entry["support"] or group in entry["groups"] for entry in selected)
                        for w in set(worlds) - set(data["target"]) for group in model.groups
                    )
                    self.assertEqual(audit["robust"], not fragile)
            for robust in (False, True):
                with self.subTest(case=case, robust=robust):
                    actual = model.minimum(robust)
                    self.assertEqual(actual, oracle(data, robust))
                    if actual is not None:
                        audit = model.audit(actual)
                        self.assertEqual(audit["baseline"]["status"], "valid")
                        if robust:
                            self.assertTrue(audit["robust"])
                        self.assertEqual(len(model.solution(robust)["removal_counterexamples"]), len(actual))

    def test_cli(self):
        data = {"worlds": ["t", "f"], "target": ["t"], "items": [
            item("a", ["t"], "A"), item("b", ["t"], "B")]}
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("certificates.py"))],
            input=json.dumps(data), text=True, capture_output=True, check=True,
        )
        output = json.loads(proc.stdout)
        self.assertEqual(output["minimum"]["items"], ["a"])
        self.assertEqual(output["robust_minimum"]["items"], ["a", "b"])
        bad = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("certificates.py"))],
            input='{"worlds":[]}', text=True, capture_output=True,
        )
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
