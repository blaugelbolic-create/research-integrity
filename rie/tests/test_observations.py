# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from pathlib import Path
import unittest

from rie.observations import (
    deduplication_candidates,
    effective_records,
    export_bundle,
    import_bundle,
    review_conflicts,
    validate_bundle,
)

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return json.loads((ROOT / "examples/observation-ledger.json").read_text(encoding="utf-8"))


class ObservationLedgerTests(unittest.TestCase):
    def test_deterministic_round_trip(self):
        bundle = fixture()
        encoded = export_bundle(bundle)
        self.assertEqual(export_bundle(import_bundle(encoded)), encoded)
        self.assertEqual(import_bundle(encoded)["records"][0]["id"], "obs-copied")
        self.assertEqual(validate_bundle(bundle)["record_count"], 3)

    def test_shared_source_is_candidate_not_corroboration(self):
        candidates = deduplication_candidates(fixture())
        shared = next(row for row in candidates if "origin" in row["matching_signals"])
        self.assertEqual(shared["record_ids"], ["obs-copied", "obs-primary"])
        self.assertEqual(shared["matching_signals"], ["locator", "origin"])
        self.assertFalse(shared["independent_corroboration"])
        self.assertFalse(shared["merge"])
        self.assertNotIn("obs-independent", shared["record_ids"])

    def test_missing_or_contradictory_provenance_is_rejected(self):
        missing = fixture()
        del missing["records"][0]["provenance"]
        with self.assertRaises(ValueError):
            validate_bundle(missing)

        contradiction = fixture()
        contradiction["records"][0]["provenance"]["origin_id"] = "other-origin"
        with self.assertRaisesRegex(ValueError, "contradictory provenance"):
            validate_bundle(contradiction)

    def test_review_conflict_is_reported_without_selecting_winner(self):
        conflicts = review_conflicts(fixture())
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]["status"], "CONFLICTING_REVIEW")
        self.assertEqual(conflicts[0]["decisions"], ["agree", "challenge"])
        self.assertEqual(conflicts[0]["reviewers"], ["local-reviewer-a", "local-reviewer-b"])

    def test_correction_can_be_reversed_by_another_revision(self):
        bundle = fixture()
        bundle["revisions"].extend(
            [
                {
                    "id": "correct-state",
                    "record_id": "obs-primary",
                    "previous_revision": "review-two",
                    "at": "2026-12-08T12:10:00Z",
                    "reviewer": "local-editor",
                    "kind": "correction",
                    "target": "/state",
                    "before": "reported",
                    "after": "reproduced",
                    "reason": "A controlled synthetic reproduction was recorded.",
                },
                {
                    "id": "reverse-correction",
                    "record_id": "obs-primary",
                    "previous_revision": "correct-state",
                    "at": "2026-12-08T12:15:00Z",
                    "reviewer": "local-editor",
                    "kind": "correction",
                    "target": "/state",
                    "before": "reproduced",
                    "after": "reported",
                    "reason": "Revert the earlier state correction.",
                },
            ]
        )
        current = {row["id"]: row for row in effective_records(bundle)}
        self.assertEqual(current["obs-primary"]["state"], "reported")
        bundle["revisions"][-1]["before"] = "disputed"
        with self.assertRaisesRegex(ValueError, "does not match current value"):
            validate_bundle(bundle)

    def test_public_export_needs_consent_and_redacts_quote(self):
        with self.assertRaises(ValueError):
            export_bundle(fixture(), public=True)
        consent = {
            "informed": True,
            "scope": "publish this synthetic fixture for testing",
            "at": "2026-12-08T13:00:00Z",
        }
        public = export_bundle(
            fixture(),
            public=True,
            consent=consent,
            redact_fields=["quote.text", "source.uri", "source.locator"],
        )
        imported = import_bundle(public)
        self.assertEqual(imported["visibility"], "public")
        self.assertNotIn('"text":"P holds."', public)
        self.assertTrue(all(row["quote"]["redacted"] for row in imported["records"]))
        self.assertTrue(all(row["source"]["uri"].startswith("[REDACTED:") for row in imported["records"]))
        self.assertEqual(export_bundle(imported), public)

    def test_invalid_offsets_links_and_duplicate_json_keys(self):
        bad_offset = fixture()
        bad_offset["records"][0]["quote"]["end"] = 9
        with self.assertRaisesRegex(ValueError, "exact codepoint span"):
            validate_bundle(bad_offset)

        bad_link = fixture()
        bad_link["records"][1]["reproduction_links"][0]["record_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown record"):
            validate_bundle(bad_link)

        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            import_bundle('{"schema":1,"schema":1}')


if __name__ == "__main__":
    unittest.main()
