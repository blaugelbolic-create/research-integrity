# SPDX-License-Identifier: AGPL-3.0-or-later
"""Target identification and observation design under grouped adversarial errors."""
from dataclasses import dataclass
import itertools
import math
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

_MAX_FAILURE_PATTERNS = 100_000
_MAX_FAILURE_PAIRS = 100_000
_MAX_PROFILE_COMPARISONS = 100_000
_MAX_EXHAUSTIVE_CANDIDATES = 16
_MAX_WORLDS = 10_000
_MAX_PROFILES = 100_000
_MAX_OBSERVATIONS = 10_000
_MAX_FILTER_WORK = 5_000_000
_MAX_DISCRIMINATION_WORK = 5_000_000
_MAX_LINEAR_DIMENSION = 256
_MAX_LINEAR_WORK = 10_000_000
_MAX_HITTING_WORK = 5_000_000
_DEFAULT_NODE_LIMIT = 250_000


@dataclass(frozen=True)
class World:
    """One candidate target and its possible, possibly partial prediction profiles.

    A profile maps observation IDs to outcomes. Missing keys and ``None`` mean
    that the outcome is unknown. An empty profile tuple means the model is
    inconsistent and is reported as excluded, never used as evidence.
    """

    id: str
    target: Any
    profiles: Sequence[Mapping[str, Any]]


def failure_patterns(groups: Mapping[str, Iterable[Any]], k: int) -> tuple[frozenset, ...]:
    """Enumerate every set of at most ``k`` provenance groups, including none."""
    if not isinstance(k, int) or isinstance(k, bool) or k < 0:
        raise ValueError("k must be a nonnegative integer")
    names = _group_names(groups)
    count = sum(math.comb(len(names), size)
                for size in range(min(k, len(names)) + 1))
    if count > _MAX_FAILURE_PATTERNS:
        raise ValueError("failure-pattern enumeration exceeds its size limit")
    return tuple(frozenset(c) for size in range(min(k, len(names)) + 1)
                 for c in itertools.combinations(names, size))


_enumerate_failure_patterns = failure_patterns


def audit_worlds(worlds: Sequence[World], groups: Mapping[str, Iterable[Any]],
                 failure_patterns: Iterable[Iterable[str]] | None = None,
                 failure_pairs: Iterable[tuple[Iterable[str], Iterable[str]]] | None = None,
                 k: int | None = None, known: Mapping[str, Any] | None = None,
                 observations: Iterable[str] | None = None) -> dict[str, Any]:
    """Audit exact target identifiability and return indistinguishable witnesses.

    ``failure_pairs`` explicitly lists allowed pairs of failure patterns. Use
    it for different budgets or other non-symmetric admissibility rules.
    Otherwise every pair from ``failure_patterns`` (or the at-most-``k``
    patterns) is checked. A known observation is compatible with a world if
    some allowed pattern hides all its mismatching reports. Observations not
    assigned to any group are treated as uncorruptible. When ``observations``
    is supplied, the status is relative only to that subset.
    """
    group_rows = _coerce_groups(groups)
    pairs, one_side = _resolve_failure_pairs(
        group_rows, failure_patterns, failure_pairs, k)
    active, excluded = _active_profiles(worlds, group_rows, one_side, known or {})
    if not active:
        return {"status": "INCONSISTENT", "active_worlds": [],
                "excluded_worlds": excluded, "witnesses": []}

    if observations is None:
        universe = {obs for rows in group_rows.values() for obs in rows}
        for _, rows in active.values():
            for _, profile, _ in rows:
                universe.update(profile)
    else:
        universe = set(observations)
        if any(not isinstance(obs, str) for obs in universe):
            raise ValueError("observation IDs must be strings")
    witnesses, _ = _constraints(active, group_rows, pairs, universe)
    return {
        "status": "AMBIGUOUS" if witnesses else "IDENTIFIABLE",
        "observations": sorted(universe),
        "active_worlds": sorted(active),
        "excluded_worlds": excluded,
        "witnesses": witnesses,
    }


