# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local, portable observation records with explicit provenance and revisions."""
from copy import deepcopy
from datetime import datetime
import json
import re

from .core import DIGEST, ID, ident, mapping

MAX_RECORDS = 1024
MAX_REVISIONS = 4096
MAX_BUNDLE_BYTES = 8_000_000
STATES = {"reported", "reproduced", "not_reproduced", "disputed", "unverified"}
DECISIONS = {"agree", "challenge", "uncertain"}
CORRECTABLE = {"/state", "/claim", "/competing_explanations"}
REDACTABLE = {
    "quote.text",
    "source.uri",
    "source.locator",
    "source.sha256",
    "model.name",
    "model.revision",
    "claim",
    "explanation.text",
}
TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$")


def _timestamp(value, field):
    if not isinstance(value, str) or not TIME.fullmatch(value):
        raise ValueError(f"{field}: RFC 3339 timestamp with timezone required")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError(f"{field}: invalid timestamp") from error


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: nonempty text required")
    return value


def _fields(value, required, allowed, field):
    mapping(value)
    if not set(required) <= set(value) or not set(value) <= set(allowed):
        raise ValueError(f"{field}: invalid fields")


def _validate_explanations(rows, field):
    if not isinstance(rows, list) or len(rows) > 32:
        raise ValueError(f"{field}: bounded explanation list required")
    seen = set()
    for row in rows:
        mapping(row)
        _fields(row, {"id", "text"}, {"id", "text"}, field)
        key = ident(row.get("id"))
        if key in seen:
            raise ValueError(f"{field}: duplicate explanation ID {key}")
        seen.add(key)
        _text(row.get("text"), f"{field}.{key}.text")


def _validate_consent(publication):
    mapping(publication)
    _fields(publication, {"consent", "redacted_fields"}, {"consent", "redacted_fields"}, "publication")
    consent = mapping(publication.get("consent"))
    _fields(consent, {"informed", "scope", "at"}, {"informed", "scope", "at"}, "publication consent")
    if consent.get("informed") is not True:
        raise ValueError("public export requires explicit informed consent")
    _text(consent.get("scope"), "publication consent scope")
    _timestamp(consent.get("at"), "publication consent at")
    redacted = publication.get("redacted_fields")
    if (
        not isinstance(redacted, list)
        or not redacted
        or any(not isinstance(field, str) for field in redacted)
        or len(set(redacted)) != len(redacted)
    ):
        raise ValueError("public export requires explicit redactions")
    if "quote.text" not in redacted or not set(redacted) <= REDACTABLE:
        raise ValueError("public export must redact quote.text and use supported fields")


def _record_validation(record, visibility):
    mapping(record)
    record_fields = {
        "id", "created_at", "observed_at", "model", "state", "claim", "quote",
        "source", "provenance", "competing_explanations", "reproduction_links",
    }
    _fields(record, record_fields, record_fields, "record")
    ident(record.get("id"))
    _timestamp(record.get("created_at"), "record.created_at")
    _timestamp(record.get("observed_at"), "record.observed_at")

    model = mapping(record.get("model"))
    _fields(model, {"name", "revision"}, {"name", "revision"}, "record.model")
    _text(model.get("name"), "record.model.name")
    _text(model.get("revision"), "record.model.revision")

    source = mapping(record.get("source"))
    _fields(source, {"uri", "version", "locator"}, {"uri", "version", "locator", "sha256"}, "record.source")
    for field in ("uri", "version", "locator"):
        _text(source.get(field), f"record.source.{field}")
    if "sha256" in source and (
        not isinstance(source["sha256"], str) or not DIGEST.fullmatch(source["sha256"])
    ):
        raise ValueError("record.source.sha256: lowercase SHA-256 required")
    provenance = mapping(record.get("provenance"))
    _fields(provenance, {"origin_id", "derived_from"}, {"origin_id", "derived_from"}, "record.provenance")
    ident(provenance.get("origin_id"))
    derived = provenance.get("derived_from")
    if (
        not isinstance(derived, list)
        or len(derived) > MAX_RECORDS
        or any(not isinstance(parent, str) for parent in derived)
        or len(set(derived)) != len(derived)
    ):
        raise ValueError("record.provenance.derived_from: unique bounded IDs required")
    for parent in derived:
        ident(parent)

    quote = mapping(record.get("quote"))
    _fields(
        quote,
        {"text", "start", "end", "offset_unit", "redacted"},
        {"text", "start", "end", "offset_unit", "redacted"},
        "record.quote",
    )
    text = _text(quote.get("text"), "record.quote.text")
    start, end = quote.get("start"), quote.get("end")
    if type(start) is not int or type(end) is not int or start < 0 or end <= start:
        raise ValueError("record.quote: nonnegative half-open offsets required")
    if quote.get("offset_unit") != "unicode_codepoint":
        raise ValueError("record.quote.offset_unit must be unicode_codepoint")
    redacted = quote.get("redacted", False)
    if type(redacted) is not bool:
        raise ValueError("record.quote.redacted must be boolean")
    if visibility == "private" and (redacted or end - start != len(text)):
        raise ValueError("private quote must match its exact codepoint span")
    if visibility == "public" and (not redacted or text != "[REDACTED]"):
        raise ValueError("public records must contain an explicitly redacted quote")

    _text(record.get("claim"), "record.claim")
    if not isinstance(record.get("state"), str) or record["state"] not in STATES:
        raise ValueError("record.state is not a supported observation state")
    _validate_explanations(record.get("competing_explanations"), "record.competing_explanations")

    links = record.get("reproduction_links")
    if not isinstance(links, list) or len(links) > MAX_RECORDS:
        raise ValueError("record.reproduction_links: bounded list required")
    seen_links = set()
    for link in links:
        mapping(link)
        _fields(link, {"record_id", "relation"}, {"record_id", "relation"}, "reproduction link")
        target = ident(link.get("record_id"))
        relation = link.get("relation")
        if not isinstance(relation, str) or relation not in {
            "reproduces", "fails_to_reproduce", "extends", "contradicts"
        }:
            raise ValueError("invalid reproduction link relation")
        key = (target, relation)
        if key in seen_links:
            raise ValueError("duplicate reproduction link")
        seen_links.add(key)
        if target == record["id"]:
            raise ValueError("observation cannot reproduce itself")


