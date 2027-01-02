# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded exact certificates for scalar recovery under grouped corruption."""
import itertools
import json
import re
import sys
from fractions import Fraction

MAX_DIM = 12
MAX_GROUPS = 8
MAX_PAIRS = 4096
MAX_BITS = 4096
MAX_INPUT_BITS = 256
MAX_JSON = 1_000_000


def _bounded(x):
    if x.numerator.bit_length() > MAX_BITS or x.denominator.bit_length() > MAX_BITS:
        raise ValueError("rational arithmetic limit exceeded")
    return x


def _rat(x, bits=MAX_INPUT_BITS):
    if type(x) is int:
        if x.bit_length() > bits:
            raise ValueError("rational input limit exceeded")
        return Fraction(x)
    if not isinstance(x, str) or len(x) > 2 * (bits // 3 + 2) or not re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", x):
        raise ValueError("rationals must be integers or numerator/denominator strings")
    p = x.split("/")
    if any(int(v).bit_length() > bits for v in p):
        raise ValueError("rational input limit exceeded")
    return Fraction(x)


def _text(x):
    return str(x.numerator) if x.denominator == 1 else str(x)


def _dot(a, b):
    s = Fraction(0)
    for x, y in zip(a, b):
        s = _bounded(s + _bounded(x * y))
    return s


def _solve(matrix, rhs, n):
    """Solve a possibly singular rational system; free variables are zero."""
    rows = [list(row) + [b] for row, b in zip(matrix, rhs)]
    pivots = []
    r = 0
    for c in range(n):
        pivot = next((i for i in range(r, len(rows)) if rows[i][c]), None)
        if pivot is None:
            continue
        rows[r], rows[pivot] = rows[pivot], rows[r]
        d = rows[r][c]
        rows[r] = [_bounded(x / d) for x in rows[r]]
        for i in range(len(rows)):
            if i != r and rows[i][c]:
                factor = rows[i][c]
                rows[i] = [_bounded(x - _bounded(factor * y))
                           for x, y in zip(rows[i], rows[r])]
        pivots.append(c)
        r += 1
        if r == len(rows):
            break
    if any(not any(row[:n]) and row[n] for row in rows):
        return None
    x = [Fraction(0) for _ in range(n)]
    for i, c in enumerate(pivots):
        x[c] = rows[i][n]
    return x


def _spd(c):
    # Exact LDL^T with strictly positive diagonal.
    n = len(c)
    l = [[Fraction(0) for _ in range(n)] for _ in range(n)]
    d = []
    for i in range(n):
        for j in range(i):
            l[i][j] = _bounded((c[i][j] - _dot(
                [l[i][k] * d[k] for k in range(j)], l[j][:j])) / d[j])
        diag = _bounded(c[i][i] - _dot(
            [l[i][k] * d[k] for k in range(i)], l[i][:i]))
        if diag <= 0:
            raise ValueError("C must be symmetric positive definite")
        d.append(diag)
        l[i][i] = Fraction(1)


def _instance(data):
    if not isinstance(data, dict):
        raise ValueError("input must be an object")
    raw_a, raw_c, raw_l = data["A"], data["C"], data["ell"]
    if not isinstance(raw_l, list) or not 1 <= len(raw_l) <= MAX_DIM:
        raise ValueError("ell dimension must be between 1 and 12")
    n = len(raw_l)
    if not isinstance(raw_a, list) or len(raw_a) > MAX_DIM:
        raise ValueError("A has too many rows")
    m = len(raw_a)
    if any(not isinstance(row, list) or len(row) != n for row in raw_a):
        raise ValueError("invalid A dimensions")
    if not isinstance(raw_c, list) or len(raw_c) != m or any(
        not isinstance(row, list) or len(row) != m for row in raw_c
    ):
        raise ValueError("invalid C dimensions")
    a = [[_rat(x) for x in row] for row in raw_a]
    c = [[_rat(x) for x in row] for row in raw_c]
    ell = [_rat(x) for x in raw_l]
    eps = _rat(data.get("epsilon", 1))
    if eps < 0:
        raise ValueError("epsilon must be nonnegative")
    if any(c[i][j] != c[j][i] for i in range(m) for j in range(m)):
        raise ValueError("C must be symmetric positive definite")
    _spd(c)
    groups = data.get("groups", {})
    if not isinstance(groups, dict) or len(groups) > MAX_GROUPS:
        raise ValueError("groups must be an object with at most 8 entries")
    for name, rows in groups.items():
        if not isinstance(name, str) or not 1 <= len(name) <= 128 or not isinstance(rows, list) or len(rows) > 144 or any(
            type(i) is not int or not 0 <= i < m for i in rows
        ):
            raise ValueError("invalid group")
    choices = [key for key in ("k", "patterns", "pairs") if key in data]
    if len(choices) > 1 or (not choices and groups):
        raise ValueError("specify exactly one of k, patterns, or pairs")

    def pattern(p):
        if not isinstance(p, list) or len(p) > 64 or any(not isinstance(x, str) or x not in groups for x in p):
            raise ValueError("invalid failure pattern")
        return frozenset(p)

    mode = choices[0] if choices else "k"
    if mode == "pairs":
        raw_pairs = data["pairs"]
        if not isinstance(raw_pairs, list) or not 1 <= len(raw_pairs) <= MAX_PAIRS:
            raise ValueError("invalid number of pairs")
        if any(not isinstance(p, list) or len(p) != 2 for p in raw_pairs):
            raise ValueError("each pair must have two patterns")
        pairs = [(pattern(p[0]), pattern(p[1])) for p in raw_pairs]
    else:
        if mode == "patterns":
            raw = data["patterns"]
            if not isinstance(raw, list) or not 1 <= len(raw) <= 64:
                raise ValueError("invalid number of patterns")
            patterns = sorted(set(pattern(p) for p in raw), key=lambda x: tuple(sorted(x)))
        else:
            k = data.get("k", 0)
            if type(k) is not int or k < 0 or k.bit_length() > MAX_INPUT_BITS:
                raise ValueError("invalid failure budget")
            names = sorted(groups)
            patterns = [frozenset(p) for size in range(min(k, len(names)) + 1)
                        for p in itertools.combinations(names, size)]
        if len(patterns) ** 2 > MAX_PAIRS:
            raise ValueError("pair enumeration limit exceeded")
        pairs = list(itertools.product(patterns, repeat=2))
    unions = {}
    for left, right in pairs:
        affected = frozenset(i for name in left | right for i in groups[name])
        unions.setdefault(affected, (left, right))
    maximal = sorted((u for u in unions if not any(u < v for v in unions)),
                     key=lambda u: tuple(sorted(u)))
    cases = []
    for u in maximal:
        left, right = unions[u]
        cases.append({"retained_rows": [i for i in range(m) if i not in u],
                      "left": sorted(left), "right": sorted(right)})
    return a, c, ell, eps, cases, ("restricted_pair_comparison" if mode == "pairs" else "minimax"), pairs


def _case(a, c, ell, base):
    rows = base["retained_rows"]
    ar = [a[i] for i in rows]
    cr = [[c[i][j] for j in rows] for i in rows]
    m, n = len(rows), len(ell)
    # Cw - Av = 0, A^T w = ell.
    matrix = [cr[i] + [-x for x in ar[i]] for i in range(m)]
    matrix += [[ar[i][j] for i in range(m)] + [Fraction(0)] * n for j in range(n)]
    solution = _solve(matrix, [Fraction(0)] * m + ell, m + n)
    result = dict(base)
    if solution is None:
        # A v = 0 and ell^T v = 1 is consistent exactly when the target changes
        # on the null space.
        v = _solve(ar + [ell], [Fraction(0)] * m + [Fraction(1)], n)
        if v is None:
            raise RuntimeError("internal inconsistent null certificate")
        result.update(status="NONIDENTIFIABLE", v=[_text(x) for x in v])
    else:
        w, v = solution[:m], solution[m:]
        q = _dot(ell, v)
        result.update(status="FINITE", w=[_text(x) for x in w],
                      v=[_text(x) for x in v], q2=_text(q))
    return result


def certify(data):
    a, c, ell, eps, cases, scope, _ = _instance(data)
    cases = [_case(a, c, ell, case) for case in cases]
    if any(case["status"] == "NONIDENTIFIABLE" for case in cases):
        return {"scope": scope, "status": "NONIDENTIFIABLE", "radius2": None, "cases": cases}
    q = max(_rat(case["q2"], MAX_BITS) for case in cases)
    return {"scope": scope, "status": "FINITE",
            "radius2": _text(_bounded(_bounded(eps * eps) * q)), "cases": cases}


def verify(data, certificate):
    """Check equations and exhaustive pair-union coverage without solving them."""
    a, c, ell, eps, _, scope, pairs = _instance(data)
    if not isinstance(certificate, dict) or certificate.get("scope") != scope:
        return False
    cases = certificate.get("cases")
    if not isinstance(cases, list) or not 1 <= len(cases) <= len(pairs):
        return False
    nonidentifiable = False
    max_q = Fraction(0)
    try:
        groups = data.get("groups", {})
        allowed = set(pairs)
        covered = set()
        for case in cases:
            if not isinstance(case, dict) or not isinstance(case["left"], list) or not isinstance(case["right"], list):
                return False
            left, right = frozenset(case["left"]), frozenset(case["right"])
            if (left, right) not in allowed:
                return False
            affected = frozenset(i for name in left | right for i in groups[name])
            if affected in covered:
                return False
            covered.add(affected)
            rows = [i for i in range(len(a)) if i not in affected]
            if case.get("retained_rows") != rows:
                return False
            if not isinstance(case["v"], list) or len(case["v"]) != len(ell):
                return False
            v = [_rat(x, MAX_BITS) for x in case["v"]]
            av = [_dot(a[i], v) for i in rows]
            if case["status"] == "NONIDENTIFIABLE":
                if any(av) or not _dot(ell, v):
                    return False
                nonidentifiable = True
            elif case["status"] == "FINITE":
                if not isinstance(case["w"], list) or len(case["w"]) != len(rows):
                    return False
                w = [_rat(x, MAX_BITS) for x in case["w"]]
                if any(_dot([a[i][j] for i in rows], w) != ell[j] for j in range(len(ell))):
                    return False
                cw = [_dot([c[i][j] for j in rows], w) for i in rows]
                q = _rat(case["q2"], MAX_BITS)
                if av != cw or q < 0 or q != _dot(w, cw) or q != _dot(ell, v):
                    return False
                max_q = max(max_q, q)
            else:
                return False
        # Check coverage directly, rather than trusting maximal-union generation.
        for left, right in pairs:
            affected = {i for name in left | right for i in groups[name]}
            if not any(affected <= union for union in covered):
                return False
        if nonidentifiable:
            return certificate.get("status") == "NONIDENTIFIABLE" and certificate.get("radius2") is None
        return (certificate.get("status") == "FINITE" and
                _rat(certificate["radius2"], MAX_BITS) == _bounded(_bounded(eps * eps) * max_q))
    except (KeyError, TypeError, ValueError):
        return False


def main():
    try:
        text = sys.stdin.read(MAX_JSON + 1)
        if len(text) > MAX_JSON:
            raise ValueError("JSON input limit exceeded")
        request = json.loads(text)
        if "certificate" in request:
            out = {"valid": verify(request["instance"], request["certificate"])}
        else:
            out = certify(request)
        print(json.dumps(out, indent=2))
        return 0
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        print(f"exact-recovery: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