def minimum_cost_observation_design(
        worlds: Sequence[World], groups: Mapping[str, Iterable[str]],
        costs: Mapping[str, float],
        failure_patterns: Iterable[Iterable[str]] | None = None,
        failure_pairs: Iterable[tuple[Iterable[str], Iterable[str]]] | None = None,
        k: int | None = None, known: Mapping[str, Any] | None = None,
        node_limit: int | None = _DEFAULT_NODE_LIMIT) -> dict[str, Any]:
    """Find a minimum-cost exact hitting set of target-separating observations."""
    group_rows = _coerce_groups(groups)
    pairs, one_side = _resolve_failure_pairs(
        group_rows, failure_patterns, failure_pairs, k)
    active, excluded = _active_profiles(worlds, group_rows, one_side, known or {})
    if not active:
        return {"status": "INCONSISTENT", "selected": [], "cost": None,
                "excluded_worlds": excluded, "constraints": [], "blockers": []}
    normalized_costs = _validate_costs(costs)
    candidates = set(normalized_costs)
    universe = candidates | {obs for rows in group_rows.values() for obs in rows}
    for _, rows in active.values():
        for _, profile, _ in rows:
            universe.update(profile)
    _, demands = _constraints(active, group_rows, pairs, universe)
    constraints = [set(d["separators"]) & candidates for d in demands]
    blockers = [d for d, c in zip(demands, constraints) if not c]
    if blockers:
        return {"status": "IMPOSSIBLE", "selected": [], "cost": None,
                "excluded_worlds": excluded, "constraints": demands,
                "blockers": blockers}
    selected, total, visited, limited, work_units = _minimum_hitting_set(
        constraints, normalized_costs, node_limit)
    if limited:
        return {"status": "LIMIT", "selected": selected, "cost": total,
                "optimal": False, "visited_nodes": visited,
                "work_units": work_units,
                "excluded_worlds": excluded, "constraints": demands,
                "blockers": []}
    return {"status": "OPTIMAL", "selected": selected, "cost": total,
            "optimal": True, "visited_nodes": visited,
            "work_units": work_units,
            "excluded_worlds": excluded, "constraints": demands,
            "blockers": []}


def exhaustive_minimum_hitting_set(
        constraints: Iterable[Iterable[str]], costs: Mapping[str, float]) -> dict[str, Any]:
    """Independent exhaustive subset oracle for small observation designs."""
    cost_map = _validate_costs(costs)
    if len(cost_map) > _MAX_EXHAUSTIVE_CANDIDATES:
        raise ValueError("exhaustive oracle exceeds its candidate-count limit")
    required = _collect_constraints(constraints)
    if any(not row <= set(cost_map) for row in required):
        raise ValueError("every constraint member must have a supplied cost")
    names = sorted(cost_map)
    best = None
    for mask in range(1 << len(names)):
        selected = [name for i, name in enumerate(names) if mask & (1 << i)]
        chosen = set(selected)
        if any(not (chosen & row) for row in required):
            continue
        total = sum(cost_map[name] for name in selected)
        key = (total, len(selected), tuple(selected))
        if best is None or key < best[0]:
            best = (key, selected)
    if best is None:
        return {"status": "IMPOSSIBLE", "selected": [], "cost": None}
    return {"status": "OPTIMAL", "selected": best[1], "cost": best[0][0]}


def minimum_cost_hitting_set(
        constraints: Iterable[Iterable[str]], costs: Mapping[str, float],
        node_limit: int | None = _DEFAULT_NODE_LIMIT) -> dict[str, Any]:
    """Solve explicit hitting/set-cover constraints exactly by branch and bound."""
    cost_map = _validate_costs(costs)
    required = _collect_constraints(constraints)
    if any(not row for row in required):
        return {"status": "IMPOSSIBLE", "selected": [], "cost": None,
                "visited_nodes": 0, "work_units": 0}
    if any(not row <= set(cost_map) for row in required):
        raise ValueError("every constraint member must have a supplied cost")
    selected, total, visited, limited, work_units = _minimum_hitting_set(
        required, cost_map, node_limit)
    if limited:
        return {"status": "LIMIT", "selected": selected, "cost": total,
                "optimal": False, "visited_nodes": visited,
                "work_units": work_units}
    return {"status": "OPTIMAL", "selected": selected, "cost": total,
            "optimal": True, "visited_nodes": visited,
            "work_units": work_units}


