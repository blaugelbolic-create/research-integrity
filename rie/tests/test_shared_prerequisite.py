# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check all withdrawals against an independent Boolean specification."""
import unittest
from copy import deepcopy
from itertools import combinations

from rie import analyze, regression


def packet():
    def item(name, **fields):
        return dict(id=name, scope="synthetic", status="admitted", origin=name,
                    source=dict(uri="urn:test:" + name, version="1", locator=name),
                    **fields)

    facts = [item(k, literal=k.upper()) for k in "abc"]
    facts.append(item("d", literal="!T"))
    rules = [item(k, **{"if": inputs, "then": output}) for k, inputs, output in (
        ("x", ["A", "B"], "T"), ("y", ["A", "C"], "T"),
        ("z", ["T"], "B"), ("w", ["B"], "C"))]
    return dict(schema=1, scope="synthetic", targets=["T"], facts=facts, rules=rules,
                origins=[dict(id=k, parents=[]) for k in "abcdxyzw"])


class SharedPrerequisite(unittest.TestCase):
    def test_all_withdrawals(self):
        data = packet()
        ids = set("abcdxyzw")
        rows = {}
        for size in range(len(ids) + 1):
            for subset in combinations(sorted(ids), size):
                removed = frozenset(subset)
                live = ids - removed
                # z needs T first, so cannot establish T even via w.
                pos = any(set(path) <= live for path in ("abx", "acy", "abwy"))
                neg = "d" in live
                expected = (("UNKNOWN", "REFUTED"), ("SUPPORTED", "BOTH"))[pos][neg]
                row = analyze(data, sorted(removed))["conclusions"]["T"]
                self.assertEqual(row["status"], expected, removed)
                rows[removed] = pos
        cuts = {s for s, pos in rows.items()
                if not pos and all(rows[s - {k}] for k in s)}
        actual = analyze(data)["conclusions"]["T"]["minimal_removals"]
        self.assertEqual(set(map(frozenset, actual)), cuts)

    def test_shared_origin_changes_with_same_aggregate_roots(self):
        before = packet()
        after = deepcopy(before)
        after["origins"][1]["parents"] = ["a", "b_root"]
        for data in (before, after):
            data["origins"].append(dict(id="b_root", parents=[]))
        before["origins"][1]["parents"] = ["b_root"]
        result = regression(before, after)["targets"]["T"]
        self.assertEqual(result["before"], result["after"])
        self.assertEqual(result["change"], "CHANGED")
        self.assertEqual(result["item_changes"], ["b"])

    def test_loss_of_route_without_verdict_change(self):
        before = packet()
        after = deepcopy(before)
        after["rules"][0]["status"] = "candidate"
        result = regression(before, after)["targets"]["T"]
        self.assertEqual(result["before"]["status"], result["after"]["status"])
        self.assertEqual(len(result["before"]["support"]), 3)
        self.assertEqual(len(result["after"]["support"]), 2)
        self.assertIn("support", result["fields"])
        self.assertEqual(result["change"], "CHANGED")