def _get_path(record, path):
    if path == "/state" or path == "/claim":
        return record[path[1:]]
    if path == "/competing_explanations":
        return record["competing_explanations"]
    raise ValueError("unsupported revision target")


def _set_path(record, path, value):
    if path == "/state":
        if not isinstance(value, str) or value not in STATES:
            raise ValueError("correction state is not supported")
    elif path == "/claim":
        _text(value, "correction claim")
    elif path == "/competing_explanations":
        _validate_explanations(value, "correction competing_explanations")
    else:
        raise ValueError("unsupported revision target")
    record[path[1:]] = deepcopy(value)


def _review_log(bundle, records):
    revisions = bundle.get("revisions")
    if not isinstance(revisions, list) or len(revisions) > MAX_REVISIONS:
        raise ValueError("bounded revision list required")
    heads = {}
    seen = set()
    effective = deepcopy(records)
    entries = {}
    reviews = []
    for revision in revisions:
        mapping(revision)
        rid = ident(revision.get("id"))
        if rid in seen:
            raise ValueError(f"duplicate revision ID {rid}")
        seen.add(rid)
        record_id = ident(revision.get("record_id"))
        if record_id not in records:
            raise ValueError(f"revision references unknown record {record_id}")
        revision_time = _timestamp(revision.get("at"), "revision.at")
        _text(revision.get("reviewer"), "revision.reviewer")
        _text(revision.get("reason"), "revision.reason")
        previous = revision.get("previous_revision")
        expected_previous = heads.get(record_id)
        if previous != expected_previous:
            raise ValueError(f"broken per-record revision chain: {rid}")
        if previous is not None and entries[previous]["time"] > revision_time:
            raise ValueError(f"revision time moves backwards: {rid}")
        kind = revision.get("kind")
        if kind == "review":
            _fields(
                revision,
                {"id", "record_id", "previous_revision", "at", "reviewer", "kind", "target", "decision", "reason"},
                {"id", "record_id", "previous_revision", "at", "reviewer", "kind", "target", "decision", "reason"},
                "review revision",
            )
            target = revision.get("target")
            if not isinstance(target, str) or target not in CORRECTABLE:
                raise ValueError(f"unsupported review target: {rid}")
            decision = revision.get("decision")
            if not isinstance(decision, str) or decision not in DECISIONS:
                raise ValueError(f"invalid review decision: {rid}")
            reviews.append((record_id, target, revision["reviewer"], decision, rid))
        elif kind == "correction":
            correction_fields = {
                "id", "record_id", "previous_revision", "at", "reviewer", "kind",
                "target", "before", "after", "reason",
            }
            _fields(revision, correction_fields, correction_fields, "correction revision")
            target = revision.get("target")
            if (
                not isinstance(target, str)
                or target not in CORRECTABLE
                or "before" not in revision
                or "after" not in revision
            ):
                raise ValueError(f"correction requires a supported target and before/after values: {rid}")
            current = _get_path(effective[record_id], target)
            if revision["before"] != current:
                raise ValueError(f"correction does not match current value: {rid}")
            _set_path(effective[record_id], target, revision["after"])
        else:
            raise ValueError(f"invalid revision kind: {rid}")
        heads[record_id] = rid
        entries[rid] = {"at": revision["at"], "time": revision_time}

    conflicts = {}
    grouped = {}
    for record_id, target, reviewer, decision, revision_id in reviews:
        grouped.setdefault((record_id, target), []).append((reviewer, decision, revision_id))
    for (record_id, target), votes in sorted(grouped.items()):
        decisions = sorted({vote[1] for vote in votes})
        if len(decisions) > 1:
            conflicts[f"{record_id}:{target}"] = {
                "record_id": record_id,
                "target": target,
                "decisions": decisions,
                "reviewers": sorted({vote[0] for vote in votes}),
                "revision_ids": sorted(vote[2] for vote in votes),
                "status": "CONFLICTING_REVIEW",
            }
    return effective, list(conflicts.values())