def linear_minimax_target_error(
        A: Sequence[Sequence[float]], C: Sequence[Sequence[float]],
        target: Sequence[float], epsilon: float = 1.0,
        groups: Mapping[str, Iterable[int]] | None = None,
        failure_patterns: Iterable[Iterable[str]] | None = None,
        failure_pairs: Iterable[tuple[Iterable[str], Iterable[str]]] | None = None,
        k: int | None = None,
        known_failure: Iterable[str] | None = None) -> dict[str, Any]:
    """Sharp worst-case absolute target error for grouped linear corruption.

    The noise satisfies ``e.T @ inv(C) @ e <= epsilon**2`` and corruption is
    arbitrary on the union of failed groups. Unknown failure locations use
    unions of two admissible patterns, one for each state being compared.
    Specify a budget/pattern whenever groups exist; rows in no group are
    treated as uncorruptible.
    """
    matrix, covariance, ell, epsilon = _validate_linear_inputs(A, C, target, epsilon)
    row_groups = _coerce_groups(groups or {})
    row_count = len(matrix)
    for name, rows in row_groups.items():
        if any(not isinstance(row, int) or isinstance(row, bool)
               or row < 0 or row >= row_count for row in rows):
            raise ValueError(f"group {name!r} contains an invalid row index")

    if known_failure is not None:
        if failure_patterns is not None or failure_pairs is not None or k is not None:
            raise ValueError("known_failure cannot be combined with unknown-location patterns")
        pattern = _normalize_pattern(known_failure, row_groups)
        pairs = [(pattern, pattern)]
        mode = "known"
    else:
        pairs, _ = _resolve_failure_pairs(
            row_groups, failure_patterns, failure_pairs, k)
        mode = "unknown"
    dimension = max(row_count, len(ell))
    if len(pairs) * dimension ** 3 > _MAX_LINEAR_WORK:
        raise ValueError("linear failure-pattern analysis exceeds its work limit")

    cases = []
    for left, right in pairs:
        failed_rows = set()
        for group in left | right:
            failed_rows.update(row_groups[group])
        retained = [i for i in range(row_count) if i not in failed_rows]
        norm = _quotient_noise_norm(matrix, covariance, ell, retained)
        cases.append({
            "left_failure": sorted(left),
            "right_failure": sorted(right),
            "retained_rows": retained,
            "quotient_norm": norm,
            "target_error_bound": math.inf if math.isinf(norm) else epsilon * norm,
        })
    worst = max(case["target_error_bound"] for case in cases)
    return {
        "status": "NONIDENTIFIABLE" if math.isinf(worst) else "FINITE",
        "failure_location": mode,
        "target_error_bound": worst,
        "target_diameter_bound": math.inf if math.isinf(worst) else 2 * worst,
        "cases": cases,
        "covariance_convention": "retained-row marginal C[R,R]",
    }


def _group_names(groups: Mapping[str, Iterable[Any]]) -> list[str]:
    if not isinstance(groups, Mapping):
        raise ValueError("groups must be a mapping")
    names = list(groups)
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("group IDs must be nonempty strings")
    return sorted(names)


def _coerce_groups(groups: Mapping[str, Iterable[Any]]) -> dict[str, set[Any]]:
    if not isinstance(groups, Mapping):
        raise ValueError("groups must be a mapping")
    result = {}
    for name, members in groups.items():
        if not isinstance(name, str) or not name:
            raise ValueError("group IDs must be nonempty strings")
        if isinstance(members, (str, int)):
            members = [members]
        try:
            result[name] = set(members)
        except TypeError as exc:
            raise ValueError(f"group {name!r} must have iterable members") from exc
    return result


