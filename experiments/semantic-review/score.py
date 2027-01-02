#!/usr/bin/env python3
"""Score blinded relation judgments against a frozen, scoped reference."""

import argparse
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path


REFERENCE_LABELS = {"equivalent", "exclusive", "other", "exclude"}
JUDGMENT_LABELS = REFERENCE_LABELS | {"abstain"}


def score(pairs, reference, reviews):
    items = {}
    for pair in pairs:
        if pair["id"] in items or not pair["a"] or not pair["b"]:
            raise ValueError("duplicate pair ID or empty text")
        items[pair["id"]] = pair
    if not items or set(items) != set(reference):
        raise ValueError("reference IDs must match nonempty pair set")
    if any(len(value) != 2 or value[0] not in REFERENCE_LABELS for value in reference.values()):
        raise ValueError("invalid reference")
    if len(reviews) < 2:
        raise ValueError("at least two reviews are required")

    indexed = {}
    results = {}
    for review in reviews:
        name = review["reviewer"]
        if not name or name in indexed:
            raise ValueError("reviewer IDs must be distinct and nonempty")
        judgments = {}
        for row in review["judgments"]:
            item_id = row["id"]
            if item_id not in items or item_id in judgments:
                raise ValueError("unknown or duplicate judgment ID")
            if row["label"] not in JUDGMENT_LABELS:
                raise ValueError("invalid judgment label")
            for side in ("a", "b"):
                anchor = row["anchor_" + side]
                if not isinstance(anchor, str) or not anchor.strip() or anchor not in items[item_id][side]:
                    raise ValueError("anchor must be a nonempty exact substring")
            judgments[item_id] = row
        if set(judgments) != set(items):
            raise ValueError("each reviewer must judge every item")
        indexed[name] = judgments
        counts = Counter(row["label"] for row in judgments.values())
        metrics = {}
        for target in ("equivalent", "exclusive"):
            tp = fp = fn = abstained = 0
            for item_id, row in judgments.items():
                expected, actual = reference[item_id][0], row["label"]
                tp += expected == target and actual == target
                fp += expected != target and actual == target
                fn += expected == target and actual not in (target, "abstain")
                abstained += expected == target and actual == "abstain"
            metrics[target] = {
                "reference_count": sum(value[0] == target for value in reference.values()),
                "tp": tp, "fp": fp, "fn": fn, "abstained": abstained,
            }
        mistakes = [
            {"id": item_id, "expected": reference[item_id][0], "category": reference[item_id][1],
             **row}
            for item_id, row in judgments.items()
            if row["label"] != reference[item_id][0] and row["label"] != "abstain"
        ]
        results[name] = {
            "n": len(items), "judged": len(items) - counts["abstain"],
            "abstained": counts["abstain"], "labels": dict(sorted(counts.items())),
            "targets": metrics, "mistakes": mistakes,
        }

    disagreement = []
    for left, right in itertools.combinations(indexed, 2):
        differing = [
            {"id": item_id, left: indexed[left][item_id], right: indexed[right][item_id]}
            for item_id in items
            if indexed[left][item_id]["label"] != indexed[right][item_id]["label"]
        ]
        disagreement.append({"reviewers": [left, right], "n": len(items),
                             "count": len(differing), "items": differing})
    return {"reviewers": results, "disagreement": disagreement}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--review", type=Path, action="append", required=True)
    args = parser.parse_args()
    paths = [args.pairs, args.reference, *args.review]
    contents = [path.read_bytes() for path in paths]
    result = score(json.loads(contents[0]), json.loads(contents[1]),
                   [json.loads(data) for data in contents[2:]])
    result["input_sha256"] = {
        str(path): hashlib.sha256(data).hexdigest() for path, data in zip(paths, contents)
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