def validate_bundle(bundle):
    """Validate semantic invariants and return a non-certifying audit summary."""
    mapping(bundle)
    _fields(bundle, {"schema", "visibility", "records", "revisions"},
            {"schema", "visibility", "records", "revisions", "publication"}, "observation bundle")
    if bundle.get("schema") != 1:
        raise ValueError("observation schema=1 required")
    visibility = bundle.get("visibility")
    if not isinstance(visibility, str) or visibility not in {"private", "public"}:
        raise ValueError("visibility must be private or public")
    if visibility == "public":
        _validate_consent(bundle.get("publication"))
        redacted_fields = bundle["publication"]["redacted_fields"]
    elif "publication" in bundle:
        raise ValueError("private bundles cannot carry publication consent")
    else:
        redacted_fields = []

    rows = bundle.get("records")
    if not isinstance(rows, list) or not rows or len(rows) > MAX_RECORDS:
        raise ValueError("bounded nonempty observation records required")
    records = {}
    for record in rows:
        _record_validation(record, visibility)
        if record["id"] in records:
            raise ValueError(f"duplicate observation ID {record['id']}")
        records[record["id"]] = record

    source_origins = {}
    for record_id, record in records.items():
        source = record["source"]
        origin = record["provenance"]["origin_id"]
        keys = []
        if "source.uri" not in redacted_fields and "source.locator" not in redacted_fields:
            keys.append(("locator", source["uri"], source["version"], source["locator"]))
        if "sha256" in source:
            keys.append(("sha256", source["sha256"]))
        for key in keys:
            if key in source_origins and source_origins[key] != origin:
                raise ValueError("contradictory provenance: one source identity has multiple origins")
            source_origins[key] = origin
        if "source.uri" in redacted_fields and source["uri"] != f"[REDACTED:{record_id}]":
            raise ValueError("declared source.uri redaction was not applied")
        if "source.locator" in redacted_fields and source["locator"] != f"[REDACTED:{record_id}]":
            raise ValueError("declared source.locator redaction was not applied")
        if "source.sha256" in redacted_fields and "sha256" in source:
            raise ValueError("declared source.sha256 redaction was not applied")
        if "model.name" in redacted_fields and record["model"]["name"] != "[REDACTED]":
            raise ValueError("declared model.name redaction was not applied")
        if "model.revision" in redacted_fields and record["model"]["revision"] != "[REDACTED]":
            raise ValueError("declared model.revision redaction was not applied")
        if "claim" in redacted_fields and record["claim"] != "[REDACTED]":
            raise ValueError("declared claim redaction was not applied")
        if "explanation.text" in redacted_fields and any(
            row["text"] != "[REDACTED]" for row in record["competing_explanations"]
        ):
            raise ValueError("declared explanation.text redaction was not applied")
        for link in record["reproduction_links"]:
            if link["record_id"] not in records:
                raise ValueError(f"reproduction link references unknown record {link['record_id']}")
        for parent in record["provenance"].get("derived_from", []):
            if parent not in records:
                raise ValueError(f"provenance references unknown observation {parent}")
            if records[parent]["provenance"]["origin_id"] != origin:
                raise ValueError("contradictory provenance: derived record changed origin")

    visiting, visited = set(), set()

    def visit(record_id):
        if record_id in visiting:
            raise ValueError("provenance cycle")
        if record_id in visited:
            return
        visiting.add(record_id)
        for parent in records[record_id]["provenance"].get("derived_from", []):
            visit(parent)
        visiting.remove(record_id)
        visited.add(record_id)

    for record_id in records:
        visit(record_id)

    effective, conflicts = _review_log(bundle, records)
    identity_groups = {}
    for record_id, record in records.items():
        source = record["source"]
        origin = record["provenance"]["origin_id"]
        identity_groups.setdefault(("origin", origin), []).append(record_id)
        identity_groups.setdefault(
            ("locator", source["uri"], source["version"], source["locator"]), []
        ).append(record_id)
        if "sha256" in source:
            identity_groups.setdefault(("sha256", source["sha256"]), []).append(record_id)
    candidate_groups = {}
    for (kind, *_), members in sorted(identity_groups.items()):
        if len(members) > 1:
            key = tuple(sorted(set(members)))
            candidate_groups.setdefault(key, set()).add(kind)
    candidates = [
        {
            "record_ids": list(members),
            "matching_signals": sorted(signals),
            "independent_corroboration": False,
            "merge": False,
            "status": "REVIEW_SHARED_PROVENANCE",
        }
        for members, signals in sorted(candidate_groups.items())
    ]
    return {
        "schema": 1,
        "record_count": len(records),
        "revision_count": len(bundle["revisions"]),
        "duplicate_candidates": candidates,
        "review_conflicts": conflicts,
        "effective_records": [effective[key] for key in sorted(effective)],
        "limits": "Declared provenance and review data are not authenticated. Shared identity is a dependence warning, not proof of copying or independence.",
    }