def _normalize_pattern(pattern: Iterable[str], groups: Mapping[str, Any]) -> frozenset[str]:
    try:
        result = frozenset(pattern)
    except TypeError as exc:
        raise ValueError("failure patterns must be iterable group IDs") from exc
    if any(not isinstance(name, str) or name not in groups for name in result):
        raise ValueError("failure pattern contains an unknown group")
    return result


def _resolve_failure_pairs(groups, patterns, explicit_pairs, k):
    if explicit_pairs is not None:
        if patterns is not None or k is not None:
            raise ValueError("use either failure_pairs or failure_patterns/k")
        normalized = []
        for pair in explicit_pairs:
            if len(pair) != 2:
                raise ValueError("each failure pair must contain two patterns")
            left = _normalize_pattern(pair[0], groups)
            right = _normalize_pattern(pair[1], groups)
            normalized.append((left, right))
            if left != right:
                normalized.append((right, left))
            if len(normalized) > _MAX_FAILURE_PAIRS:
                raise ValueError("failure-pair list exceeds its size limit")
        if not normalized:
            raise ValueError("at least one failure pair is required")
        return normalized, {p for pair in normalized for p in pair}
    if patterns is not None and k is not None:
        raise ValueError("use either failure_patterns or k")
    if patterns is None:
        if k is None and groups:
            raise ValueError("specify k or explicit failure patterns when groups exist")
        one_side = _enumerate_failure_patterns(groups, 0 if k is None else k)
    else:
        one_side = tuple(_normalize_pattern(p, groups) for p in patterns)
        if not one_side:
            raise ValueError("at least one failure pattern is required")
    if len(one_side) ** 2 > _MAX_FAILURE_PAIRS:
        raise ValueError("failure-pattern pairs exceed their size limit")
    return [(left, right) for left in one_side for right in one_side], set(one_side)

def _active_profiles(worlds, groups, patterns, known):
    if not isinstance(worlds, Sequence) or len(worlds) > _MAX_WORLDS:
        raise ValueError("world list exceeds its size limit or is not a sequence")
    if not isinstance(known, Mapping):
        raise ValueError("known observations must be a mapping")
    if len(known) > _MAX_OBSERVATIONS:
        raise ValueError("known observation set exceeds its size limit")
    if any(not isinstance(obs, str) for obs in known):
        raise ValueError("known observation IDs must be strings")
    group_observations, group_member_count = set(), 0
    for members in groups.values():
        if any(not isinstance(obs, str) for obs in members):
            raise ValueError("finite-model group members must be observation IDs")
        group_observations.update(members)
        group_member_count += len(members)
        if len(group_observations) > _MAX_OBSERVATIONS:
            raise ValueError("observation universe exceeds its size limit")
    patterns = tuple(sorted(patterns, key=lambda p: tuple(sorted(p))))
    if len(patterns) * group_member_count > _MAX_FILTER_WORK:
        raise ValueError("failure-pattern membership expansion exceeds its work limit")
    profile_count = 0
    prediction_count = 0
    observation_ids = group_observations | set(known)
    for world in worlds:
        if not isinstance(world, World) or not isinstance(world.profiles, Sequence):
            raise ValueError("worlds must contain World values with profile sequences")
        profile_count += len(world.profiles)
        if profile_count > _MAX_PROFILES:
            raise ValueError("prediction-profile count exceeds its size limit")
        for profile in world.profiles:
            if not isinstance(profile, Mapping):
                raise ValueError("prediction profiles must be mappings")
            if any(not isinstance(obs, str) for obs in profile):
                raise ValueError("observation IDs must be strings")
            prediction_count += len(profile)
            if prediction_count > _MAX_FILTER_WORK:
                raise ValueError("prediction entries exceed their size limit")
            observation_ids.update(profile)
            if len(observation_ids) > _MAX_OBSERVATIONS:
                raise ValueError("observation universe exceeds its size limit")
    filter_work = profile_count * len(patterns) * max(1, len(known))
    if filter_work > _MAX_FILTER_WORK:
        raise ValueError("known-outcome profile filtering exceeds its work limit")
    if sum(map(len, groups.values())) > _MAX_FILTER_WORK:
        raise ValueError("group membership list exceeds its size limit")
    rows_by_pattern = []
    for pattern in patterns:
        affected = set()
        for group in pattern:
            affected.update(groups[group])
        rows_by_pattern.append(affected)
    active, excluded, ids = {}, [], set()
    for world in worlds:
        if not isinstance(world, World) or not isinstance(world.id, str) or not world.id:
            raise ValueError("worlds must have nonempty string IDs and be World values")
        if world.id in ids:
            raise ValueError(f"duplicate world ID: {world.id}")
        ids.add(world.id)
        try:
            hash(world.target)
        except TypeError as exc:
            raise ValueError(f"target label for {world.id!r} must be hashable") from exc
        if not isinstance(world.profiles, Sequence):
            raise ValueError(f"profiles for {world.id!r} must be a sequence")
        if not world.profiles:
            excluded.append({"world": world.id, "reason": "NO_PREDICTION_PROFILES"})
            continue
        compatible = []
        for index, profile in enumerate(world.profiles):
            if not isinstance(profile, Mapping):
                raise ValueError(f"profile {index} for {world.id!r} must be a mapping")
            if any(not isinstance(obs, str) for obs in profile):
                raise ValueError("observation IDs must be strings")
            possible_patterns = frozenset(
                pattern for pattern, affected in zip(patterns, rows_by_pattern)
                if all(obs in affected or profile.get(obs) is None
                       or profile.get(obs) == value for obs, value in known.items()))
            if possible_patterns:
                compatible.append((index, profile, possible_patterns))
        if compatible:
            active[world.id] = (world, compatible)
        else:
            excluded.append({"world": world.id,
                             "reason": "CONTRADICTED_BY_KNOWN_OBSERVATIONS"})
    return active, excluded


