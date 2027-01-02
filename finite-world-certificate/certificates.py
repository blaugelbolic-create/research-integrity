#!/usr/bin/env python3
"""Exact certificates in an explicitly enumerated finite world model."""

import json
import sys


def _strings(value, name, *, nonempty=False):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise ValueError(f"{name} must be a list of nonempty strings")
    if len(set(value)) != len(value) or (nonempty and not value):
        raise ValueError(f"{name} must contain distinct entries" + (" and be nonempty" if nonempty else ""))
    return tuple(value)


class Model:
    def __init__(self, data):
        self.worlds = _strings(data["worlds"], "worlds")
        self.target = frozenset(_strings(data["target"], "target"))
        if not self.target <= set(self.worlds):
            raise ValueError("target must be a subset of worlds")
        if not isinstance(data["items"], list):
            raise ValueError("items must be a list")
        self.items = {}
        for item in data["items"]:
            name = item["id"]
            if not isinstance(name, str) or not name or name in self.items:
                raise ValueError("item ids must be distinct nonempty strings")
            support = frozenset(_strings(item["support"], "support"))
            if not support <= set(self.worlds):
                raise ValueError("support must be a subset of worlds")
            groups = frozenset(_strings(item["groups"], "groups", nonempty=True))
            self.items[name] = (support, groups)
        self.groups = tuple(sorted(set().union(*(groups for _, groups in self.items.values()))))

    def classify(self, selected):
        selected = tuple(selected)
        if len(set(selected)) != len(selected) or not set(selected) <= self.items.keys():
            raise ValueError("selection must contain distinct known item ids")

        def survivors(ids):
            remaining = set(self.worlds)
            for name in ids:
                remaining.intersection_update(self.items[name][0])
            return remaining

        remaining = survivors(selected)
        witness = next((w for w in self.worlds if w in remaining), None)
        counterexample = next((w for w in self.worlds if w in remaining and w not in self.target), None)
        status = "inconsistent" if not remaining else "insufficient" if counterexample is not None else "valid"
        result = {"status": status, "witness": witness, "counterexample": counterexample}
        if status == "inconsistent":
            core = list(selected)
            for name in selected:
                trial = [x for x in core if x != name]
                if not survivors(trial):
                    core = trial
            result["inconsistent_core"] = core
        return result

    def audit(self, selected):
        selected = tuple(selected)
        baseline = self.classify(selected)
        deleted = {
            group: self.classify([i for i in selected if group not in self.items[i][1]])
            for group in self.groups
        }
        return {
            "baseline": baseline,
            "deleted_groups": deleted,
            "robust": baseline["status"] == "valid" and all(
                result["status"] == "valid" for result in deleted.values()
            ),
        }

    def minimum(self, robust=False):
        """Return the lexicographically first minimum-cardinality selection, or None."""
        names = tuple(sorted(self.items))
        bad = [w for w in self.worlds if w not in self.target]
        scenarios = (None,) + (self.groups if robust else ())
        obligations = [(w, group) for w in bad for group in scenarios]
        full = (1 << len(obligations)) - 1
        best = None

        for witness in self.worlds:
            if witness not in self.target:
                continue
            candidates = [i for i in names if witness in self.items[i][0]]
            masks = {
                i: sum(
                    1 << bit for bit, (w, group) in enumerate(obligations)
                    if w not in self.items[i][0] and (group is None or group not in self.items[i][1])
                )
                for i in candidates
            }
            options = [
                tuple(i for i in candidates if masks[i] & (1 << bit))
                for bit in range(len(obligations))
            ]
            seen = set()

            def search(chosen, covered):
                nonlocal best
                chosen = tuple(sorted(chosen))
                if chosen in seen:
                    return
                seen.add(chosen)
                if covered == full:
                    if best is None or (len(chosen), chosen) < (len(best), best):
                        best = chosen
                    return
                if best is not None and len(chosen) >= len(best):
                    return
                missing = full & ~covered
                max_gain = max(((masks[i] & missing).bit_count() for i in candidates), default=0)
                if not max_gain:
                    return
                lower_bound = (missing.bit_count() + max_gain - 1) // max_gain
                if best is not None and len(chosen) + lower_bound > len(best):
                    return
                bit = min(
                    (b for b in range(len(obligations)) if missing & (1 << b)),
                    key=lambda b: len(options[b]),
                )
                for name in options[bit]:
                    search(chosen + (name,), covered | masks[name])

            search((), 0)
        return best

    def solution(self, robust=False):
        chosen = self.minimum(robust)
        if chosen is None:
            return None
        audit = self.audit(chosen)
        indispensable = {}
        for name in chosen:
            reduced = self.audit([i for i in chosen if i != name])
            if reduced["baseline"]["status"] != "valid":
                indispensable[name] = {"deleted_group": None, **reduced["baseline"]}
            elif robust:
                group = next(g for g, result in reduced["deleted_groups"].items() if result["status"] != "valid")
                indispensable[name] = {"deleted_group": group, **reduced["deleted_groups"][group]}
        return {"items": list(chosen), "audit": audit, "removal_counterexamples": indispensable}


def main():
    try:
        data = json.load(sys.stdin)
        model = Model(data)
        selected = _strings(data.get("selection", list(model.items)), "selection")
        print(json.dumps({
            "selection": model.audit(selected),
            "minimum": model.solution(),
            "robust_minimum": model.solution(robust=True),
        }, indent=2))
    except (ValueError, KeyError, TypeError) as exc:
        print(f"invalid model: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