def _canonical_bundle(bundle):
    result = deepcopy(bundle)
    result["records"].sort(key=lambda row: row["id"])
    for record in result["records"]:
        record["provenance"]["derived_from"] = sorted(record["provenance"].get("derived_from", []))
        record["competing_explanations"].sort(key=lambda row: row["id"])
        record["reproduction_links"].sort(key=lambda row: (row["record_id"], row["relation"]))
    return result


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def import_bundle(data):
    """Parse and validate a local JSON bundle; never fetch or upload data."""
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    if not isinstance(data, str) or len(data.encode("utf-8")) > MAX_BUNDLE_BYTES:
        raise ValueError("bounded UTF-8 JSON input required")
    bundle = json.loads(
        data,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"invalid JSON number: {value}")),
    )
    validate_bundle(bundle)
    return _canonical_bundle(bundle)


def export_bundle(bundle, *, public=False, consent=None, redact_fields=()):
    """Serialize locally and deterministically; public export is explicit and redacted."""
    validate_bundle(bundle)
    exported = _canonical_bundle(bundle)
    if public:
        if bundle["visibility"] != "private":
            raise ValueError("only a private bundle can be prepared for public export")
        if not isinstance(redact_fields, (list, tuple)) or any(
            not isinstance(field, str) for field in redact_fields
        ):
            raise ValueError("redact_fields must be a list of supported field names")
        redacted_fields = sorted(set(redact_fields))
        publication = {"consent": deepcopy(consent), "redacted_fields": redacted_fields}
        _validate_consent(publication)
        exported["visibility"] = "public"
        exported["publication"] = publication
        for record in exported["records"]:
            for field in redacted_fields:
                if field == "quote.text":
                    record["quote"]["text"] = "[REDACTED]"
                    record["quote"]["redacted"] = True
                elif field in {"source.uri", "source.locator", "model.name", "model.revision", "claim"}:
                    section, key = field.split(".", 1) if "." in field else ("", field)
                    if section:
                        marker = (
                            f"[REDACTED:{record['id']}]"
                            if field in {"source.uri", "source.locator"}
                            else "[REDACTED]"
                        )
                        record[section][key] = marker
                    else:
                        record[key] = "[REDACTED]"
                elif field == "source.sha256":
                    record["source"].pop("sha256", None)
                elif field == "explanation.text":
                    for explanation in record["competing_explanations"]:
                        explanation["text"] = "[REDACTED]"
        validate_bundle(exported)
    return json.dumps(exported, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def deduplication_candidates(bundle):
    """Return shared-source candidates without automatically merging records."""
    return validate_bundle(bundle)["duplicate_candidates"]


def review_conflicts(bundle):
    """Return reviewer disagreements; no reviewer is selected as authoritative."""
    return validate_bundle(bundle)["review_conflicts"]


def effective_records(bundle):
    """Return records after replaying append-only, explicitly reversible corrections."""
    return validate_bundle(bundle)["effective_records"]