def _constraints(active, groups, failure_pairs, universe):
    witnesses, demands = [], []
    if len(universe) > _MAX_OBSERVATIONS:
        raise ValueError("observation universe exceeds its size limit")
    by_target = {}
    for world, profiles in active.values():
        by_target.setdefault(world.target, []).append((world, profiles))
    target_rows = list(by_target.values())
    profiles_by_target = [sum(len(profiles) for _, profiles in rows)
                          for rows in target_rows]
    total_profiles = sum(profiles_by_target)
    comparison_count = (total_profiles ** 2 - sum(
        count ** 2 for count in profiles_by_target)) // 2 * len(failure_pairs)
    if comparison_count > _MAX_PROFILE_COMPARISONS:
        raise ValueError("world/profile comparison exceeds its size limit")
    if comparison_count * len(universe) > _MAX_DISCRIMINATION_WORK:
        raise ValueError("target-separation checks exceed their work limit")
    profile_pair_count = comparison_count // len(failure_pairs)
    pair_expansion_work = 0
    for left, right in failure_pairs:
        pair_expansion_work += sum(len(groups[group]) for group in left | right)
        if pair_expansion_work * profile_pair_count > _MAX_DISCRIMINATION_WORK:
            raise ValueError("failure-union comparisons exceed their work limit")
    for i, left_rows in enumerate(target_rows):
        for right_rows in target_rows[i + 1:]:
            for left_world, left_profiles in left_rows:
                for right_world, right_profiles in right_rows:
                    for left_index, left_profile, left_patterns in left_profiles:
                        for right_index, right_profile, right_patterns in right_profiles:
                            for left_failure, right_failure in failure_pairs:
                                if left_failure not in left_patterns \
                                        or right_failure not in right_patterns:
                                    continue
                                affected = set()
                                for group in left_failure | right_failure:
                                    affected.update(groups[group])
                                separators = sorted(
                                    obs for obs in universe
                                    if obs not in affected
                                    and left_profile.get(obs) is not None
                                    and right_profile.get(obs) is not None
                                    and left_profile.get(obs) != right_profile.get(obs))
                                detail = {
                                    "left_world": left_world.id,
                                    "right_world": right_world.id,
                                    "left_target": left_world.target,
                                    "right_target": right_world.target,
                                    "left_profile": left_index,
                                    "right_profile": right_index,
                                    "left_failure": sorted(left_failure),
                                    "right_failure": sorted(right_failure),
                                    "affected_observations": sorted(affected),
                                    "separators": separators,
                                }
                                demands.append(detail)
                                if not separators:
                                    witnesses.append({
                                        **detail,
                                        "compatible_observations": sorted(
                                            obs for obs in universe if obs not in affected
                                            and (left_profile.get(obs) is None
                                                 or right_profile.get(obs) is None
                                                 or left_profile.get(obs)
                                                 == right_profile.get(obs))),
                                    })
    return witnesses, demands


def _validate_costs(costs):
    if not isinstance(costs, Mapping):
        raise ValueError("costs must be a mapping")
    if len(costs) > _MAX_OBSERVATIONS:
        raise ValueError("candidate observation set exceeds its size limit")
    result = {}
    for name, value in costs.items():
        if not isinstance(name, str) or not name:
            raise ValueError("observation IDs must be nonempty strings")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError("observation costs must be finite nonnegative numbers")
        if not math.isfinite(value) or value < 0:
            raise ValueError("observation costs must be finite nonnegative numbers")
        result[name] = value
    return result


def _collect_constraints(constraints):
    required, incidences = [], 0
    for row in constraints:
        if len(required) >= _MAX_PROFILE_COMPARISONS:
            raise ValueError("hitting-set constraint count exceeds its size limit")
        try:
            members = set(row)
        except TypeError as exc:
            raise ValueError("hitting-set constraints must be iterable IDs") from exc
        incidences += len(members)
        if incidences > _MAX_HITTING_WORK:
            raise ValueError("hitting-set constraint matrix exceeds its size limit")
        required.append(members)
    return required


def _minimum_hitting_set(constraints, costs, node_limit):
    if node_limit is not None and (
            not isinstance(node_limit, int) or isinstance(node_limit, bool)
            or node_limit < 1):
        raise ValueError("node_limit must be a positive integer")
    if len(constraints) > _MAX_PROFILE_COMPARISONS:
        raise ValueError("hitting-set constraint count exceeds its size limit")
    names = sorted(costs)
    indexes = {name: i for i, name in enumerate(names)}
    masks = []
    incidences = 0
    for row in constraints:
        mask = 0
        for name in row:
            if name not in indexes:
                raise ValueError("every constraint member must have a supplied cost")
            mask |= 1 << indexes[name]
        incidences += mask.bit_count()
        if incidences > _MAX_HITTING_WORK:
            raise ValueError("hitting-set constraint matrix exceeds its size limit")
        if not mask:
            return [], None, 0, False, 0
        masks.append(mask)
    masks = sorted(set(masks), key=lambda x: (x.bit_count(), x))
    minimal = []
    preprocessing_work = 0
    for mask in masks:
        redundant = False
        for prior in minimal:
            preprocessing_work += 1
            if preprocessing_work > _MAX_HITTING_WORK:
                raise ValueError("hitting-set constraint reduction exceeds its work limit")
            if (prior & mask) == prior:
                redundant = True
                break
        if not redundant:
            minimal.append(mask)
    cover = [0] * len(names)
    candidates_by_demand = []
    minimum_cost_by_demand = []
    for demand, mask in enumerate(minimal):
        candidates = []
        remaining = mask
        while remaining:
            bit = remaining & -remaining
            index = bit.bit_length() - 1
            candidates.append(index)
            cover[index] |= 1 << demand
            remaining ^= bit
        candidates_by_demand.append(candidates)
        minimum_cost_by_demand.append(
            min(costs[names[index]] for index in candidates))
    all_demands = (1 << len(minimal)) - 1
    best_key, best_names, visited = None, [], 0
    seen = {}
    limited = False
    work_units = 0

    def lower_bound(uncovered):
        occupied, bound = 0, 0
        for i, mask in enumerate(minimal):
            if not uncovered & (1 << i):
                continue
            if not spend(1):
                return 0
            if not (occupied & mask):
                bound += minimum_cost_by_demand[i]
                occupied |= mask
        return bound

    def spend(amount):
        nonlocal work_units, limited
        work_units += amount
        if work_units > _MAX_HITTING_WORK:
            limited = True
            return False
        return True

    def visit(covered, selected, total):
        nonlocal best_key, best_names, visited, limited
        if node_limit is not None and visited >= node_limit:
            limited = True
            return
        visited += 1
        if not spend(len(minimal)):
            return
        if covered == all_demands:
            chosen = [names[i] for i in range(len(names))
                      if selected & (1 << i)]
            key = (total, len(chosen), tuple(chosen))
            if best_key is None or key < best_key:
                best_key, best_names = key, chosen
            return
        if best_key is not None and total > best_key[0]:
            return
        prior = seen.get(covered)
        if prior is not None and total > prior:
            return
        seen[covered] = total if prior is None else min(prior, total)
        uncovered = all_demands ^ covered
        bound = lower_bound(uncovered)
        if limited:
            return
        if best_key is not None and total + bound > best_key[0]:
            return
        unhit = []
        for i, mask in enumerate(minimal):
            if uncovered & (1 << i):
                available = [index for index in candidates_by_demand[i]
                             if not selected & (1 << index)]
                if not spend(len(candidates_by_demand[i])):
                    return
                unhit.append((len(available), mask, i, available))
        _, _, demand_index, options = min(unhit, key=lambda row: row[:2])
        options.sort(key=lambda i: (
            costs[names[i]], -((cover[i] & uncovered).bit_count()), names[i]))
        for index in options:
            visit(covered | cover[index], selected | (1 << index),
                  total + costs[names[index]])
            if limited:
                return

    visit(0, 0, 0)
    return (best_names, None if best_key is None else best_key[0],
            visited, limited, work_units)


def _validate_linear_inputs(A, C, target, epsilon):
    try:
        matrix = [[float(value) for value in row] for row in A]
        covariance = [[float(value) for value in row] for row in C]
        ell = [float(value) for value in target]
        epsilon = float(epsilon)
    except (TypeError, ValueError) as exc:
        raise ValueError("A, C, target, and epsilon must contain real numbers") from exc
    if not matrix or not matrix[0] or any(len(row) != len(matrix[0]) for row in matrix):
        raise ValueError("A must be a nonempty rectangular matrix")
    m, n = len(matrix), len(matrix[0])
    if len(covariance) != m or any(len(row) != m for row in covariance):
        raise ValueError("C must be square with one row per observation")
    if len(ell) != n:
        raise ValueError("target must have one coefficient per column of A")
    if max(m, n) > _MAX_LINEAR_DIMENSION:
        raise ValueError("linear dimensions exceed their size limit")
    if not math.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and nonnegative")
    if any(not math.isfinite(x) for row in matrix for x in row):
        raise ValueError("A must contain finite values")
    if any(not math.isfinite(x) for row in covariance for x in row):
        raise ValueError("C must contain finite values")
    if any(not math.isfinite(x) for x in ell):
        raise ValueError("target must contain finite values")
    _cholesky(covariance)
    return matrix, covariance, ell, epsilon


def _cholesky(matrix):
    n = len(matrix)
    scale = max((abs(x) for row in matrix for x in row), default=0.0)
    tolerance = 1e-12 * max(scale, 1e-300)
    lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            if abs(matrix[i][j] - matrix[j][i]) > tolerance:
                raise ValueError("C must be symmetric positive definite")
            value = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            if i == j:
                if value <= 0:
                    raise ValueError("C must be symmetric positive definite")
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]
    return lower


def _solve_cholesky(lower, rhs):
    n = len(lower)
    forward = [0.0] * n
    for i in range(n):
        forward[i] = (rhs[i] - sum(lower[i][j] * forward[j] for j in range(i))) / lower[i][i]
    result = [0.0] * n
    for i in range(n - 1, -1, -1):
        result[i] = (forward[i] - sum(lower[j][i] * result[j]
                                     for j in range(i + 1, n))) / lower[i][i]
    return result


def _quotient_noise_norm(A, C, target, retained):
    columns, dimension = len(retained), len(target)
    reduced = [[A[row][col] for col in range(dimension)] for row in retained]
    covariance = [[C[i][j] for j in retained] for i in retained]
    if columns:
        lower = _cholesky(covariance)
        solved = [[0.0] * dimension for _ in range(columns)]
        for column in range(dimension):
            values = _solve_cholesky(lower, [row[column] for row in reduced])
            for row, value in enumerate(values):
                solved[row][column] = value
        gram = [[sum(reduced[row][i] * solved[row][j]
                     for row in range(columns))
                 for j in range(dimension)] for i in range(dimension)]
    else:
        gram = [[0.0] * dimension for _ in range(dimension)]
    gram_scale = max((abs(value) for row in gram for value in row), default=0.0)
    diagonal = []
    for i in range(dimension):
        value = gram[i][i]
        if value < -1e-12 * max(gram_scale, 1e-300):
            raise ArithmeticError("negative Gram diagonal from numerical linear algebra")
        diagonal.append(math.sqrt(max(0.0, value)))
    active = [i for i, scale in enumerate(diagonal) if scale > 0]
    if any(target[i] != 0 for i, scale in enumerate(diagonal) if scale == 0):
        return math.inf
    if not active:
        return 0.0
    normalized = [[gram[i][j] / (diagonal[i] * diagonal[j])
                   for j in active] for i in active]
    rhs = [target[i] / diagonal[i] for i in active]
    if any(not math.isfinite(value) for row in normalized for value in row) \
            or any(not math.isfinite(value) for value in rhs):
        return math.inf
    solution = _solve_singular(normalized, rhs)
    if solution is None:
        return math.inf
    square = sum(rhs[i] * solution[i] for i in range(len(active)))
    if square < -1e-9 * max(1.0, abs(square)):
        raise ArithmeticError("negative quotient norm from numerical linear algebra")
    return math.sqrt(max(0.0, square))


def _solve_singular(matrix, rhs):
    n = len(rhs)
    matrix_scale = max((abs(x) for row in matrix for x in row), default=0.0)
    if matrix_scale == 0:
        return [0.0] * n if all(value == 0 for value in rhs) else None
    tolerance = 1e-11 * matrix_scale
    augmented = [list(row) + [rhs[i]] for i, row in enumerate(matrix)]
    pivot_columns, pivot_row = [], 0
    for column in range(n):
        best = max(range(pivot_row, n),
                   key=lambda row: abs(augmented[row][column]),
                   default=pivot_row)
        if pivot_row >= n or abs(augmented[best][column]) <= tolerance:
            continue
        augmented[pivot_row], augmented[best] = augmented[best], augmented[pivot_row]
        pivot = augmented[pivot_row][column]
        augmented[pivot_row] = [value / pivot for value in augmented[pivot_row]]
        for row in range(n):
            if row != pivot_row:
                factor = augmented[row][column]
                if factor:
                    augmented[row] = [a - factor * b for a, b in
                                       zip(augmented[row], augmented[pivot_row])]
        pivot_columns.append(column)
        pivot_row += 1
        if pivot_row == n:
            break
    rhs_scale = max(max((abs(x) for x in rhs), default=0.0), 1e-300)
    rhs_tolerance = 1e-10 * rhs_scale
    for row in range(pivot_row, n):
        if max((abs(x) for x in augmented[row][:n]), default=0.0) <= tolerance \
                and abs(augmented[row][n]) > rhs_tolerance:
            return None
    solution = [0.0] * n
    for row, column in enumerate(pivot_columns):
        solution[column] = augmented[row][n]
    return solution
